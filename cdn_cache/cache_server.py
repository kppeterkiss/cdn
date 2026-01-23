import argparse
import copy
import json
import os
import threading

from datetime import datetime, timedelta, timezone
import time
import socket
from gc import get_count

import pandas as pd
import requests
from cachetools import cached, LRUCache, LFUCache
from flask import Flask, jsonify, request
from apscheduler.schedulers.background import BackgroundScheduler
import atexit


import logging

from influxdb_client_3 import InfluxDBClient3, Point

from cdn_cache.cache import instrumented_cache, CacheStats
from cdn_cache.consistent_hashing import ConsistentHashing
from cdn_cache.reader_writer_lock import ReaderWriterLock

logger = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.DEBUG
)
import hashlib

def hash_dict(d):
    sorted_items = tuple(sorted(d.items()))  # Convert to sorted tuple
    return hashlib.sha256(str(sorted_items).encode()).hexdigest()
def get_color(load):
    color = "#D61F1F"
    if load < 0.4:
        color = "006B3D"
    elif load < 0.7:
        color = "FFD301"
    return color
def get_rgb(value: float):
    """
    Convert a float in [0.0, 1.0] to a HEX color from green (0.0) to red (1.0).
    Uses linear interpolation in RGB space.
    """
    # Clamp value to [0, 1]
    value = max(0.0, min(1.0, value))

    # Interpolate between green (0,255,0) and red (255,0,0)
    red = int(255 * value)
    green = int(255 * (1 - value))
    blue = 0

    # Format as HEX string

def float_to_hex_color(value: float) -> str:
    """
    Convert a float in [0.0, 1.0] to a HEX color from green (0.0) to red (1.0).
    Uses linear interpolation in RGB space.
    """
    # Clamp value to [0, 1]
    value = max(0.0, min(1.0, value))

    # Interpolate between green (0,255,0) and red (255,0,0)
    red = int(255 * value)
    green = int(255 * (1 - value))
    blue = 0

    # Format as HEX string
    return "#{:02X}{:02X}{:02X}".format(red, green, blue)


class RequestRouter:
    """class that implements routing logic for upstream services.
    It pulls the list of upstream services belonging to the same service stack instance (for example cdn pop),
     and maintains all the upstream services.
     Implemented routing methods:
     - find closest service -based on Euclidean distence
     - Consistent caching"""
    request_counter={}

    @staticmethod
    def get_xy(loc_str):
        """translates coordinate string '(x,y)' into float coordinates(2D)"""
        loc_a=[float(num) for num in loc_str.replace("(","").replace(")","").split(",")]
        return loc_a[0],loc_a[1]

    def __init__(self, **kwargs):
        """cretion of the router:
        - add location of the router from CL arguments, or- if they are not present from the location of the FIRST upstream service.
            If it does not have upstream - that is it is an 'origin' and did not get coordinates as CL parameters they are set to (0,0)
        - Instantiation a consistent hashing object, and adding all upstream services to it."""
        self.start_up=True
        self.time_resolution=kwargs['time_resolution']
        self.routing_method=kwargs['upstream_routing']
        self.upstream_type=kwargs['upstream_service_type']
        self.counter_lock=ReaderWriterLock()
        self.router_lock=ReaderWriterLock()
        self.client=kwargs['client']
        #TODO duplicated pop_id
        self.pop_id=kwargs['pop_id']

        self.upstreams=self.discover_upsteams()
        self.x=0.0
        self.y=0.0
        if kwargs["location"] is not None:
            self.x, self.y= self.get_xy(kwargs["location"])
        elif kwargs['service_type'] != "origin":
                self.x=self.upstreams.loc[0]["x"]
                self.y=self.upstreams.loc[0]["y"]

        self.consistent_hashing=ConsistentHashing()
        self.consistent_hashing.update_nodes(self.upstreams["Host"].to_list())

    def update_upstream(self):
        """updating the upstream services TODO periodical update for service stack resilience"""
        logger.info( "updating upstream...")
        u=self.discover_upsteams()
        self.router_lock.acquire_read()
        ch = copy.deepcopy( self.consistent_hashing)
        self.router_lock.release_read()
        if u.empty:
            ch=ConsistentHashing()
        else:
            ch.update_nodes(self.upstreams["Host"].to_list())
        self.router_lock.acquire_write()
        self.upstreams=u
        self.consistent_hashing=ch
        self.router_lock.release_write()


    def discover_upsteams(self):
            """
            :return:
            pd.Dataframe of upstream service data.
            """
            # Use a lock to ensure thread safety
            if self.upstream_type is None:
                return None
            start = "1970-01-01T00:00:00Z"
            stop = "2261-05-29T00:00:00Z"
            # Get current datetime and format it
            now = datetime.now(timezone.utc)
            stop = (now+timedelta(seconds=self.time_resolution*2)).isoformat()
            start=(now-timedelta(seconds=self.time_resolution*2)).isoformat()
            formatted_date = now.strftime('%Y-%m-%d %H:%M:%S')
            measurement = 'Active_Service'
            sql_query = f'SELECT * FROM "{measurement}" WHERE "Type" = \'{self.upstream_type.upper()[:1]}\'AND "pop_id" = \'{self.pop_id}\'AND "Active" = \'{1}\' AND time >= \'{start}\' AND time <= \'{stop}\' '
            logger.info( sql_query)
            retry=1
            if self.start_up:
                retry = 10
            i = 0
            while i < retry:
                try:
                    table = self.client.query(query=sql_query, language="sql", mode='pandas')
                    if not table.empty:
                        break
                    logger.warning(f"waiting for pop ... retry{i}")
                except Exception as e:
                    logger.error(f"Query failed: {e}")
                time.sleep(3)
                i += 1
            if (i == retry) and self.start_up:
                logger.error(f"Stack failed... retry limit reached.")
                exit(1)

            if table.empty:
                logger.warning(f"No service {type} found.")
                #exit(1)
                return table

            # tables = query_api.query(sql_query)
            """
            res=[]
            for _,r in table.drop_duplicates().iterrows():
                res.append(ConnectionStub(r['Host'],r["x"],r["y"]))
            """
            self.start_up=False
            table=table.drop(columns=['time','hits','misses','load'])
            return table.drop_duplicates()

    def get_upstreams_df(self):
        self.router_lock.acquire_read()
        u = self.upstreams.copy()
        self.router_lock.release_read()
        return u
    def get_upstream_data(self,key):
        addr=self.get_upstream_address(key)
        self.router_lock.acquire_read()
        u = self.upstreams.copy()
        self.router_lock.release_read()
        return {"d":u.loc[u['Host']==addr].iloc[0].to_dict(),"ds":u.to_dict('records')}


    def get_upstream_address(self,key):
        if self.routing_method=="closest":
            self.router_lock.acquire_read()
            u = self.upstreams.copy()
            self.router_lock.release_read()
            u['Distance']=((self.x-u['x'])**2)+((self.y-u['y'])**2)
            addr = u.loc[u['Distance'].idxmin()]['Host']
        elif self.routing_method=="hashing":
            self.router_lock.acquire_read()
            addr=self.consistent_hashing.get_node(hash_dict(dict(key)))
            self.router_lock.release_read()
        return addr



    def reset_channel_counter(self):
        c = self.get_counter()
        for key in c.keys():
            c[key]=0
        self.set_counter(c)

    def set_counter(self,c):
        self.counter_lock.acquire_write()
        self.request_counter=c
        self.counter_lock.release_write()

    def get_counter(self):
        self.counter_lock.acquire_read()
        rc=self.request_counter.copy()
        self.counter_lock.release_read()
        return rc

    def get_data(self,key):
        """Requests data from the appropriate service"""
        addr=self.get_upstream_address(key)
        self.counter_lock.acquire_write()
        self.request_counter[addr]=self.request_counter.get(addr,0)+1
        self.counter_lock.release_write()
        try:
            response = requests.get(f"http://{addr}/get_data", params=key)
        except Exception as e:
            logger.error(f"Request for {addr} failed: {e}")
            logger.error(f"Checking upstreams..")
            self.update_upstream()
        return response.text



import random
class NService:
    """The Flask base class for microservices. Tries to be abstract enough. It has a 'service' attribute that implements logic itself."""

    def __init__(self,**kwargs):
        logger.debug(f"Current working directory: {os.getcwd()}" )
        if os.environ.get("${INFLUXDB_TOKEN}"):
            logger.debug("Environment variable INFLUXDB_TOKEN is set.")
            pass
        with open('./admin_token.json') as f:
            d=json.load(f)
            logger.debug(f"setting INFLUXDB_TOKEN -> {d['token']}" )
            os.environ["INFLUXDB_TOKEN"] = d['token']
        self.client=self.connect_influx(kwargs.get("influx_path"))
        self.registered=False
        self.service_type=args.service_type
        self.port=args.port
        self.upstream_type=args.upstream_service_type
        self.service_url=f"{self.get_service_ip()}:{self.port}"

        self.status=1

        #self.upstream_router=self.get_upsteam_router()
        if kwargs['service_type']=="load_balancer":
            self.service = LoadBalancer(client=self.client, **kwargs)
        else:
            self.service=CacheServer(client=self.client,**kwargs)
        self.influx_client=self.connect_influx(args.influx_path)
        self.register_service()
        # Initialize the Flask app
        self.app = Flask(args.service_type)
        self.setup_routes()

    def connect_influx(self,Influx_db_url: str,db: str = "CDN")-> bool:
        # token="apiv3_bUkzmjxXF6zW4E6J-3syy9nxP3td39mZP99j9Aja_fDCI47bpEB_uIaI-OS0G8Xwygq2t0zpkhcFLCS3fcNPpg"
        # client = InfluxDBClient(url=Influx_db_url, token=token )
        self.client = InfluxDBClient3(host=Influx_db_url, token=os.environ.get("INFLUXDB_TOKEN"), database=db)
        for trial in range(5):
            logger.debug(f"Influx Connection Trial {trial + 1}")
            try:
                if self.client.get_server_version():
                    # self.client.__del__()
                    return self.client
            except Exception as e:
                logger.warning(f"InfluxDB connection failed: {e}")
                logger.warning(f"InfluxDB connection retry in 3 seconds")
                time.sleep(3)
        logger.error("InfluxDB connection failed. Shutting down.")
        exit(1)

    def setup_routes(self):
        # Define routes within the class
        @self.app.route('/')
        def home():
            return "Welcome to the Flask Server!"

        @self.app.route('/get_data')
        def get_data():
            return self.service.get_data(tuple(request.args.items()))

        @self.app.route('/set_status')
        def set_status():
            self.status=int(request.args.get('status'))
            return "Status set!"

    def run(self, port=5000):
        # Run the Flask app
        self.app.run( host='0.0.0.0', port=port,debug=False,threaded=True)



    def get_data(self,key):
        # convert key to tuple in order to be hasheable
        return self.service.get_data(tuple(key.items()))
        # other direction dict(dict_to_tuple)
    def get_service_ip(self):
        try:
            hostname = os.getenv("HOSTNAME", "")
            service_name = hostname.split(".")[0]
            print("Service name:", service_name)
            return service_name
        except Exception as e:
            logger.warning(f"Docker Hostname resolution failed: {e}")
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]

    def get_edge_id(self,upstream_url):
        return f"{upstream_url}<-{self.service_url}"

    """def report_load(self):
        edge_stats=[]
        for k,v in self.services.upstrems.request_counter.items():
            p=Point("")
    """

    def  register_service(self):



        #timezone = "Europe/Budapest"
        logger.debug(f"registering service {self.service_url}")
        #client = InfluxDBClient3(url=Influx_db_url, token = token)
        time_ = datetime.now()
        points=self.get_channel_report("Connections")
        if not self.service.origin:
            self.service.upstreams.reset_channel_counter()
        points.append(self.get_service_report("Active_Service"))
        self.service.cache_stats.reset()
        """
        point = (Point(measurement).tag("Type", self.service_type.upper()[:1])
                 .tag("Host", self.service_url)
                 .time(datetime.now(timezone.utc))
                 .field("Active",self.status)).field("x",x).field("y",y).field("pop_id",self.service.pop_id).field("hits",self.service.cache_stats.hits).field("misses",self.service.cache_stats.misses).field("hits",self.service.cache_stats.hits)
        
        points.append(point)
   
        if self.service_type != "origin":
            for _,u in self.service.upstreams.upstreams.iterrows():
                graph_point=(Point("Connections").field("id",self.get_edge_id(u['Host'])).time(datetime.now(timezone.utc))
                             .field("source",self.upstream_type+"-"+u["Host"])
                             .field("target",self.service_type+"_"+self.service_url)).field("pop_id",self.service.pop_id)


            points.append(graph_point)
        """
        retry = 10
        i = 0
        while i<retry:
            try:
                #if self.service_type == "origin" and self.registered:
                #    self.clear_old_measurements("Active_services")
                self.client.write(points)
                logger.info(f"Uploaded points NO: {len(points)}")
                for p in points:
                    logger.info(f"Uploaded points: {p}")
                logger.info(f"=======================")

                #self.registered=True
                logger.log(logging.INFO ,f'Service {self.service_type}({self.service_type.upper()[:1]}) registered: {self.service_url}, for {time_}')

                break
            except Exception as e:
                logger.warning(f'Registering service failed {e}.')
                i+=1
                logger.warning(f'Registering service retry: {i}/{retry}.')


    """
    def clear_old_measurements(self,measurement):
        now = datetime.now()
        stop = (now - timedelta(minutes=5)).isoformat()
        del_query = f'DELETE FROM "{measurement}" WHERE  time <= \'{stop}\''
        self.client.query(query=del_query, language="sql")
    """
    #def get_upsteam_router(self):
    #    return RequestRouter(self.upstream_type)
    def get_service_report(self, measurement):
        h=self.service.cache_stats.hits
        m=self.service.cache_stats.misses
        load=(h+m)/self.service.service_capacity

        if self.service_type == "origin":
            h=h+m
            m=0
            load=0.0
            x = self.service.x
            y = self.service.y
        else:
            x = self.service.upstreams.x
            y = self.service.upstreams.y
        '''
        color="red"
        if load<0.4:
            color="green"
        elif load<0.7:
            color="yellow"
        '''
        point = ((Point(measurement).tag("Type", self.service_type.upper()[:1])
                 .tag("Host", self.service_url)
                 .time(datetime.now(timezone.utc))
                 .field("Active", self.status)).field("x", x).field("y", y).field("pop_id", self.service.pop_id)
                 .field("hits", h)
                 .field("misses", m)
                 .field("load",load)
                 .field("id",self.service_type + "_" + self.service_url)
                 .field("down_stream_bandwidth",self.service.down_stream_bandwidth)
                 .field("color",load))
        logger.debug(f"pop, {self.service.pop_id}, {type(self.service.pop_id)}, load, {load},{type(load)}, color, {load}, {type(load)}")

        return point
    def get_channel_report(self, measurement):
        points = []

        if self.service_type != "origin":
            c = self.service.upstreams.get_counter()
            logger.info(c)
            for _, u in self.service.upstreams.get_upstreams_df().iterrows():
                logger.info(u)
                channel_load=c.get(u["Host"],0)/u['down_stream_bandwidth']
                '''color="red"
                if channel_load<0.4:
                    color="green"
                elif channel_load<0.7:
                    color="yellow"
                '''
                graph_point = ((
                    Point(measurement).field("id", self.get_edge_id(u['Host']))
                    .time(datetime.now(timezone.utc))
                    .field("source", self.upstream_type + "_" + u["Host"])
                    .field("target", self.service_type + "_" + self.service_url))
                               .field("pop_id", self.service.pop_id)
                               .field("color", channel_load)
                               .field("request_no",c.get(u["Host"],0)))
                logger.debug(f"pop,{self.service.pop_id},{type(self.service.pop_id)},channel_load,{channel_load},{type(channel_load)},count,{c.get(u["Host"],0)},{type(c.get(u["Host"],0))}")
                points.append(graph_point)
        return points

class CacheServer:
    """Implementation of core cache service
    Cache service needs to have a simple get method, that returns data belonging to a specified key.
    An abstract chache server implementation, that contains reference to a router object, which is responsible for finding the appropriate
    upstream services to forward requests in case it cannot answer on its own,
    """
    def __init__(self, **kwargs):
        """Instantiationg RequestRouter object and Cache object (latter based on CL parameters) """
        self.origin=kwargs['service_type']=='origin'
        self.pop_id=kwargs['pop_id']
        self.service_capacity= kwargs['service_capacity']
        self.cache_lock = ReaderWriterLock()
        self.down_stream_bandwidth=kwargs['down_stream_bandwidth']

        self.x=0.0
        self.y=0.0
        if not self.origin:
            self.upstream_routing=kwargs['upstream_routing']
            self.upstreams=RequestRouter(**kwargs)
        elif kwargs['location'] is not None:
            self.x,self.y=RequestRouter.get_xy(kwargs['location'])
        self.cache_stats=CacheStats()
        size=kwargs['cache_size']
        match kwargs['cache_type']:
            case "LRU":
                self.cache=LRUCache(maxsize=size, getsizeof=len)
            case _ :
                self.cache = LFUCache(maxsize=size, getsizeof=len)

    def update_connections(self):
        if not self.origin:
            self.upstreams.update_upstream()
            if self.upstreams.upstreams.empty:
                logger.warning("No upstream services found. Going stand by...")
                #TODO, maybe protect..
                self.status=0

    #@cached(cache=self.cache, lock=Lock())
    #@cachetools.cachedmethod(operator.attrgetter('cache'))
    @instrumented_cache
    def  get_data(self,key):
        """.
        The decorator wraps the get method in a cache object, that checks if the requested object is cached. If so it returns that,
        otherwise passes it directly to UpstreamRouter object that is responsible for querying data from upstream services
        """
        logger.info(f"Request received {key}")
        try:
            logger.info(f"Cache hits {self.cache_stats.hits}")
            logger.info(f"Cache misses {self.cache_stats.misses}")
            logger.info(f"chr {self.cache_stats.misses}/{self.cache_stats.hits+self.cache_stats.misses}")

            #logger.info(f"Cache current size {self.cache.currsize}")
        except Exception as e:
            logger.info("Cache issue:",e)
        if self.origin:
            return "data"
        logger.info(f"Asking from upstream  {key}")



        return self.upstreams.get_data(dict(key))


class LoadBalancer(CacheServer):
    def get_data(self,key):
        logger.info(f"Incoming request(key:{key})"),
        s= self.upstreams.get_upstream_data(key)
        logger.info(f"Returning upstream service data {s["d"]}")
        return json.dumps(s)


# Instantiate and run the server
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="A simple example script.")

    # Add arguments
    parser.add_argument("--influx_path", type=str, help="Address of influx server",default="127.0.0.1:8181")
    parser.add_argument("--service_type", type=str, help="Type of service to be created",default="origin")
    parser.add_argument("--port", type=str, help="Port for the service",default="5000")
    parser.add_argument("--cache_type", type=str, help="Type of caching",default=None)
    parser.add_argument("--cache_size", type=int, help="Cache size in number of chunks (~2MB)",default=1000)
    parser.add_argument("--upstream_service_type", type=str, help="Type of the service to forward requests to.",default=None)
    parser.add_argument("--upstream_routing", type=str, help="Way to rout requests.('closest' or 'hashing')",default="closest")
    parser.add_argument("--pop_id", type=str, help="Id of pop to which the service belongs to",default="1")
    parser.add_argument("--location", type=str, help="Location of the service (for example '(12.0,1.0)')",default=None)
    parser.add_argument("--time_resolution", type=float, help="Resolution for network refresh and aggregated statistics (10s)",default=10.0)
    parser.add_argument("--service_capacity", type=float, help="Capacity for serving requests per 'time_resolution'",default=1000.0)
    parser.add_argument("--down_stream_bandwidth", type=float, help="Channel capacity for serving requests per 'time_resolution'",default=1000.0)

    # Parse the arguments
    args = parser.parse_args()
    refresh_freq=args.time_resolution
    server = NService(**vars(args))
    scheduler = BackgroundScheduler()
    scheduler.add_job(id = 'Update upstream services', func=server.service.update_connections, trigger="interval", seconds=refresh_freq)
    scheduler.add_job(id = 'Register service', func=server.register_service, trigger="interval", seconds=refresh_freq)
    #scheduler.add_job(id = 'Register load', func=server.register_load, trigger="interval", seconds=10)
    scheduler.start()
    #schedule.every(10).seconds.do(server.upstream_router.update_upstream)  # Schedule every 5 seconds
    #schedule.every(10).seconds.do(server.register_service)  # Schedule every 5 seconds
    server.run(port=int(args.port))
    atexit.register(lambda: scheduler.shutdown())
