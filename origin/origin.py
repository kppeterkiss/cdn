from flask import Flask, request
from microservice import Micro_service
import requests
import json
import sys
from power_profile import power_profile
import time

# Initiating a Flask application
app = Flask(__name__)
TYPE = 'O'


#TODO: use stream_id and chunk_id insteadt of constant data respond if needed!!
def get_chunk(stream_id:str, chunk_id:str):
    data = {'Data':'010101010101'}
    return data


@app.route("/Get_data", methods=["GET", "POST"])
def Get_Data():

    pp = app.config['my_power_profile']
    ms = app.config['my_ms_provider']
    my_host = app.config['my_host']
    my_port = app.config['my_port']
    requestor_URL = f"http://{request.remote_addr}"
    influx_DB_url = app.config['Influx_DB_URL']

    pp.inc_act_req_num()

    ms.Log_Info( f"{my_host}:{my_port}", TYPE, f"Datarequest got from fetcher on URL {requestor_URL}:5001")


    data = request.get_json()
    chunk_id = data["CHUNK_ID"]
    stream_id = data["STREAM_ID"]
    print(f"request  data (F): stream_id: {stream_id}, chunk_id: {chunk_id}")
    ms.Log_Info( f"{my_host}:{my_port}", TYPE, f"Get stream_id {stream_id} and chunk_id {chunk_id} from request")

    ms.Log_Info( f"{my_host}:{my_port}", TYPE, f"Get Data for response!")
    Data = get_chunk(stream_id,chunk_id)

    ms.Log_Info( f"{my_host}:{my_port}", TYPE, f"Send response to fetcher on URL: {requestor_URL}:5001")
    print(f"sending data (O): stream_id: {stream_id}, chunk_id: {chunk_id}")
    ms.Log_Consumption( f"{host}:{port}", TYPE, pp.get_act_cons_w(), pp.get_act_load_perc())
    time.sleep(1)
    pp.dec_act_req_num()
    return json.dumps(Data['Data'])


# Running the API
if __name__ == "__main__":

    if len(sys.argv) != 2:  # Need Influx DB's URL as input parameter
        print("Missing input parameter: Influx DB's URL!")
        # if testing locally, with containerized influx
        influx_DB_url = "http://0.0.0.0:8181"
        print(f"Using default address: {influx_DB_url}")

    else:
        #exit(1)

        # Received URL as Influx DB's URL.
        influx_DB_url = sys.argv[1]

    ms = Micro_service.Micro_service()
    pp = power_profile()

    app.config['my_ms_provider'] = ms
    app.config['my_power_profile'] = pp

    host = ms.Get_my_ip_address()
    app.config['my_host'] = host

    port=5000
    app.config['my_port'] = port

    if not ms.check_DB_Health(Influx_db_url=influx_DB_url):
        print(f"My URL: {host}:{port}, My TYPE: {TYPE}, Message: Unable to reach Influx DB on URL: {influx_DB_url}")
        exit(2)

    app.config['Influx_DB_URL']=influx_DB_url
    # Influx DB's URL is valid, communication SUCCESFULL.

    ms.Log_Info( f"{host}:{port}", TYPE, f"Register self as Active Service")
    ms.Register_Active_Service_Into_DB(influx_DB_url, f'{host}:{port}', TYPE,1)
    ms.Log_Consumption(f"{host}:{port}",TYPE,pp.get_act_cons_w(),pp.get_act_load_perc())
    app.run(debug=True, host=host, port=port)
