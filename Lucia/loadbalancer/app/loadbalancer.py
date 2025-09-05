import asyncio
from fastapi import FastAPI, APIRouter, Request
from fastapi.responses import RedirectResponse
from typing import List
import time
import httpx
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

class LoadBalancer:
    def __init__(self, app):
        """doc
        
        """
        self.__rerouter : APIRouter = APIRouter()       
        self.__configure_rerouter()
        self.__app = app
        self.__app.get("/")(self.read_root)
        self.__app.include_router(self.__rerouter)
        self.__deliverers : List[str] = []
        self.__next_deliverer = -1
        self.client = httpx.AsyncClient(limits=httpx.Limits(max_connections=11000, max_keepalive_connections=1000))

        
    def __configure_rerouter(self):
        self.__rerouter.add_api_route("/forward/{content_id}", self.forward, methods=["GET"])
        self.__rerouter.add_api_route("/get_health", self.get_deliverer_health, methods=["GET"] )
        self.__rerouter.add_api_route("/register_deliverer/{deliverer_name}", self.register_deliverer, methods=["GET"] )
     
    def __get_next_deliverer(self):
        self.__next_deliverer = self.__next_deliverer+1 if self.__next_deliverer+1 < len(self.__deliverers) else 0
        return self.__next_deliverer

    def get_app(self):
        return self.__app
    
    def read_root(self):
        return {"message": "Hello from Loadbalancer!"}
    
    
    async def register_deliverer(self, deliverer_name : str):
        self.__deliverers.append(deliverer_name)
        return {"response": "ok"}
        
    
    async def get_deliverer_health(self):
        url = f"http://{self.__deliverers[0]}:8000/health"
        res = await self.client.get(url)
        
        return {"response": res.json()}

    async def forward(self, content_id: str):
        start = time.monotonic()
        #url = f"http://{self.__deliverers[self.__get_next_deliverer()]}:8000/content/{content_id}"
        url = f"http://deliverer:8000/content/{content_id}"
        try:
            res = await self.client.get(url)
            duration = time.monotonic() - start
            print(f"Time duration: {duration} for content {content_id}")
            return res.json()
        except Exception as e:
            print(f"Error - {e}, exception occured during deliverer call")
            return {"error": "Error"}
        

load_balancer = LoadBalancer(app)
app = load_balancer.get_app()
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app)