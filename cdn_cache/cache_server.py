import argparse
import json
import operator
import os
import threading

from datetime import datetime, timedelta, timezone
import time
import socket

import cachetools
import pytz
import requests
from cachetools import cached, LRUCache, LFUCache
from flask import Flask, jsonify, request
from flask_apscheduler import APScheduler

import logging

from influxdb_client_3 import InfluxDBClient3, Point

from cdn_cache.cache import instrumented_cache, CacheStats
from cdn_cache.consistent_hashing import ConsistentHashing

logger = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
import hashlib

def hash_dict(d):
    sorted_items = tuple(sorted(d.items()))  # Convert to sorted tuple
    return hashlib.sha256(str(sorted_items).encode()).hexdigest()


class RequestRouter:
    """class that implements routing logic for upstream services.
    It pulls the list of upstream services belonging to the same service stack instance (for example cdn pop),
     and maintains all the upstream services.
     Implemented routing methods:
     - find closest service -based on Euclidean distence
     - Consistent caching"""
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
        self.routing_method=kwargs['upstream_routing']
        self.upstream_type=kwargs['upstream_service_type']
        self.client=kwargs['client']
        #TODO duplicated pop_id
        self.pop_id=kwargs['pop_id']
        self.upstreams=self.get_upsteams()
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
        logger.log(logging.INFO, "updating upstream...")
        u=self.get_upsteams()
        with threading.Lock():
            self.upstreams=u
            self.consistent_hashing.update_nodes(self.upstreams["Host"].to_list())
    def get_upsteams(self):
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
            stop = (now+timedelta(minutes=3)).isoformat()
            start=(now-timedelta(minutes=3)).isoformat()
            formatted_date = now.strftime('%Y-%m-%d %H:%M:%S')
            measurement = 'Active_Service'
            sql_query = f'SELECT * FROM "{measurement}" WHERE "Type" = \'{self.upstream_type.upper()[:1]}\'AND "pop_id" = \'{self.pop_id}\' AND time >= \'{start}\' AND time <= \'{stop}\''
            logger.log(logging.INFO, sql_query)
            retry = 10
            i = 0
            while i < retry:
                try:
                    table = self.client.query(query=sql_query, language="sql", mode='pandas')
                    if not table.empty:
                        break
                    print(f"waiting for pop ... retry{i}")
                except Exception as e:
                    print(f"Query failed: {e}")
                time.sleep(3)
                i += 1
            if i == retry:
                print(f"Stack failed... retry limit reached.")
                exit(1)

            if table.empty:
                print(f"no service {type} found.")
                exit(1)

            # tables = query_api.query(sql_query)
            """
            res=[]
            for _,r in table.drop_duplicates().iterrows():
                res.append(ConnectionStub(r['Host'],r["x"],r["y"]))
            """
            return table.drop_duplicates()




    def get_data(self,key):
        """Requests data from the appropriate service"""
        with threading.Lock():
            u=self.upstreams.copy()
        if self.routing_method=="closest":
            u['Distance']=((self.x-u['x'])**2)+((self.y-u['y'])**2)
            addr = u.loc[u['Distance'].idxmin()]['Host']
        elif self.routing_method=="hashing":
            addr=self.consistent_hashing.get_node(hash_dict(key))
        response = requests.get(f"http://{addr}/get_data", params=key)
        return response.text



import random
class NService:
    """The Flask base class for microservices. Tries to be abstract enough. It has a 'service' attribute that implements logic itself."""

    def __init__(self,**kwargs):
        print("Current working directory:", os.getcwd())
        if os.environ.get("${INFLUXDB_TOKEN}"):
            print("Environment variable INFLUXDB_TOKEN is set.")
            pass
        with open('./admin_token.json') as f:
            d=json.load(f)
            print("setting INFLUXDB_TOKEN ->", d['token'])
            os.environ["INFLUXDB_TOKEN"] = d['token']
        self.client=self.connect_influx(kwargs.get("influx_path"))
        self.registered=False
        self.service_type=args.service_type
        self.port=args.port
        self.upstream_type=args.upstream_service_type

        #self.upstream_router=self.get_upsteam_router()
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
            print(f"Influx Connection Trial {trial + 1}")
            try:
                if self.client.get_server_version():
                    # self.client.__del__()
                    return self.client
            except Exception as e:
                print(f"InfluxDB connection failed: {e}")
                print(f"InfluxDB connection retry in 3 seconds")
                time.sleep(3)

        exit(1)

    def setup_routes(self):
        # Define routes within the class
        @self.app.route('/')
        def home():
            return "Welcome to the Flask Server!"

        @self.app.route('/get_data')
        def get_data():
            return self.service.get_data(tuple(request.args.items()))
    def run(self, port=5000):
        # Run the Flask app
        self.app.run( host='0.0.0.0', port=port)



    def get_data(self,key):
        # convert key to tuple in order to be hasheable
        return self.service.get_data(tuple(key.items()))
        # other direction dict(dict_to_tuple)
    def get_service_ip(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    def  register_service(self):

        #token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'Active_Service'

        bucket = "CDN"
        # TODO ugly..0
        if self.service_type=="origin":
            x=self.service.x
            y=self.service.y
        else:
            x=self.service.upstreams.x
            y=self.service.upstreams.y

        #timezone = "Europe/Budapest"
        service_url=f"{self.get_service_ip()}:{self.port}"
        print(f"registering service {service_url}")
        #client = InfluxDBClient3(url=Influx_db_url, token = token)
        time_ = datetime.now()
        point = (Point(measurement).tag("Type", self.service_type.upper()[:1])
                 .tag("Host", service_url)
                 .time(datetime.now(timezone.utc))
                 .field("Active",1)).field("x",x).field("y",y).field("pop_id",self.service.pop_id)
        retry = 10
        i = 0
        while i<retry:
            try:
                if self.service_type == "origin" and self.registered:
                    now = datetime.now()
                    stop = (now - timedelta(minutes=5)).isoformat()
                    del_query=f'DELETE FROM "{measurement}" WHERE  time <= \'{stop}\''
                    self.client.query(query=del_query, language="sql")
                self.client.write(point)
                self.registered=True
                logger.log(logging.INFO ,f'Service {self.service_type}({self.service_type.upper()[:1]}) registered: {service_url}, for {time_}')

                break
            except Exception as e:
                print(f'Registering service failed {e}.')
                i+=1
                print(f'Registering service retry: {i}/{retry}.')

    #def get_upsteam_router(self):
    #    return RequestRouter(self.upstream_type)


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
        self.x=0.0
        self.y=0.0
        if not self.origin:
            self.upstream_routing=kwargs['upstream_routing']
            self.upstreams=RequestRouter(**kwargs)
        else:
            self.x,self.y=RequestRouter.get_xy(kwargs['location'])
        self.cache_stats=CacheStats()
        match kwargs['cache_type']:
            case "LRU":
                self.cache=LRUCache(maxsize=640 * 1024, getsizeof=len)
            case _ :
                self.cache = LFUCache(maxsize=640 * 1024, getsizeof=len)

    #@cached(cache=self.cache, lock=Lock())
    #@cachetools.cachedmethod(operator.attrgetter('cache'))
    @instrumented_cache
    def get_data(self,key):
        """.
        The decorator wraps the get method in a cache object, that checks if the requested object is cached. If so it returns that,
        otherwise passes it directly to UpstreamRouter object that is responsible for querying data from upstream services
"""
        logger.info(f"Request received {key}")
        if self.origin:
            return "data"
        logger.info(f"Asking from upstream  {key}")

        try:
            logger.info(f"Cache hits {self.cache_stats.hits}")
            logger.info(f"Cache misses {self.cache_stats.misses}")
            logger.info(f"chr {self.cache_stats.misses}/{self.cache_stats.hits+self.cache_stats.misses}")

            #logger.info(f"Cache current size {self.cache.currsize}")
        except Exception as e:
            logger.info("Cache issue:",e)

        return self.upstreams.get_data(dict(key))





# Instantiate and run the server
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="A simple example script.")

    # Add arguments
    parser.add_argument("--influx_path", type=str, help="Address of influx server",default="127.0.0.1:8181")
    parser.add_argument("--service_type", type=str, help="Type of service to be created",default="origin")
    parser.add_argument("--port", type=str, help="Port for the service",default="5000")
    parser.add_argument("--cache_type", type=str, help="Type of caching",default=None)
    parser.add_argument("--upstream_service_type", type=str, help="Type of the service to forward requests to.",default=None)
    parser.add_argument("--upstream_routing", type=str, help="Way to rout requests.('closest' or 'hashing')",default="closest")
    parser.add_argument("--pop_id", type=str, help="Id of pop to which the service belongs to",default="1")
    parser.add_argument("--location", type=str, help="Location of the service (for example '(12.0,1.0)')",default=None)

    # Parse the arguments
    args = parser.parse_args()
    server = NService(**vars(args))
    #scheduler = APScheduler()
    #scheduler.add_job(id = 'Update upstream services', func=server.upstream_router.update_upstream, trigger="interval", seconds=10)
    #scheduler.add_job(id = 'Register service', func=server.register_service, trigger="interval", seconds=10)
    #scheduler.start()
    #schedule.every(10).seconds.do(server.upstream_router.update_upstream)  # Schedule every 5 seconds
    #schedule.every(10).seconds.do(server.register_service)  # Schedule every 5 seconds
    server.run(port=int(args.port))