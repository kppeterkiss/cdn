from fastapi import FastAPI
import json
import random
import sys
import os
from prometheus_fastapi_instrumentator import Instrumentator

NUM_OF_POP_CONTENT = 120
NUM_OF_NON_POP_CONTENT = 360
NUM_OF_MIN_FILE_SIZE = int(os.environ.get("NUM_OF_MIN_FILE_SIZE", 100))   
NUM_OF_MAX_FILE_SIZE = int(os.environ.get("NUM_OF_MAX_FILE_SIZE", 1000)) 

app = FastAPI()
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app)


def generate_files(number_of_files : int, is_popular: bool, path: str):
    for n in range(0,number_of_files):
        size = random.randint(NUM_OF_MIN_FILE_SIZE, NUM_OF_MAX_FILE_SIZE)
        data = size * 'a'
        if(is_popular):
            data = { "id": f"generated_{n}_popular", "content_title": f"Very popular content {n}", "content_size_in_bytes": size, "content_data": data},
            file_name = f"generated_{n}_popular.json" 
        else:
            data = { "id": f"generated_{n}_non_popular", "content_title": f"Non popular, but worth it {n}", "content_size_in_bytes": size, "content_data": data},
            file_name = f"generated_{n}_non_popular.json" 
        with open(f"{path}/{file_name}", "w") as f:
            json.dump(data, f, indent=None)
            f.close()
    print(f"Successfully created {number_of_files} files")





@app.get("/health")
def health_endpoint():
    return {"message": "Hello from Origin!"}

@app.get("/file/{file_id}")
async def file_endpoint(file_id: str): 
    f = open(f"/resources/{file_id}", "r")
    content = f.read()
    f.close()
    return {"File id": file_id, "content" : content}

if "pytest" not in sys.modules:
    print("Starting to generate files")
    generate_files(NUM_OF_POP_CONTENT, True, "/resources")
    generate_files(NUM_OF_NON_POP_CONTENT, False, "/resources")
    print("Successfully created all files")