from influxdb_client import InfluxDBClient
import ipaddress
# Importing required packages
import requests
import json
import re
import Micro_service

# Composing a payload for API
#message = {'text': 'The beauty of the world is greatly dependent on the eyes seeing it.'}
# Defining content type for our payload
#headers = {'Content-type': 'application/json'}
# Sending a post request to the server (API)
#response = requests.post(url="http://10.10.116.104:5000", data=json.dumps(message), headers=headers)
# Printing out the response of API
#print(response.text)

# Run custom code after
# https://stackoverflow.com/questions/27465533/run-code-after-flask-application-has-started

# LOG DB
# https://stackoverflow.com/questions/2314307/python-logging-to-database

# From Python to Influx DB
#https://docs.influxdata.com/influxdb/cloud/api-guide/client-libraries/python/
# https://www.influxdata.com/blog/getting-started-python-influxdb/

# 0. Service should know Ip address and Port of Influx DB
# 1. Service start
# 2. Register self into Influx DB, with IP Address and Port
# 3. LOG into INflux DB
# 4. Refresh information in Influx DB related to Self Service


# Composing a payload for API
#message = {'text': 'The beauty of the world is greatly dependent on the eyes seeing it.'}
# Defining content type for our payload
#headers = {'Content-type': 'application/json'}
# Sending a post request to the server (API)
#response = requests.post(url="http://10.10.116.104:5000", data=json.dumps(message), headers=headers)
# Printing out the response of API
#print(response.text)


#-------------------|
# Acting as USER    |
#-------------------|


if __name__ == "__main__":

    ms = Micro_service.Micro_service()

    message = {
                'URL':ms.Get_my_ip_address(),
                'STREAM_ID':5,
                'CHUNK_ID':12
              }
    headers = {'Content-type': 'application/json'}

    LoadBalancer_URL = "http://192.168.8.159:5004"


    Get_data = "/Get_data"
    response = requests.post(url=f"{LoadBalancer_URL}{Get_data}",data=json.dumps(message), headers=headers)
    print(response.text)

    #if request.method == "POST":
    #    payload = request.get_json()
    #    print(request.remote_addr)
    #    print(payload)

    # Request object must contain requestor's URL
        #requests.post(url=requestor_URL, data=json.dumps(Data), headers=header)

