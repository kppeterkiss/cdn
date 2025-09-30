from flask import Flask, request, json, Response
import Micro_service
from cachetools import LRUCache
import random

app = Flask(__name__)

#FLASK SOCKET IO - real time data processing
# https://medium.com/the-research-nest/how-to-log-data-in-real-time-on-a-web-page-using-flask-socketio-in-python-fb55f9dad100

# FLASK
#https://www.tutorialspoint.com/flask/flask_templates.htm

#FastAPI
#https://fastapi.tiangolo.com/tutorial/

# LOGGING TO DB
# https://stackoverflow.com/questions/2314307/python-logging-to-database

#@app.route('/')
#def index():
#   return '<html><body><h1>Hello World</h1></body></html>'

# SERVER
# nyitott kérdés az origin szerveren hogyan jelenik meg az a tartalom, amit én felhasználó elkérek.


# Origin:
# file vagdosás és chunk -ok küldését kell szimulálni a CDN-en.
# Skálázható legyen: több szerver be és ki
# adat minősg romlás esetén alacsonyabb felbontású (más forrás) küldése.

#INflux db client V2.0
# https://github.com/influxdata/influxdb-client-python?tab=readme-ov-file#installation



# INFLUX DB CREDENTIALS
#   Active	Name			    URL			            Org
#   *	    influx_db.config	http://localhost:8086	ELTE



def get_chunk_2(stream_id:str, chunk_id:str):
    data = {'Data':'010101010101'}
    return data

def get_chunk(stream_id:str, chunk_id:str):
    data = {'Data':'010101010101'}
    return data


# The endpoint of our flask app

@app.route(rule="/Get_data", methods=["GET", "POST"])
def handle_request():
    _rnd = random.random()
    print(_rnd)
    if _rnd >= 0.7:
        data = request.get_json()
        chunk_id = data["CHUNK_ID"]
        stream_id = data["STREAM_ID"]
        Data = get_chunk(stream_id, chunk_id)
        print(f"requested: stream_id:{stream_id}, chunk_id: {chunk_id}")
        return json.dumps(Data['Data'])
    else:
        r = Response()
        r.status_code = 500
        return r

@app.before_request
def before_request_func():
    print("before_request executing!")


@app.after_request
def after_request_func(response):
    print("after_request executing!")
    return response


@app.route("/init", methods=["GET", "POST"])
def on_start_up():
    return("On_start_up, generate request swarm!")





CACHE = {}

if __name__ == "__main2__":

    CACHE = LRUCache(maxsize=10)

    for i in range(10):
        for j in range(10):
            a = CACHE.__setitem__(f"{i+j}",i+j)
            print(f"{i} {j}", a, CACHE)

# Running the API
if __name__ == "__main__3":


    ms = Micro_service.Micro_service()

    app.config['my_ms_provider'] = ms

    host = ms.Get_my_ip_address()
    app.config['my_host'] = host

    port=5000
    app.config['my_port'] = port

    print(app.config['my_host'],app.config['my_port'])
    app.run(debug=True, host=host, port=port)

# Running the API
if __name__ == "__main__":

    port=5000
    app.run(debug=True, port=port)
