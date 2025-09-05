import httpx
import random
import asyncio
from datetime import datetime
import time
import os


NUMBER_OF_DAYS = int(os.environ.get("NUMBER_OF_DAYS", 4))
SIM_DURATION = 24 * 60 * 60                                 # 24 hours in seconds
SIM_REALTIME = int(os.environ.get("SIMULATION_REALTIME", 120))   # real life length of simualtion in seconds
TIME_SCALE = SIM_DURATION / SIM_REALTIME
NUMBER_OF_USERS = int(os.environ.get("NUMBER_OF_USERS", 10))
NUMBER_OF_POP_CONTENT = 120
NUMBER_OF_NON_POP_CONTENT = 360


class User:
    def __init__(self, id: str, behavior: str):
        self.id = id
        self.behavior = behavior

    def get_delay_until_next_request(self, passed_secs_in_sim_time: float):
        match self.behavior:
            case "worker":
                start_time = 17 * 60 * 60
                end_time = 23 * 60 * 60 
            case "night_owl":
                start_time = 0 * 60 * 60
                end_time = 5 * 60 * 60
            case "jobless":
                start_time = 11 * 60 * 60
                end_time = 18 * 60 * 60

        if(passed_secs_in_sim_time > start_time and passed_secs_in_sim_time < end_time ):
            delay_in_sim_time_in_secs = random.uniform(30, 120 ) * 60
            return delay_in_sim_time_in_secs
        elif(passed_secs_in_sim_time > end_time):
            return None
        else:
            delay_in_sim_time_in_secs = start_time - passed_secs_in_sim_time + random.uniform(0,20)
            return delay_in_sim_time_in_secs

total_error_counter = 0
day_error_counter = 0
total_correct_counter = 0
day_correct_counter = 0
users = []

contents = [ ]
pop_contents = ["aquaman_en"]
non_pop_contents = ["batman_en"]
for i in range(NUMBER_OF_POP_CONTENT):
    pop_contents.append(f"generated_{i}_popular")

for i in range(NUMBER_OF_NON_POP_CONTENT):
    non_pop_contents.append(f"generated_{i}_non_popular")


for i in range(NUMBER_OF_USERS):
    behavior = "worker"
    if(i % 10 == 0):
        behavior = "night_owl"
    elif(i % 10 == 1):
        behavior = "jobless"
    users.append(User(f"user_{i}_{behavior}", behavior ))

async def simulate_user(user: User, client: httpx.AsyncClient):

    sim_start = datetime.now()
    i = 0
    delay_in_sim_time = 0
    global total_error_counter, total_correct_counter, day_error_counter, day_correct_counter
    
    while(delay_in_sim_time != None):

        current_real_time = datetime.now()
        passed_secs_in_sim_time = (current_real_time - sim_start).total_seconds() * TIME_SCALE
        delay_in_sim_time = user.get_delay_until_next_request(passed_secs_in_sim_time)
        
        if(delay_in_sim_time != None):
            delay_in_real_time = delay_in_sim_time / TIME_SCALE
            await asyncio.sleep(delay_in_real_time)
            try:
                if(user.behavior == "worker"):
                    content_id = random.choice(pop_contents)
                elif(user.behavior == "night_owl"):
                    content_id = random.choice(non_pop_contents)
                else:
                    content_id = random.choice(pop_contents + non_pop_contents)
                print(f"send {user.id}'s {i}. request : {content_id}.")
                start = time.monotonic()
                url = f"http://loadbalancer:8000/forward/{content_id}"
                try:
                    response = await client.get(url)
                except httpx.ReadError as e:
                    print(f"Error - Read error {e}, server did not respond in time")
                    response = None
                duration = time.monotonic() - start
                print(f"Time duration: {duration} for content {content_id} for {user.id}")
                if(response == None):
                    print(f"Error - recieved response as None\n for {user.id}'s {i}. request on {content_id}.")
                    total_error_counter += 1
                    day_error_counter += 1
                    continue
                if content_id not in response.text:
                    print(f"Error - recieved {response.text} content - content_id mismatch\n for {user.id}'s {i}. request on {content_id}.")
                    total_error_counter += 1
                    day_error_counter += 1
                    continue

                print(f"recieved correct response for {user.id}'s {i}. request on {content_id}.")
                total_correct_counter += 1
                day_correct_counter += 1
            except Exception as e:
                print(f"Error - {e} for {user.id}'s {i}. request on {content_id}.")
                total_error_counter += 1
                day_error_counter += 1
        
            i += 1

async def simulate_day():
    print("The Simulation is starting.\n")
    client = httpx.AsyncClient(limits=httpx.Limits(max_connections=1100, max_keepalive_connections=1000))
    tasks = [simulate_user(user, client) for user in users]
    await asyncio.gather(*tasks)

for day in range(NUMBER_OF_DAYS):
    print(f"Start of day {day}")
    asyncio.run(simulate_day())
    error_rate = day_error_counter / (day_error_counter + day_correct_counter)  
    print(f"Day {day} metrics: {day_error_counter} errors and {day_correct_counter} correct resonses during the run. Error rate: {error_rate} \n")
    day_error_counter = 0
    day_correct_counter = 0

error_rate = total_error_counter / (total_error_counter + total_correct_counter)  
print(f"The simulation had {total_error_counter} errors and {total_correct_counter} correct resonses during the run. Error rate: {error_rate} ")

print("The Simulation ended.\n")