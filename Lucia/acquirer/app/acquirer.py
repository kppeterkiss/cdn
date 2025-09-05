from fastapi import FastAPI
import httpx
import time
import os
from app.lfu_cache import lfu_cache
from app.lfu_cache_disk import lfu_cache_disk
from prometheus_fastapi_instrumentator import Instrumentator

CACHE_CAPACITY = int(os.environ.get("CACHE_CAPACITY", 10))
CACHE_DISK_CAPACITY = int(os.environ.get("CACHE_DISK_CAPACITY", 50))

class Acquirer:
    def __init__(self):
        self.app = FastAPI()
        self._configure_routes()
        self.cache = lfu_cache(CACHE_CAPACITY)
        self.cache_disk = lfu_cache_disk(CACHE_DISK_CAPACITY)
        self.client = httpx.AsyncClient(limits=httpx.Limits(max_connections=1000, max_keepalive_connections=1000))


    def _configure_routes(self):
        @self.app.get("/health")
        def health_endpoint():
            return {"message": "Hello from Acquirer!"}

        @self.app.get("/acquire/{content_id}")
        async def content_endpoint(content_id: str):
            start = time.monotonic()
            res = self.cache.get_content(content_id)
            if(res == None):
                res = self.cache_disk.get_content(content_id)
            
            if(res == None):
                url = f"http://fetcher:8000/fetch/{content_id}"
                try:
                    res = await self.client.get(url)
                    res = str(res.json())
                except httpx.ReadError as e:
                    print(f"Error - Read error {e}, server did not respond in time")
                    return {"error": "ReadError"}
                
                removed_content = self.cache.put_content(content_id, res)
                if(removed_content != None):
                    self.cache_disk.put_content(removed_content[0], removed_content[1])

            duration = time.monotonic() - start
            print(f"Time duration: {duration} for content {content_id}")
            return res

acquirer = Acquirer()
app = acquirer.app 
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app)     