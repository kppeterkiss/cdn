import Micro_service
import requests
import json
import sys
from flask import Flask, request
from influxdb_client import InfluxDBClient
import os
from cachetools import LRUCache, LFUCache
from power_profile import power_profile

CACHE = {}
STORAGE = {}

TYPE = 'A'
app = Flask(__name__)


def Put_data_In_Cache(key:str,data:str=""):
        CACHE.__setitem__(key,data)

def is_key_in_mem(key:str, mem_type:str) -> str:
    if mem_type == 'c':
        return key if key in CACHE.keys() else -1
    elif mem_type == 's':
        return key if key in STORAGE.keys() else -1
    else:
        return -1


def Get_Fetchers_URL(client,bucket,mes) -> str:
    ms = app.config['my_ms_provider']
    url = ms.Query_Services_URL(client,bucket,mes,'F')
    return url

@app.route("/Get_data", methods=["GET", "POST"])    # external call from Deliverer.
def get_data():

    pp = app.config['my_power_profile']
    ms = app.config['my_ms_provider']
    my_host = app.config['my_host']
    my_port = app.config['my_port']
    requestor_URL = f"http://{request.remote_addr}"  # Deliverer's URL
    influx_DB_url = app.config['Influx_DB_URL']

    pp.inc_act_req_num()

    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Datarequest got from deliverer on URL {requestor_URL}:5003")

    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"deccompressing stream_id and chunk id START")
    data = request.get_json()
    chunk_id = data["CHUNK_ID"]
    stream_id = data["STREAM_ID"]
    print(f"request data (D): stream_id: {stream_id}, chunk_id: {chunk_id}")
    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"deccompressed stream_id {stream_id} and chunk id {chunk_id}")
    key = f"{stream_id}_{chunk_id}"

    _id = is_key_in_mem(key,'c')

    if _id != -1:
        print(f"data found in cache (A): stream_id: {stream_id}, chunk_id: {chunk_id}")
    # if data not in cache
    else:
        print(f"data not in cache (A): stream_id: {stream_id}, chunk_id: {chunk_id}")
        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content not found in cache!")
        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content checking in storage!")
        _id = is_key_in_mem(key,'s')

        # if data in storage
        if _id != -1: # 1_12
            print(f" data in storage(A): stream_id: {stream_id}, chunk_id: {chunk_id}")
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content found in storage!")
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Put content into Cache from storage.")

            Put_data_In_Cache(key=_id,data=STORAGE[key])

        # data is neither in cache nor in storage
        else:
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content found neither in cache nor in storage!")
            measurement = 'Active_Service'
            bucket = "CDN"
            token = os.environ.get("INFLUXDB_TOKEN")

            client = InfluxDBClient(url=app.config['Influx_DB_URL'], token=token, org='ELTE',
                                    username='cdn', password='Lippike1982')

            Fetchers_URL = Get_Fetchers_URL(client, bucket, measurement)
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Got fetcher's URL: {Fetchers_URL}")

            data = request.get_json()
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE,f"Get stream_id {stream_id} and chunk_id {chunk_id} from request")
            chunk_id = data["CHUNK_ID"]
            stream_id = data["STREAM_ID"]

            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Send request to Fetcher on URL: {Fetchers_URL}")
            Get_data = "/Get_data"
            headers = {'Content-type': 'application/json'}
            message = {'URL': ms.Get_my_ip_address(),
                       'STREAM_ID': stream_id,
                       'CHUNK_ID': chunk_id}

            print(f"request data (A): stream_id: {stream_id}, chunk_id: {chunk_id}")
            response = requests.post(url=f"http://{Fetchers_URL}{Get_data}", data=json.dumps(message), headers=headers)
            print(f"receive data (A): stream_id: {stream_id}, chunk_id: {chunk_id}")
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Got respond from Fetcher on URL: {Fetchers_URL}")
            data = response.text.replace('"','')
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Put data into Cache")
            print(f"Putting data into cache(A): stream_id: {stream_id}, chunk_id: {chunk_id}")
            Put_data_In_Cache(key=key, data=data)

    data = CACHE[key]
    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Send respond to deliverer on URL {requestor_URL}:5003")
    print(f"sending data (A): stream_id: {stream_id}, chunk_id: {chunk_id}")
    ms.Log_Consumption(influx_DB_url, f"{host}:{port}", TYPE, pp.get_act_cons_w(), pp.get_act_load_perc())
    pp.dec_act_req_num()
    return data


if __name__ == "__main__":

    if len(sys.argv) != 3:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL, max size of cache!")
        exit(1)

        # Received URL as Influx DB's URL.
    influx_DB_url = sys.argv[1]
    maxsize = int(sys.argv[2])

    CACHE = LFUCache(maxsize=maxsize)
    STORAGE = LFUCache(maxsize=maxsize*100)

    ms = Micro_service.Micro_service()
    pp = power_profile()

    app.config['my_ms_provider'] = ms
    app.config['my_power_profile'] = pp

    host = ms.Get_my_ip_address()
    app.config['my_host'] = host

    port = 5002
    app.config['my_port'] = port

    if not ms.check_DB_Health(influx_DB_url):
        print(f"My URL: {host}:{port}, My TYPE: {TYPE}, Message: Unable to reach Influx DB on URL: {influx_DB_url}")
        exit(2)

    app.config['Influx_DB_URL'] = influx_DB_url

    ms.Log_Info(influx_DB_url, f"{host}:{port}", TYPE, f"Register self as Active Service")
    ms.Register_Active_Service_Into_DB(influx_DB_url, f'{host}:{port}', TYPE, 1)
    ms.Log_Consumption(influx_DB_url,f"{host}:{port}",TYPE,pp.get_act_cons_w(),pp.get_act_load_perc())
    app.run(debug=True, host=host, port=port)
