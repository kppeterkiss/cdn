from time import sleep

from microservice import Micro_service
import requests
import json
import sys
#from influxdb_client_3 import InfluxDBClient3
import os
import random
import csv
from datetime import datetime, timedelta
import time
import aiohttp
import asyncio
#import pandas as pd


SYM_REQ = {}
SYM_CHUNK_REQ = {}
CHNUK_LENGTH_s = 2

async def send_request(LoadBalancer_URL, measurement, ms, headers, Get_data, message, max_probe_n):
    print('Load balancer url: ',LoadBalancer_URL)
    i = 0
    async with aiohttp.ClientSession() as session:
        while i < max_probe_n:
            print(f"Request index: {i}")
            try:

                response = requests.get(url=f"http://{LoadBalancer_URL}/get_data",params=message)
                print(response.status_code)  # prints 200 if successful
                print(response.content)  # prints the content of the response
                #response = await session.post(url=f"http://{LoadBalancer_URL}{Get_data}", data=json.dumps(message), headers=headers)
                if response.status_code == 200:
                    print('Response from LB ->',response.text)
                    break
                else:
                    i = i+1
                    print(f"Response status code: {response.status_code}, index: {i}")
            except Exception as e:
                print(f"Connection error: Exception: {e}")
                print(f"Connection error: retry in 3 seconds")
                sleep(3)
                i=i+1


def start_simulation(sim_start_dt:datetime, sim_end_dt:datetime, SYM_CHUNK_REQ:dict, max_probe_n, ms:Micro_service):
    """running simulation:  """
    # TODO should be queried more often if we want to prepare for changing set of services

    #bucket = "CDN"
    #client = InfluxDBClient3(url=influx_DB_url, token=token,database=bucket)


    headers = {'Content-type': 'application/json'}
    Get_data = "/Get_data"


    _sim_dt = sim_start_dt

    while _sim_dt <= sim_end_dt:

        _tmp = [value for key, value in SYM_CHUNK_REQ.items() if value['start_time'] == _sim_dt]

        if len(_tmp) > 0:
            for i in range(len(_tmp)):
                message = {
                            #'URL': ms.Get_my_ip_address(),
                            'STREAM_ID': int(_tmp[i]['stream_id']),
                            'CHUNK_ID': int(_tmp[i]['chunk_id'])
                }
                lb=_tmp[i]['lb']
                print(f"request data: stream_id: {message['STREAM_ID']}, chunk_id: {message['CHUNK_ID']} (x:{_tmp[i]["x"]},y:{_tmp[i]["y"]}) , Load Balancer: {lb}({_tmp[i]["lbx"]},{_tmp[i]["lby"]}) )")
                asyncio.run(send_request(lb, measurement, ms, headers, Get_data, message, max_probe_n))
                print(f"received data: stream_id: {message['STREAM_ID']}, chunk_id: {message['CHUNK_ID']}")
                time.sleep(1/10)

        _sim_dt = _sim_dt + timedelta(seconds=1)


def chop_request(sim_end_dt:datetime) -> dict:
    i,j = 0,0
    measurement = 'Active_Service'
    LoadBalancers = Get_Load_Balancers_URL(measurement, ms)

    for key,value in SYM_REQ.items():
        st_dt = value['start_time']
        duration = value['playtime']
        str_id = value['stream_id']
        end_dt = st_dt + timedelta(seconds=duration)
        trsh_dt = min(end_dt,sim_end_dt)
        _dt = st_dt

        def get_closest_lb_addr(u, x, y):
            u['Distance'] = ((x - u['x'])) ** 2 + ((y - u['y']) ** 2)
            closest = u.loc[u['Distance'].idxmin()]
            return closest['Host'],closest["x"],closest["y"]
        # find the closest load_balancer per session
        load_balancer_host, lb_x,lb_y =get_closest_lb_addr(LoadBalancers,value["x"],value["y"])

        j=0
        while _dt < trsh_dt:
            SYM_CHUNK_REQ[f"req_{i}"] = {"stream_id":str_id, 'chunk_id':j ,'start_time':_dt, 'duration':CHNUK_LENGTH_s,"x":value["x"],"y":value["y"],"lb":load_balancer_host,"lbx":lb_x,"lby":lb_y }
            _dt = _dt + timedelta(seconds=CHNUK_LENGTH_s)
            j = j + 1
            i=i+1
    return SYM_CHUNK_REQ


def Get_Load_Balancers_URL(mes, ms) -> str:
    """ we query all the available load_balancers"""
    lb_s = ms.Query_Services_URL(mes,'L')
    return lb_s

def get_random_coordinates():
    x=random.uniform(-100,100)
    y=random.uniform(-100,100)
    return x,y

if __name__ == "__main__":

    format = '%Y-%m-%d_%H:%M:%S'

    if len(sys.argv) != 4:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL, Simulation start time, simulation duration (s)!")
        exit(1)

    influx_DB_url = sys.argv[1]
    token = os.environ.get("INFLUXDB_TOKEN")
    measurement = 'Active_Service'
    #bucket = "CDN"
    #client = InfluxDBClient3(url=influx_DB_url, token=token,database=bucket)

    max_probe_n = 10

    try:
        sim_start_dt = datetime.strptime(str(sys.argv[2]).split('.')[0],format)
        sim_end_dt = sim_start_dt + timedelta(seconds=int(sys.argv[3]))
    except:
        print("Unable to cast 1st parameter as time or 2nd parmereter as duration (min).")
        sys.exit(2)

    ms = Micro_service.Micro_service()
    if not ms.check_DB_Health(Influx_db_url=influx_DB_url):
        print(f"Simulation - db health check , Message: Unable to reach Influx DB on URL: {influx_DB_url}")
        exit(2)

    read_lines = 0
    max_line=10

    locations={}

    with open('tv_viewing_data.csv',mode='r') as source_file:
        reader = csv.reader(source_file,)
        next(reader, None)
        for row in reader:
            #assign random coordinates for each entry
            # TODO might be changing when client in on the move
            x,y=get_random_coordinates()
            cons_start_dt = datetime.strptime(str(row[2]).split('.')[0], '%Y-%m-%d %H:%M:%S')
            if  sim_start_dt<= cons_start_dt <= sim_end_dt and read_lines < max_line:
                SYM_REQ[f"data_{read_lines}"] = {"stream_id":int(row[0]), 'playtime':int(row[1]),'start_time':cons_start_dt,"x":x,"y":y}
                read_lines =read_lines+1

    SYM_CHUNK_REQ = chop_request(sim_end_dt)
    del SYM_REQ

    print("Symulation STARTS")
    start_simulation(sim_start_dt, sim_end_dt, SYM_CHUNK_REQ, max_probe_n, ms)
    print("Symulation ENDS")
