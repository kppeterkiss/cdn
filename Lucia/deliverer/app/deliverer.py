from fastapi import FastAPI
import httpx
import docker
import time
import sys
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()
client = httpx.AsyncClient(limits=httpx.Limits(max_connections=1000, max_keepalive_connections=1000))


def get_container_id():
    with open('/proc/self/cgroup', 'r') as f:
        for line in f:
            if 'docker' in line:
                docker_client = docker.DockerClient(base_url='unix://var/run/docker.sock')
                container = docker_client.containers.get(line.strip().split('/')[-1])
                return container.name

@app.get("/health")
def health_endpoint():
    return {"message": f"Hello from Deliverer {name}!"}

@app.get("/content/{content_id}")
async def content_endpoint(content_id: str):
    start = time.monotonic()
    url = f"http://acquirer:8000/acquire/{content_id}"
    try:
        res = await client.get(url)
        duration = time.monotonic() - start
        print(f"Time duration: {duration} for content {content_id}")
        return res.json()
    except httpx.ReadError as e:
        print(f"Error - Read error {e}, server did not respond in time")
        return {"error": "ReadError"}
    
           
if "pytest" not in sys.modules:
    instrumentator = Instrumentator()
    instrumentator.instrument(app).expose(app)        
    name = get_container_id()
    url = f"http://loadbalancer:8000/register_deliverer/{name}"
    for _ in range(10):
        try:
            with httpx.Client() as clientel:
                res = clientel.get(url)
                print("Successfully registered this deliverer to loadbalancer")
                break
        except Exception:
            time.sleep(1)
        print("Failed to register this deliverer to loadbalancer")
