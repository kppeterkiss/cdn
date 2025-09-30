from influxdb_client import InfluxDBClient
import os, datetime
import pytz

from influxdb_client.client.write_api import SYNCHRONOUS

# Create database with InfluxDB Command Line Interface:
# https://docs.influxdata.com/influxdb/v1/introduction/get-started/

# Influx db client 2.0 documentation
# https://github.com/influxdata/influxdb-client-python?tab=readme-ov-file#installation


def empty_bucket(bucket, org, client, measurement):
    #        2009-01-01T23:00:00Z
    start = "1970-01-01T00:00:00Z"
    stop =  "2261-05-29T00:00:00Z"
    delete_api = client.delete_api()
    delete_api.delete(start, stop, f'_measurement="{measurement}"', bucket=bucket, org=org)


def insert_point(client, act:int, meas:str,timezone:str):
    write_api = client.write_api(write_options=SYNCHRONOUS)

    json_body = {
        "measurement": meas,
        "tags": {
            'Type': 'A',
            'Host': url
        },
        "time": datetime.datetime.now(pytz.timezone(timezone)),
        "fields":
            {"Active": act}
    }
    write_api.write(bucket=bucket, record=json_body, org=org)


def query(client, value:int, day_min:str,bucket):
    query_api = client.query_api()
    tables = query_api.query(f'from(bucket:"{bucket}") |> range(start: -{value}{day_min})')
    return tables


if __name__ == "__main__":

    token = os.environ.get("INFLUXDB_TOKEN")
    org = "ELTE"
    url = "http://localhost:8086"
    bucket = "CDN"
    measurement = 'LogInfo'
    timezone = "Europe/Budapest"

    client = InfluxDBClient(url=url, token=token, org=org, username='cdn', password='Lippike1982')

    empty_bucket(bucket=bucket,org=org,client=client,measurement='Active_Service')
    empty_bucket(bucket=bucket, org=org, client=client, measurement='LogInfo')
    empty_bucket(bucket=bucket, org=org, client=client, measurement='Consumption_Load')
    #insert_point(client, 0,measurement,timezone)
    #insert_point(client, 1, measurement, timezone)

    query_result = query(client,100,'d',bucket)
    print(query_result)
    #print(query_result[0].records[1].values['_value'])
