# Importing required packages
from flask import Flask, request, jsonify
from influxdb import InfluxDBClient
from microservice import Micro_service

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



# The endpoint of our flask app
@app.route(rule="/", methods=["GET", "POST"])
def handle_request():
    print("index running!")
    # The GET endpoint
    if request.method == "GET":
        return "This is the GET Endpoint of flask API."

    # The POST endpoint
    if request.method == "POST":
        # accesing the passed payload
        payload = request.get_json()
        # capitalizing the text
        cap_text = payload['text'].upper()
        # Creating a proper response
        response = {'cap-text': cap_text}
        # return the response as JSON
        return jsonify(response)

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





# def Connect_To_InfluxDB(host:str, port:int, username:str, password:str, databasename:str):
#     client = InfluxDBClient(host=host, port=port, username=username,
#                             password = password, ssl=True, verify_ssl=True)
#     client.switch_database('CDN')
#     json_body = {
#         "measurement" : tablename,
#         "tags": {}
#         "time": "2018-03-30T8:02:00Z",
#         "fields": {"duration":129}
#     }


# pass python object to flask:
#https://stackoverflow.com/questions/14860007/pass-another-object-to-the-main-flask-application

def create_app(ms: Micro_service):


    return app


# Running the API
if __name__ == "__main__2":


    ms = Micro_service.Micro_Service()
    app.config['my_ms_provider'] = ms

    host = ms.Get_my_ip_address()
    app.config['my_host'] = host

    port=5000
    app.config['my_port'] = port

    print(app.config['my_host'],app.config['my_port'])
    app.run(debug=True, host=host, port=port)
