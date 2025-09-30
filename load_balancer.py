import Micro_service
import requests
import json
import sys
from flask import Flask, request, Response
from influxdb_client import InfluxDBClient
import os
from power_profile import power_profile
import random

CACHE = {}
STORAGE = {}

TYPE = 'L'
app = Flask(__name__)


#TODO: According to Load balancer strategy
def Select_Deliverer(client,bucket,mes) -> str:
    ms = app.config['my_ms_provider']
    url = ms.Query_Services_URL(client,bucket,mes,'D')
    return url


@app.route("/Get_data", methods=["GET", "POST"])    # external call from Deliverer.
def get_data():

    pp = app.config['my_power_profile']
    ms = app.config['my_ms_provider']
    my_host = app.config['my_host']
    my_port = app.config['my_port']
    requestor_URL = f"http://{request.remote_addr}"  # Acquierer's URL
    measurement = 'Active_Service'
    bucket = "CDN"
    token = os.environ.get("INFLUXDB_TOKEN")
    influx_DB_url = app.config['Influx_DB_URL']

    pp.inc_act_req_num()

    client = InfluxDBClient(url=app.config['Influx_DB_URL'], token=token, org='ELTE',
                            username='cdn', password='Lippike1982')


    ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Datarequest got from user on URL {requestor_URL}") # USER

    _rnd = random.Random()
    if _rnd > 0.95:                 # 5% chance of lost request, status code = 500
        return Response(status=500)
    else:

        data = request.get_json()
        chunk_id = data["CHUNK_ID"]
        stream_id = data["STREAM_ID"]
        print(f"request data (U): stream_id: {stream_id}, chunk_id: {chunk_id}")

        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE,
                    f"Get stream_id {stream_id} and chunk_id {chunk_id} from request")

        Deliverer_URL = Select_Deliverer(client, bucket, measurement)
        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Got deliverer's URL: {Deliverer_URL}")

        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Send request to deliverer to URL: {Deliverer_URL}")
        Get_data = "/Get_data"
        headers = {'Content-type': 'application/json'}
        message = {'URL': ms.Get_my_ip_address(),
                   'STREAM_ID': stream_id,
                   'CHUNK_ID': chunk_id}
        print(f"request data(L): stream_id: {stream_id}, chunk_id: {chunk_id}")
        response = requests.post(url=f"http://{Deliverer_URL}{Get_data}", data=json.dumps(message), headers=headers)
        print(f"receive data (L): stream_id: {stream_id}, chunk_id: {chunk_id}")
        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Got respond from deliverer on URL: {Deliverer_URL}")
        ms.Log_Info(influx_DB_url, f"{my_host}:{my_port}", TYPE, f"Send respond to user on URL {requestor_URL}")
        print(f"sending data (L): stream_id: {stream_id}, chunk_id: {chunk_id}")
        ms.Log_Consumption(influx_DB_url, f"{host}:{port}", TYPE, pp.get_act_cons_w(), pp.get_act_load_perc())
        pp.dec_act_req_num()
        return response.text


if __name__ == "__main__":

    if len(sys.argv) != 2:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL!")
        exit(1)

        # Received URL as Influx DB's URL.
    influx_DB_url = sys.argv[1]

    ms = Micro_service.Micro_service()
    pp = power_profile()

    app.config['my_ms_provider'] = ms
    app.config['my_power_profile'] = pp

    host = ms.Get_my_ip_address()
    app.config['my_host'] = host

    port = 5004
    app.config['my_port'] = port

    if not ms.check_DB_Health(influx_DB_url):
        print(f"My URL: {host}:{port}, My TYPE: {TYPE}, Message: Unable to reach Influx DB on URL: {influx_DB_url}")
        exit(2)

    app.config['Influx_DB_URL'] = influx_DB_url

    ms.Log_Info(influx_DB_url, f"{host}:{port}", TYPE, f"Register self as Active Service")
    ms.Register_Active_Service_Into_DB(influx_DB_url, f'{host}:{port}', TYPE, 1)
    ms.Log_Consumption(influx_DB_url,f"{host}:{port}",TYPE,pp.get_act_cons_w(),pp.get_act_load_perc())
    app.run(debug=True, host=host, port=port)
