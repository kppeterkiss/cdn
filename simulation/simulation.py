

from flask import Flask, request
from microservice import Micro_service
import requests
import json
import sys
from influxdb_client import InfluxDBClient
import os
import random

def Get_Load_Balancers_URL(client,bucket,mes, ms) -> str:
    url = ms.Query_Services_URL(client,bucket,mes,'L')
    return url


def Sym_one_Req(stream_id, chunk_id):

    message = {
        'URL': ms.Get_my_ip_address(),
        'STREAM_ID': stream_id,
        'CHUNK_ID': chunk_id
    }
    headers = {'Content-type': 'application/json'}

    LoadBalancer_URL = Get_Load_Balancers_URL(client, bucket, measurement, ms)

    Get_data = "/Get_data"
    response = requests.post(url=f"http://{LoadBalancer_URL}{Get_data}", data=json.dumps(message), headers=headers)
    print(f"{stream_id}, {chunk_id}, {response.text}")


if __name__ == "__main__":


    if len(sys.argv) != 2:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL!")
        # if testing locally, with containerized influx
        influx_DB_url = "http://0.0.0.0:8181"
        print(f"Using default address: {influx_DB_url}")
    else:
        # Received URL as Influx DB's URL.
        influx_DB_url = sys.argv[1]

    token = os.environ.get("INFLUXDB_TOKEN")
    client = InfluxDBClient(url=influx_DB_url, token=token, org='ELTE',
                            username='cdn', password='Lippike1982')
    measurement = 'Active_Service'
    bucket = "CDN"

    ms = Micro_service.Micro_service()

    stream_id = 1
    chunks = range(3)

    for i in range(10):
        chunk_id = random.choice(chunks)
        Sym_one_Req(stream_id,chunk_id)





