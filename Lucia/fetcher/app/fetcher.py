from fastapi import FastAPI
import httpx
import time
from prometheus_fastapi_instrumentator import Instrumentator


app = FastAPI()
client = httpx.AsyncClient(limits=httpx.Limits(max_connections=1000, max_keepalive_connections=1000))
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app) 

@app.get("/health")
def health_endpoint():
    return {"message": "Hello from Fetcher!"}

@app.get("/fetch/{content_id}")
async def content_endpoint(content_id: str):
    start = time.monotonic()
    duration = 0
    try:
        url = f"http://origin:8000/file/{content_id}.json"
        res = await client.get(url)
        duration = time.monotonic() - start
        print(f"Time duration: {duration} for content {content_id}")
        return res.json()
    except httpx.ConnectTimeout:
        duration = time.monotonic() - start
        print(f"Error: Connection timed out with {duration} for content {content_id}")
        return {"error": "ConnectTimeout"}
    
