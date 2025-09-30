from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS

import socket
import os, datetime, pytz


class Micro_service:

    def __init__(self):
        pass

    def check_DB_Health(self,Influx_db_url:str) -> bool:

        client = InfluxDBClient(url=Influx_db_url, token=os.environ.get("INFLUXDB_TOKEN"), org="ELTE", )
        if client.ping():
            client.__del__()
            return True
        else:
            client.__del__()
            return False

    def Get_my_ip_address(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]

    # TODO: A környezeti változókba betenni a token, név, jelszó értéket
    def Register_Active_Service_Into_DB(self,Influx_db_url:str, my_url: str, type:str, active:int):

        token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'Active_Service'

        bucket = "CDN"

        timezone = "Europe/Budapest"

        client = InfluxDBClient(url=Influx_db_url, token = token, org='ELTE', username='cdn', password='Lippike1982')

        write_api = client.write_api(write_options=SYNCHRONOUS)

        json_body = {
            "measurement": measurement,
            "tags": {
                'Type': f'{type}',
                'Host': my_url
            },
            "time": datetime.datetime.now(pytz.timezone(timezone)),
            "fields":
                {"Active": active}
        }
        write_api.write(bucket=bucket, record=json_body, org='ELTE')

    # TODO: A környezeti változókba betenni a token, név, jelszó értéket
    def Log_Info(self,Influx_db_url:str, my_url: str, type:str, message:str):
        token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'LogInfo'
        bucket = "CDN"
        timezone = "Europe/Budapest"

        client = InfluxDBClient(url=Influx_db_url, org='ELTE',
                                username='cdn', password='Lippike1982')

        write_api = client.write_api(write_options=SYNCHRONOUS)

        json_body = {
                    "measurement": measurement,
                    "tags":
                        {
                        'Host': my_url,
                        'Type': type
                        },
                    "time": datetime.datetime.now(pytz.timezone(timezone)),
                    "fields":
                        {
                        "message": message
                        }
                    }
        write_api.write(bucket=bucket, record=json_body, org='ELTE')

        # TODO: A környezeti változókba betenni a token, név, jelszó értéket


    def Log_Consumption(self, Influx_db_url: str, my_url: str, type: str, cons_w: float, load_perc:float):

        token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'Consumption_Load'
        bucket = "CDN"
        timezone = "Europe/Budapest"

        client = InfluxDBClient(url=Influx_db_url, org='ELTE',
                                username='cdn', password='Lippike1982')

        write_api = client.write_api(write_options=SYNCHRONOUS)

        json_body = {
            "measurement": measurement,
            "tags":
                {
                    'Host': my_url,
                    'Type': type
                },
            "time": datetime.datetime.now(pytz.timezone(timezone)),
            "fields":
                {
                    "consumption(W)": float(cons_w),
                    "load(%)": float(load_perc)
                }
        }

        write_api.write(bucket=bucket, record=json_body, org='ELTE')


    def Query_Services_URL(self,client, bucket, measurement:str, type:str):
        query_api = client.query_api()

        start = "1970-01-01T00:00:00Z"
        stop = "2261-05-29T00:00:00Z"

        query_text = f'from(bucket:"{bucket}")\
        |> range(start: {start}, stop: {stop})\
        |> filter(fn:(r) => r._measurement == "{measurement}")\
        |> filter(fn:(r) => r.Type == "{type}")'

        tables = query_api.query(query_text)
        return tables[0].records[0].values["Host"]
