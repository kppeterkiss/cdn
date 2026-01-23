import argparse
import logging
from time import sleep

import pandas as pd
from apscheduler.schedulers.background import BackgroundScheduler
from influxdb_client_3 import Point, InfluxDBClient3, write_client_options, WriteOptions, InfluxDBError

from cdn_cache.reader_writer_lock import ReaderWriterLock
from microservice import Micro_service
import requests
import json
import sys
#from influxdb_client_3 import InfluxDBClient3
import os
import random
import csv
from datetime import datetime, timedelta, timezone
import time
import aiohttp
import asyncio
#import pandas as pd


logger = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.DEBUG
)

sessions = {}
SYM_CHUNK_REQ = {}
CHNUK_LENGTH_s = 2

async def send_request(service_url, measurement, ms, headers, Get_data, message, max_probe_n):
    logger.info(f'Load balancer url: {service_url} ')
    i = 0
    async with aiohttp.ClientSession() as session:
        while i < max_probe_n:
            logger.info(f"Request index: {i}")
            try:

                response = requests.get(url=f"http://{service_url}/get_data",params=message)
                logger.info(response.status_code)  # prints 200 if successful
                logger.info(response.content)  # prints the content of the response
                #response = await session.post(url=f"http://{LoadBalancer_URL}{Get_data}", data=json.dumps(message), headers=headers)
                deliverers_lock.acquire_write()
                deliveres_counter[service_url] = deliveres_counter.get(service_url, 0) + 1
                deliverers_lock.release_write()
                if response.status_code == 200:
                    logger.info(f'Response from LB -> {response.text}')
                    return response.text
                else:
                    i = i+1
                    logger.info(f"Response status code: {response.status_code}, index: {i}")
            except Exception as e:
                logger.error(f"Connection error: Exception: {e}")
                logger.error(f"Connection error: retry in 3 seconds")
                sleep(3)
                i=i+1


def start_simulation_fast(sim_start_dt:datetime, sim_end_dt:datetime, SYM_CHUNK_REQ:dict, max_probe_n, ms:Micro_service):
    """running simulation:  """
    # TODO should be queried more often if we want to prepare for changing set of services

    #bucket = "CDN"
    #client = InfluxDBClient3(url=influx_DB_url, token=token,database=bucket)


    headers = {'Content-type': 'application/json'}
    Get_data = "/Get_data"
    c=0

    _sim_dt = sim_start_dt
    i_list=sorted(SYM_CHUNK_REQ.values(),key=lambda item: item["start_time"])
    #sorted_items = sorted(SYM_CHUNK_REQ.items(), key=lambda item: item["start_time"])

    for _tmp in i_list:
        ask_for_a_chunk(Get_data, _tmp, headers, max_probe_n, ms)


def start_simulation_2(sim_start_dt:datetime, sim_end_dt:datetime, SYM_CHUNK_REQ:dict, max_probe_n, ms:Micro_service):
    start_time = datetime.now()
    rolling_time_avg=0
    counter=1
    r_counter=0

    i_list = pd.DataFrame.from_records(list(SYM_CHUNK_REQ.values()))
    logger.debug(f"i_list: {i_list.head()}")
    i_list.sort_values(by=['start_time'], inplace=True)
    i_list['period'] = i_list['start_time'].dt.floor('s')
    grp = i_list.groupby(by=["period"])
    headers = {'Content-type': 'application/json'}
    Get_data = "/Get_data"

    # show last 20 secoonds for real load
    ngroups=len(grp)
    group_counter=0
    for period, g in grp:
        if group_counter<=ngroups-20:
            group_counter+=1
            continue
        if group_counter==ngroups-19:
            start_time = datetime.now()
        group_counter+=1
        number_of_requests=len(g.index)
        r_counter+=number_of_requests
        logger.debug(f"Period: {period[0]}((type) ")
        logger.debug(f"{period[0]}>{sim_end_dt}={sim_end_dt<period[0]})")
        if  sim_end_dt<period[0]:
            logger.debug(f"Simulation ends before next period {period}")
            break
        t = datetime.now()
        future = t + timedelta(seconds=1)
        for i, row in g.iterrows():
            ask_for_a_chunk(Get_data, row.to_dict(), headers, max_probe_n, ms)
        # _sim_dt = _sim_dt + timedelta(seconds=1)
        spared_time=(future - datetime.now()).microseconds
        rolling_time_avg=(rolling_time_avg*counter+spared_time)/(counter+1)
        logger.info(f"Period: {period} speed: 1 second real data simulated under {10000000-spared_time} microseconds.")
        logger.info(f"Average speed: spared time for 1 second real data : {rolling_time_avg} microseconds (run for {counter} seconds).")
        logger.info(f"All spared time for {counter} seconds run : {(start_time+timedelta(seconds=counter)-datetime.now()).total_seconds()}.")
        logger.info(f"All requests served: {r_counter}, in the last second : {number_of_requests}.")
        counter+=1
        if spared_time>0.0:
            time.sleep(spared_time/1000000.0)


def start_simulation(sim_start_dt:datetime, sim_end_dt:datetime, SYM_CHUNK_REQ:dict, max_probe_n, ms:Micro_service):
    """running simulation:  """
    # TODO should be queried more often if we want to prepare for changing set of services

    #bucket = "CDN"
    #client = InfluxDBClient3(url=influx_DB_url, token=token,database=bucket)


    headers = {'Content-type': 'application/json'}
    Get_data = "/Get_data"
    c=0
    while c<3:

        _sim_dt = sim_start_dt
        while _sim_dt <= sim_end_dt:
            t = datetime.now()
            future = t + timedelta(seconds=1)

            _tmp = [value for key, value in SYM_CHUNK_REQ.items() if value['start_time'] == _sim_dt]

            if len(_tmp) > 0:
                for i in range(len(_tmp)):
                    ask_for_a_chunk(Get_data, _tmp[i], headers, max_probe_n, ms)

            _sim_dt = _sim_dt + timedelta(seconds=1)
        c+=1


def ask_for_a_chunk(Get_data: str, _tmp, headers: dict[str, str],  max_probe_n, ms):
    message = {
        # 'URL': ms.Get_my_ip_address(),
        'STREAM_ID': int(_tmp['stream_id']),
        'CHUNK_ID': int(_tmp['chunk_id'])
    }
    deliverer_cache_lock.acquire_read()
    d_s = deliverer_cache.copy()
    deliverer_cache_lock.release_read()
    deliverer_addr = _tmp["session"]['d_url']
    if deliverer_addr not in d_s:
        load_balancer_list_lock.acquire_read()
        lb_s = load_balancer_connections.copy()
        load_balancer_list_lock.release_read()
        lb_addr = get_closest_lb_addr(lb_s, _tmp["session"]["x"], _tmp["session"]["y"])
        # updating the load balancer address that belongd to the session
        _tmp["session"]["lb_url"], _tmp["session"]["lbx"], _tmp["session"]["lby"] = lb_addr
        d, ds = get_cdn_access_point(_tmp["session"]["lb_url"], _tmp["session"]["x"], _tmp["session"]["y"])
        deliverer_addr = d["Host"]
        # rewriting the deliverer address for the entire session
        _tmp["session"]['d_url'] = deliverer_addr
    logger.info(
        f"request data: stream_id: {message['STREAM_ID']}, chunk_id: {message['CHUNK_ID']} (x:{_tmp["session"]["x"]},y:{_tmp["session"]["y"]}) , Load Balancer: {deliverer_addr}({_tmp["session"]["lbx"]},{_tmp["session"]["lby"]}) )")
    asyncio.run(send_request(deliverer_addr, measurement, ms, headers, Get_data, message, max_probe_n))
    logger.info(f"received data: stream_id: {message['STREAM_ID']}, chunk_id: {message['CHUNK_ID']}")
    # time.sleep(1/100)


load_balancer_connections = {}


def get_cdn_access_point(load_balancer_host,x,y):
    logger.debug(f"Load balancer address: {load_balancer_host}")
    message = {"x": x,"y":y}
    for i in range(5):
        try:
            # lb_addr=get_cdn_access_point(lb_addr)
            response = requests.get(url=f"http://{load_balancer_host}/get_data", params=message)
            logger.debug(f"Response from LB: {response.content}\n Text: {response.text}")
            deliverers_all_data = response.json()
            deliverer_dict=deliverers_all_data["d"]
            all_deliverers=deliverers_all_data["ds"]
            # deliverer_dict = json.loads(json_data)
            return deliverer_dict,all_deliverers
        except Exception as e:
            logger.error(f"No valid response from LB ({load_balancer_host}). Retrying {i}")
            logger.error(e)
            sleep(1)
    return None,None


def get_closest_lb_addr(u, x, y):
    u['Distance'] = ((x - u['x'])) ** 2 + ((y - u['y']) ** 2)
    closest = u.loc[u['Distance'].idxmin()]
    return closest['Host'], closest["x"], closest["y"]
def chop_request(sim_end_dt:datetime) -> dict:
    i,j = 0,0
    measurement = 'Active_Service'
    #LoadBalancers = Get_Load_Balancers_URL(measurement, ms)
    logger.debug(f"Load balancers {load_balancer_connections}")

    for key,value in sessions.items():
        st_dt = value['start_time']
        duration = value['playtime']
        str_id = value['stream_id']
        end_dt = st_dt + timedelta(seconds=duration)
        trsh_dt = min(end_dt,sim_end_dt)
        _dt = st_dt

        # find the closest load_balancer per session
        load_balancer_list_lock.acquire_read()
        lb_s=load_balancer_connections.copy()
        load_balancer_list_lock.release_read()
        load_balancer_host, lb_x,lb_y =get_closest_lb_addr(lb_s,value["x"],value["y"])
        # ask the closest load_balancer what deliverer to connect to
        deliverer_dict,_ = get_cdn_access_point(load_balancer_host,value["x"],value["y"])
        if not deliverer_dict:
            exit(4)
        load_balancers_counter_lock.acquire_write()
        load_balancers_counter[load_balancer_host]=load_balancers_counter.get(load_balancer_host,0)+1
        load_balancers_counter_lock.release_write()
        d_url=deliverer_dict['Host']
        value['d_url']=d_url
        value['lb_url']=load_balancer_host
        value['lbx']=lb_x
        value['lby']=lb_y
        deliverers_data[d_url]=deliverer_dict
        logger.debug(f"Deliverer address {d_url}",)
        j=0
        while _dt < trsh_dt:
            chunck_status="middle"
            if j==0:
                chunck_status="start"
            elif trsh_dt <_dt + timedelta(seconds=CHNUK_LENGTH_s):
                chunck_status="end"
            #SYM_CHUNK_REQ[f"req_{i}"] = {"stream_id":str_id, 'chunk_id':j ,'start_time':_dt, 'duration':CHNUK_LENGTH_s,"x":value["x"],"y":value["y"],"d_url":d_url,"lbx":lb_x,"lby":lb_y,"status":chunck_status }
            SYM_CHUNK_REQ[f"req_{i}"] = {"session":value,"stream_id":str_id, 'chunk_id':j ,'start_time':_dt, 'duration':CHNUK_LENGTH_s,"status":chunck_status }
            _dt = _dt + timedelta(seconds=CHNUK_LENGTH_s)
            j = j + 1
            i=i+1
    return SYM_CHUNK_REQ
"""
def check_deliverer(addr):
    if deliverers_data.get(addr,None):
        get_closest_lb_addr(lb_s, value["x"], value["y"])
"""
def get_load_balancers_data(mes, ms) -> str:
    """ we query all the available load_balancers"""
    lb_s = ms.Query_Services_URL(mes,'L')
    return lb_s

def get_random_coordinates():
    x=random.uniform(-100,100)
    y=random.uniform(-100,100)
    return x,y

#TODO
upstream_type="deliverer"
lb_type="load_balancer"
served_requests=0
failed_requests=0
deliveres_counter={}
deliverers_data={}
load_balancers_counter={}
deliverer_cache=[]
deliverer_cache_lock=ReaderWriterLock()
request_counter_lock=ReaderWriterLock()
deliverers_lock=ReaderWriterLock()
load_balancer_list_lock=ReaderWriterLock()
load_balancers_counter_lock=ReaderWriterLock()
load_balancers_counter_lock=ReaderWriterLock()
status_lock=ReaderWriterLock()
status=1

url=""

def reset_load_balancers_counter():
    global load_balancers_counter
    load_balancers_counter_lock.acquire_read()
    dict_0 = dict.fromkeys(load_balancers_counter, 0)
    load_balancers_counter_lock.release_read()

    load_balancers_counter_lock.acquire_write()
    load_balancers_counter=dict_0
    load_balancers_counter_lock.release_write()
def reset_deliverers_counter():
    global deliveres_counter
    deliverers_lock.acquire_read()
    dict_0 = dict.fromkeys(deliveres_counter, 0)
    deliverers_lock.release_read()

    deliverers_lock.acquire_write()
    deliveres_counter=dict_0
    deliverers_lock.release_write()

#load_balancers_lock=ReaderWriterLock()
def update_connections():
    """update connections"""
    global load_balancer_connections
    global deliverer_cache
    logger.info("updating connections")
    lb_new= get_load_balancers_data(measurement, ms)
    load_balancer_list_lock.acquire_write()
    load_balancer_connections=lb_new.copy()
    load_balancer_list_lock.release_write()
    deliverers=set()
    for lb in lb_new["Host"].unique():
        _,all_deliverers=get_cdn_access_point(lb,0,0)
        logger.debug(f"Load balancer: {lb} deliverers: {all_deliverers}")

        for d in  pd.DataFrame.from_dict(all_deliverers)["Host"].unique():
            deliverers.add(d)
    deliverer_cache_lock.acquire_write()
    deliverer_cache=list(deliverers)
    deliverer_cache_lock.release_write()






def register_service():
    status_lock.acquire_read()
    active=status
    status_lock.release_read()
    points=[]

   # ms.client.write(points)
   # points = []
    #c = self.service.upstreams.get_counter()
    #for _, u in self.service.upstreams.get_upstreams_df().iterrows():
    load_balancer_list_lock.acquire_read()
    lb_s=load_balancer_connections.copy()
    load_balancer_list_lock.release_read()


    deliverers_lock.acquire_read()
    dc=deliveres_counter.copy()
    deliverers_lock.release_read()

    load_balancers_counter_lock.acquire_read()
    lbc = load_balancers_counter.copy()
    load_balancers_counter_lock.release_read()

    for u1,c in lbc.items():
        logger.info(f": {u1}")
        channel_load = c/ lb_s.loc[lb_s["Host"]==u1].iloc[0]["down_stream_bandwidth"]

        #lb_s.loc[lb_s["Host"]==u1].iloc[0]["down_stream_bandwidth"]

        #channel_load = c.get(u["Host"], 0) / u['down_stream_bandwidth']

        graph_point = (((((Point("Connections").field("id", f"{u1}<-{url}")
                       .time(datetime.now(timezone.utc)).field("source", lb_type + "_" + u1))
                       .field("target", "simulation" + "_" + url))
                       .field("pop_id", '0'))
                       .field("color", channel_load))
                       .field("request_no", c))

        points.append(graph_point)
    #ms.client.write(points)
    #points=[]
    all_reqs=0
    for d,v in dc.items():
        all_reqs+=v
        channel_load = v/ deliverers_data[d]["down_stream_bandwidth"]

        #channel_load = c.get(u["Host"], 0) / u['down_stream_bandwidth']
        #channel_load=1.0

        graph_point = (((((Point("Connections").field("id", f"{d}<-{url}")
                       .time(datetime.now(timezone.utc)).field("source", upstream_type + "_" + d))
                       .field("target", "simulation" + "_" + url))
                       .field("pop_id", '0'))
                       .field("color", channel_load))
                       .field("request_no", v))

        points.append(graph_point)
    point = ((Point("Active_Service").tag("Type", "S")
                  .tag("Host", url)
                  .time(datetime.now(timezone.utc))
                  .field("Active", 1)).field("x", 0.0).field("y", 0.0).field("pop_id", "0")
                 .field("hits", all_reqs)
                 .field("misses", 0)
                 .field("load", float(all_reqs))
                 .field("id", "simulation" + "_" + url)
                 .field("down_stream_bandwidth", 0.0)
                 .field("color", 0.0))
    points.append(point)
    #ms.client.write(points)

    retry = 10
    i = 0
    while i < retry:
        try:
            # if self.service_type == "origin" and self.registered:
            #    self.clear_old_measurements("Active_services")
            logger.info(f"Uploaded points NO: {len(points)}")
            for p in points:
                logger.info(f"Uploaded points: {p}")
            logger.info(f"=======================")
            ms.client.write(points)
            # self.registered=True
            logger.log(logging.INFO,
                       f'Service {"simulation"}({"S"}) registered: {url}, for {datetime.now()}')

            break
        except Exception as e:
            logger.info(f'Registering service failed {e}.')
            i += 1
            logger.info(f'Registering service retry: {i}/{retry}.')
    reset_deliverers_counter()
    reset_load_balancers_counter()



if __name__ == "__main__":
    logger.info("Starting simulation - waiting 10 for stack startup.")
    sleep(10)
    logger.info("Starting simulation - trying to connect to InfluxDB")

    format = '%Y-%m-%d_%H:%M:%S'
    parser = argparse.ArgumentParser(description="A simple example script.")

    parser.add_argument("--influx_path", type=str, help="Address of influx server", default="127.0.0.1:8181")
    parser.add_argument("--simulation_start_time", type=str, help=" Simulation start time(2024-05-15_18:20:00)", default="2024-05-15_18:20:00")
    parser.add_argument("--simulation_lenght", type=str, help="Length of the simulation (original time in secs(10))", default="60")
    parser.add_argument("--real_time", type=int, help="Simulation in real time(1) or fast(0)", default=1)
    parser.add_argument("--max_sessions", type=int, help="Maximum number of sessions (-1=no limit)", default=-1)
    parser.add_argument("--load", type=str, help="CDN load: peak of normal (peak))", default="normal")
    args = parser.parse_args()
    #refresh_freq = args.time_resolution
    '''
    if len(sys.argv) != 4:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL, Simulation start time, simulation duration (s)!")
        exit(1)
    '''
    #influx_DB_url = sys.argv[1]
    token = os.environ.get("INFLUXDB_TOKEN")
    measurement = 'Active_Service'
    influx_DB_url=args.influx_path
    #bucket = "CDN"
    #client = InfluxDBClient3(url=influx_DB_url, token=token,database=bucket)
    '''
    client = InfluxDBClient3(host=influx_DB_url, token=os.environ.get("INFLUXDB_TOKEN"), database="CDN")
    for trial in range(5):
        print(f"Influx Connection Trial {trial + 1}")
        try:
            client.get_server_version()
        except Exception as e:
            print(f"InfluxDB connection failed: {e}")
            print(f"InfluxDB connection retry in 3 seconds")
            time.sleep(3)

    exit(1)
    '''
    max_probe_n = 10

    try:
        simulation_start_time = datetime.strptime(str(args.simulation_start_time).split('.')[0], format)
        simulation_end_time = simulation_start_time + timedelta(seconds=int(args.simulation_lenght))
    except:
        logger.error("Unable to cast 1st parameter as time or 2nd parmereter as duration (min).")
        sys.exit(2)
    logger.info("Starting simulation - waiting 10 for stack startup.")
    sleep(10)
    logger.info("Starting simulation - trying to connect to InfluxDB")
    ms = Micro_service.Micro_service()
    url=ms.Get_my_ip_address()

    if not ms.check_DB_Health(Influx_db_url=influx_DB_url):
        logger.error(f"Simulation - db health check , Message: Unable to reach Influx DB on URL: {influx_DB_url}")
        exit(2)

    refresh_freq=10

    scheduler = BackgroundScheduler()
    scheduler.add_job(id='Update upstream services', func=update_connections, trigger="interval",
                      seconds=refresh_freq)
    scheduler.add_job(id='Register service', func=register_service, trigger="interval", seconds=refresh_freq)
    scheduler.start()


    read_lines = 0
    max_line=-1

    locations={}
    logger.debug(f"Looking for connections -> ...")

    update_connections()
    logger.debug(f"Looking for connections -> DONE")
    logger.debug(f"Registering sim node in influx -> ...")

    register_service()
    logger.debug(f"Registering sim node in influx -> DONE")

    fn='tv_viewing_data.csv'
    if args.load=="peak":
        fn='peak_time_data.csv'
        simulation_start_time=datetime.strptime("2024-05-15_19:00:00", format)
        simulation_end_time = simulation_start_time + timedelta(seconds=int(args.simulation_lenght))

    logger.debug(f"Reading input {fn} -> ...")
    with open(fn,mode='r') as source_file:
    #    reader = csv.reader(source_file)
    #with open('tv_viewing_data.csv',mode='r') as source_file:
        reader = csv.reader(source_file,)
        next(reader, None)
        for row in reader:
            #assign random coordinates for each entry
            # TODO might be changing when client in on the move
            x,y=get_random_coordinates()
            session_start_time = datetime.strptime(str(row[2]).split('.')[0], '%Y-%m-%d %H:%M:%S')
            if  simulation_start_time<= session_start_time <= simulation_end_time:
                sessions[f"data_{read_lines}"] = {"stream_id":int(row[0]), 'playtime':int(row[1]), 'start_time':session_start_time, "x":x, "y":y}
                read_lines =read_lines+1
            if (max_line!=-1) and  (read_lines >=max_line):
                break
    logger.debug(f"Reading input {fn} -> DONE")

    logger.debug("Creating request packages -> ...")

    SYM_CHUNK_REQ = chop_request(simulation_end_time)
    logger.debug("Creating request packages -> DONE")

    del sessions
    start_ts=datetime.now(timezone.utc)
    logger.info(f"Simulation STARTS -> {start_ts}")
    if args.real_time:
        logger.debug("Simulation in real time (start_simulation_2)")
        start_simulation_2(simulation_start_time, simulation_end_time, SYM_CHUNK_REQ, max_probe_n, ms)
    else:
        logger.debug("Simulation  fast (start_simulation_fast)")

        start_simulation_fast(simulation_start_time, simulation_end_time, SYM_CHUNK_REQ, max_probe_n,ms)
    end_ts=datetime.now(timezone.utc)
    logger.info(f"Simulation ENDS ->{datetime.now(timezone.utc)}")
    logger.info(f"Simulation time: {(end_ts-start_ts).total_seconds()} seconds.")
    logger.info(f" for {args.simulation_lenght} seconds in real time.")
    logger.info(f" for {len(SYM_CHUNK_REQ)} requests.")
    logger.info(f"Shutting down simulation.")