import json
import logging
#import pandas
from time import sleep

from influxdb_client_3 import InfluxDBClient3, Point, write_client_options, WriteOptions, InfluxDBError, WriteType

import socket
import os, datetime, pytz

logger = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.DEBUG
)


from pandas.io.sql import table_exists
    # With batching mode, define callbacks to execute after a successful or
    # failed write request.
    # Callback methods receive the configuration and data sent in the request.


def success(self, data: str):
    print(f"Successfully wrote batch: data: {data}")


def error(self, data: str, exception: InfluxDBError):
    print(f"Failed writing batch: config: {self}, data: {data} due: {exception}")


def retry(self, data: str, exception: InfluxDBError):
    print(f"Failed retry writing batch: config: {self}, data: {data} retry: {exception}")

    # Configure options for batch writing.


write_options = WriteOptions(write_type=WriteType.batching,
                                batch_size=1,
                             flush_interval=10,
                             jitter_interval=10,
                             retry_interval=500,
                             max_retries=5,
                             max_retry_delay=1000,
                             exponential_base=2)

# Create an options dict that sets callbacks and WriteOptions.
wco = write_client_options(success_callback=success,
                           error_callback=error,
                           retry_callback=retry,
                           write_options=write_options)


class Micro_service:


    def __init__(self):
        logger.debug(f"Current working directory:{ os.getcwd()}")
        if os.environ.get("${INFLUXDB_TOKEN}"):
            logger.debug(f"Environment variable INFLUXDB_TOKEN is set.")
            pass
        with open('./admin_token.json') as f:
            d=json.load(f)
            logger.debug(f"setting INFLUXDB_TOKEN -> {d['token']}")
            os.environ["INFLUXDB_TOKEN"] = d['token']
        self.client=None



    def check_DB_Health(self,Influx_db_url:str,db:str="CDN") -> bool:
        #token="apiv3_bUkzmjxXF6zW4E6J-3syy9nxP3td39mZP99j9Aja_fDCI47bpEB_uIaI-OS0G8Xwygq2t0zpkhcFLCS3fcNPpg"
        #client = InfluxDBClient(url=Influx_db_url, token=token )
        self.client = InfluxDBClient3(host=Influx_db_url, token=os.environ.get("INFLUXDB_TOKEN"),database=db,write_client_options=wco)
        for trial in range(3):
            logger.debug(f"Influx Connection Trial {trial+1}")
            try:
                if self.client.get_server_version():

                    #self.client.__del__()
                    return True
            except Exception as e:
                logger.warn(f"InfluxDB connection failed: {e}")
                logger.warn(f"InfluxDB connection retry in 3 seconds")
                sleep(3)

        del self.client
        return False
    '''
    import docker

    def get_container_ip(container_name):
        client = docker.from_env()
        container = client.containers.get(container_name)
        ip_address = container.attrs['NetworkSettings']['IPAddress']
        return ip_address
    '''

    #print(get_container_ip("your_container_name"))
    def Get_my_ip_address(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    # TODO: A környezeti változókba betenni a token, név, jelszó értéket
    def Register_Active_Service_Into_DB(self, my_url: str, type:str, active:int):

        #token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'Active_Service'

        bucket = "CDN"

        timezone = "Europe/Budapest"

        #client = InfluxDBClient3(url=Influx_db_url, token = token)
        point = (Point(measurement).tag("Type", type)
                 .tag("Host", my_url)
                 .time(datetime.datetime.now())
                 .field("Active",active))
        retry = 10
        i = 0
        while i<retry:
            try:
                self.client.write(point)
                print(f'Service {type} registered: {my_url}')
                break
            except Exception as e:
                print(f'Registering service failed {e}.')
                i+=1
                print(f'Registering service retry: {i}/{retry}.')
        '''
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
        write_api.write(bucket=bucket, record=json_body)
        '''

    def Log_Consumption(self,  my_url: str, type: str, cons_w: float, load_perc:float):

        token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'Consumption_Load'
        bucket = "CDN"
        timezone = "Europe/Budapest"
        '''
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
        '''
        point = (Point(measurement).tag("Type", type)
                 .tag("Host", my_url)
                 .time(datetime.datetime.now())
                 .field("consumption(W)", float(cons_w))
                 .field("load(%)", float(load_perc)))

        self.client.write(point)

    # TODO: A környezeti változókba betenni a token, név, jelszó értéket
    def Log_Info(self, my_url: str, type:str, message:str):
        #token = os.environ.get("INFLUXDB_TOKEN")
        measurement = 'LogInfo'
        #bucket = "CDN"
        timezone = "Europe/Budapest"

        #client = InfluxDBClient3(url=Influx_db_url,token=token,database=bucket)
        point = (Point(measurement).tag("Type", type)
                 .tag("Host", my_url)
                 .time(datetime.datetime.now())
                 .field("Message", message))

        self.client.write(point)
        ''' 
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
        '''

    def is_running_in_docker(self):
        return os.path.exists('/.dockerenv')

    def Query_Services_URL(self, measurement:str, type:str):
        start = "1970-01-01T00:00:00Z"
        stop = "2261-05-29T00:00:00Z"
        now = datetime.datetime.now(datetime.timezone.utc)
        stop = (now + datetime.timedelta(minutes=1)).isoformat()
        start = (now - datetime.timedelta(minutes=1)).isoformat()
        '''
        query_api = client.query_api()

       

        query_text = f'from(bucket:"{bucket}")\
        |> range(start: {start}, stop: {stop})\
        |> filter(fn:(r) => r._measurement == "{measurement}")\
        |> filter(fn:(r) => r.Type == "{type}")'
        '''

        sql_query=f'SELECT * FROM "{measurement}" WHERE "Type" = \'{type}\' AND time >= \'{start}\' AND time <= \'{stop}\''
        retry=10
        i=0
        while i<retry:
            try:
                table = self.client.query(query=sql_query, language="sql",mode='pandas')
                if not table.empty:
                    break
                print(f"waiting for pop ... retry{i}")
            except Exception as e:
                print(f"Query failed: {e}")
            sleep(3)
            i+=1
        if i==retry:
            logger.error(f"Stack failed... retry limit reached.")
            exit(1)

        if table.empty:
            logger.warn(f"no service {type} found.")
            exit(1)

        #tables = query_api.query(sql_query)
        table = table.drop(columns=['time', 'hits', 'misses', 'load'])

        return table.drop_duplicates()


