import requests
import json

import Micro_service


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
