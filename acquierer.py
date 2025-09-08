import Micro_service
import requests
import json
import sys
from flask import Flask, request
from influxdb_client import InfluxDBClient
import os
from cachetools import LRUCache

CACHE = {}
STORAGE = {}

TYPE = 'A'
app = Flask(__name__)


#TODO: Implement Caching algorithm here, based on Emese's commands
# LRU as example
#TODO: constuktor megy a main-be, beszúrást itthagyni!!!!!


def Put_data_In_Cache(storage_id:str, data:str, maxsize:int) -> str:


    LRU = LRUCache(maxsize=maxsize)


    LRU.__setitem__(storage_id,data)


    CACHE["0_0"] = data
    # if storage_id == -1 then data was not presented in storage
    # if storage_id != -1 then data is in storage
    return "0_0"








def Is_Data_in_Cache(stream_id:int, chunk_id:int) -> str:
    dict_key = f'{stream_id}_{chunk_id}'
    if dict_key in CACHE.keys():
        return dict_key
    else:
        return -1

def Is_Data_in_Storage(stream_id:int, chunk_id:int) -> str:
    dict_key = f'{stream_id}_{chunk_id}'
    if dict_key in STORAGE.keys():
        return dict_key
    else:
        return -1

def Get_Fetchers_URL(client,bucket,mes) -> str:
    ms = app.config['my_ms_provider']
    url = ms.Query_Services_URL(client,bucket,mes,'F')
    return url

@app.route("/Get_data", methods=["GET", "POST"])    # external call from Deliverer.
def get_data():

    ms = app.config['my_ms_provider']
    my_host = app.config['my_host']
    my_port = app.config['my_port']
    requestor_URL = f"http://{request.remote_addr}"  # Deliverer's URL
    influx_DB_url = app.config['Influx_DB_URL']

    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Datarequest got from deliverer on URL {requestor_URL}:5003")

    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"deccompressing stream_id and chunk id START")
    data = request.get_json()
    stream_id = data["CHUNK_ID"]
    chunk_id = data["STREAM_ID"]
    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"deccompressed stream_id {stream_id} and chunk id {chunk_id}")







    cache_id = Is_Data_in_Cache(stream_id,chunk_id)

    if cache_id == -1:                                      # if data not in cache
        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content not found in cache!")
        storage_id = Is_Data_in_Storage(stream_id,chunk_id)

        if storage_id != -1: # 1_12                         # if data in storage
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content found in storage!")
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Put data into Cache")
            cache_id = Put_data_In_Cache(storage_id)
        else:          # data is neither in cache nor storage
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Content found neither in cache nor in storage!")
            measurement = 'Active_Service'
            bucket = "CDN"
            token = os.environ.get("INFLUXDB_TOKEN")

            client = InfluxDBClient(url=app.config['Influx_DB_URL'], token=token, org='ELTE',
                                    username='cdn', password='Lippike1982')

            Fetchers_URL = Get_Fetchers_URL(client, bucket, measurement)
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Got fetcher's URL: {Fetchers_URL}")

            data = request.get_json()
            stream_id = data["CHUNK_ID"]
            chunk_id = data["STREAM_ID"]
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE,f"Get stream_id {stream_id} and chunk_id {chunk_id} from request")

            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Send request to Fetcher on URL: {Fetchers_URL}")
            Get_data = "/Get_data"
            headers = {'Content-type': 'application/json'}
            message = {'URL': ms.Get_my_ip_address(),
                       'STREAM_ID': stream_id,
                       'CHUNK_ID': chunk_id}

            response = requests.post(url=f"http://{Fetchers_URL}{Get_data}", data=json.dumps(message), headers=headers)
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Got respond from Fetcher on URL: {Fetchers_URL}")
            data = response.text.replace('"','')
            ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Put data into Cache")
            cache_id = Put_data_In_Cache(-1,data )

    data = CACHE[cache_id]
    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Send respond to deliverer on URL {requestor_URL}:5003")
    return data


if __name__ == "__main__":

    if len(sys.argv) != 2:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL!")
        exit(1)

        # Received URL as Influx DB's URL.
    influx_DB_url = sys.argv[1]

    ms = Micro_service.Micro_service()

    app.config['my_ms_provider'] = ms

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
    app.run(debug=True, host=host, port=port)
