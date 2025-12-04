# CDN_DT
ELTE - DT - CDN - Digital Twin Repository

git test

## data simulation 
- generated based on real data
- how watches what for how long?

How do we monitor **user patters**?
- customer ip address is known
    
- **client side logging**:
    yubora streaming player connected to cdn - agent consumes the event what appears in the player= what happened on the client side
- **server side logging - user profiles**:

  - how do we combine that data? ip address - gdp->pivate data

  - hashing is not enough:  *hashcat* cracks sha hashed values

  - session id - for each session identifier

  - ip address might be used for enrichement then they have to throw away

## Costs of CDN
2 main factor of expenses:
- cpu for serving proportional to requests served
- memory - proportional to chached content

![content distribution](docs/cdn_data_assignment.png)


## Optimization targets 
- maximize Cache Hit Ratio - UX
- regarding cpu time-can be approximated by served requests, potentially serve bytes
- and some cost for memory
### Caching 
- **content eviction only**, for each requests that cannot be served locally, content is downloaded

- long tail exponentially decaying function describes the popularity of contents

- each levels of the service stack serves larger number of requests 

- cpu for serving more content in first layer less it needs to be served from second layer - so in 2nd less CPU


![multi tartget opt](docs/cdn_multiopt.png "multi tartget opt")




## Communication
### Networking

- what kind of throughput traffic needed 


- parallel ```delievrers``` the same content


- **consistent hashing** for the second layer (```deliverer```->```aquirer```), route from first layer to 


- **Network distance** and **load balancing** to find deliverer


telegram measurements regarding the 

### Data delivery
- ux- cdn for tv service not standard c-cdn
- video file over http?
- why? not designed for that, not optimal:
  - no network protocols firewalls etc needed - it always work



### compression 
  - full frame - then only the difference are encoded - for example - soccer 50 frame per socket - but green most of the time encoder guys

  - dependent frames

  - it makes sense to refresh the full frame time to time it get lost often


  -http: we download stuff
packaging after encoding
combine those frames into mp4 file


- we have to wait untile encoding done

**Channel restrictions: Adative Bitrate (ABR)**

![Adaptive bitrate](docs/cdn_abr.png "multi tartget opt")
- available bandwidht of customer might change
if drops for short time it can be briged: 3 frames are downloaded in advance

- $1.7 MB$ 1 fragment more or less

- encoded the same time for smaller and smaller resolution- smaller fragments-if bandwidth is down
  - $7 mbs$
  - $5 mbs$ 
  - $3 mbs$
  - $1 mbs$
  store all of them inn exchange

- in logs can be seen if they change the resolution



### latency
 - why is it important? -live stream $10s$ behind $1.92s$ fragment lentght

  - 8 second latency

 - if time to serve is higher or close to $1.92s$ that is problematic

### logging

logs are too big - need to work with them on ES servers


 

# v1


## Stack:
simulation->loadbalancer->deliverer->acquirerer->fetcher->origin

![Simulation v1](./docs/cdn_v1.png "v1 architecture")

## Simulation:
Generated requests based on real data distribution:

    1. read request:
        - structure of data: <stream id> <play time in sec> <start datetime> 
                            - ['3';'685';'2024-05-15 18:20:04.12']
                            - ['8';'2061';'2024-05-15 18:20:03.00']
        - volume of data: 10000 lines
        
    2. chunk requests:
        - req_0 {'stream_id':3, 'chunk_id':0, 'st':'2024-05-15 18:20:04', 'dur':2}
        - req_1 {'stream_id':3, 'chunk_id':1, 'st':'2024-05-15 18:20:06', 'dur':2}
        - req_2 {'stream_id':8, 'chunk_id':0, 'st':'2024-05-15 18:20:03', 'dur':2}
        - req_3 {'stream_id':8, 'chunk_id':1, 'st':'2024-05-15 18:20:05', 'dur':2}
        - ...

    3. execute simulation:
        - set actual time = simulation start
        - set end time = simulation start + simulation duration
 
            - loop
                - send all requests asynchronously where 'st' = actual time to Load Balancer
                - actual time = actual time + 1 s
                - loop while actual time < end time
        

    
## Run simulation
(on server) tunneling out port 3000 for Grafana:
- ``` ssh -L 3000:127.0.0.1:3000 ubuntu@192.168.176.65```
- ```git clone https://github.com/ELTE-DSED/CDN_DT.git``` or ```git pull``` to update 
- check branch: ```git branch```, if not on ```feature/demo```, switch:```git switch feature/demo```
- **single compose**: ```docker compose up``` (starts database, grafana an runs the simulation)


- **monitor + simulation**:
  - another ssh ```ssh ubuntu@192.168.176.65```
  - start database and grafana: ```docker compose -f monitor-compose.yml up```
  - run the simulation: ```docker compose -f simulation-compose.yml up```
  - stop the simulation ```docker compose -f simulation-compose.yml down```
  - stop database and grafana: ```docker compose -f monitor-compose.yml down```

- **development**
  - if ms implementations changed - single compose mode builds new containers (first delete old images),
  - push new images to *docker hub*
  - potentially change url of images in ```simulation-compose.yml```


![Explorer connection](./docs/iflux-explorer-docker.png "Explorer connection")

Technical details:
- async call for each requests from ```user``` to ```load_balancer```
- $0$ cache size for each services apart from ```acquierer```.

# Energy (linear) modell:
- Only HD content (7mbps) consuming is simulated!
- idle comsumption 400 W --> load 0%
- actual consumption = idle consumption + load dependent cinsumption (max 250 W)
- Max throughput 16250 MB/s
- HD film 7 mbps --> 1,92 sec chunk = 1,68Mb
- Max simultan request handling: 16250 / 1,68 = 9672 pcs.
- Current load MB = Number of Actually handled requests * 1,68
- load_% = Current load MB/100.

# v2

Generalization:
 - integrate prediction engine
   - *status: TBD*
 - abstraction of node:
   - general task - something like producer, consumer,transmitter/processor
   - dependency graphs - depends on what service
   - abstraction for request processes
   - *status: more or less ok, but other use cases are needed*

Planned development - status:
- consistent hashing (caching?)
  - *status: done*

- Change simulation
    - change request sending
        - from serial asynchronous
        - to paralell asynchronous
    - *status: - the requests can be ordered, does it make sense?*

- Load Balancing
    - introduce distance matrix, for handling multiple units / Pops
    - *status: Euclidean distance done*
- Sim. Of Time passage
    - base version introduced
    - need more complex solution?
    - *status: TBD do we really need it?*

- Visualization of sim.
    - base version introduced
    - intr. of handling multiple pops.
    - introduce simulated time if possible (?)

- CDN DT Documentation
    - Developers documentation
    - system design

- Content profiling – if needed
    - separate live stream, and VOD
    - categorize VOD according to popularity


## Statistics and visualisation:

colleted statistics:
all quantities are counted for the predefined time window.(10s by default) 
- nodes:
    - **cache hit ratio** - hits and misses
    - **load** - all requests(=hits + misses) / service capacity
    - **color** =load
- edges
    - **color**=**channel load** - all requests / capacity of the channel
    - **request_no** number of all requests

- ```time_resolution```: setup refresh rate for each service
- based on ```time_resolution``` - ```service_capacity``` and ```down_stream_bandwidth``` how many request a service can serve and how many requests can be served on the downstream channels.
  - **nodes= cache servers**
    - now these are numbers, that is, the actual workload/communication load **can exceed these limits**.
    - on the grafana visualisation: - absolut workload is displayed as ```mainstat```, averaged over the time window (that is, if Grafana's window is 30 seconds and ```time_resolution``` is 10 seconds, the workload displayed is expected to be the average of 3 period) 
    - as ```secondarystat``` the cache hit ratio is displayed.
      - **relative load** is displayed as  the proportion of arcs around the graph nodes, green is free capacity, while  red means used capacity.
    - ```highlighted``` (that is drawn by red color) we show whether the node is operational or in standby mode
  - **edges=communication channels**
    - on the edges of the graph, the number of requests that were served is displayed as ```mainstat```, while as ```secondarystat``` again the percentage of the workload limit is displayed.

Techical:

- 
- adding **memory capacity** to the services
- ```cdn_cache``` package for refactored implementation
  - single container/code for all the cdn servers
  - logic decoupled from Flask app to run simulations (without actual http communication, microservices, docker etc) 

TODOs: 
- **docker swarm/kubernetes** - multiple instances of the same services (left for TODOs)
  - For easier system modelling we could multiply the entire stack—services are defined in docker-compose.yml

- dashboard might be more adapted to the problem. For example, the critical node cuts the line of services
- incorporating control logic—automatism for turning nodes on/off
- 

Elements of resilience:
- if a request fails attempt to redirect - refreshing connections - if no connections are available -mark node as inactive
  - soft shot down - then active is 0 but there are still upstreams then return requests
        - thus we redirect after next update round 
        - in simulation - how do we learn iif something is down? 
                - usual update of load balancer services
                - when this happens each lb should be asked about active sessions: a fast way for that? 
                - dict of active sessions when start we register session and deliverer
                - if  rewrite the values
- alternatives? handling of failed requests ?
  - 1 - retry - 3 times
  - 2 - mark as failed and redirect to another node 
  - should be handled by request router at the nodes


# NOTES - Local development
## prerequiste:

- [Docker desktop](https://docs.docker.com/desktop/)
- [enable Kubernetes](https://docs.docker.com/desktop/features/kubernetes/)


Validate:
- ```docker --version```
- ```kubectl version```        

## Lucia
```cd Lucia```  

### Docker compose


run simulation: ```docker compose up```

run simulation in detached mode: ```docker compose up -d```

stop simufetlation: ```ctrl+c``` (if not in background)

stop simulation(detached) + clean up:```docker compose down```  

### Kubernetes

```kubectl apply -f k3s_deploy.yaml```

check if deployment created:
```kubectl get deployments```



## influx:



dockerizing :
- admin token generation: https://github.com/influxdata/influxdb/issues/26593
- TIG stack project for reference: https://github.com/InfluxCommunity/TIG-Stack-using-InfluxDB-3

## Docker command to start influxdb only(for service development):

run from root folder:

```
docker run --rm -p 8181:8181 \
  -v $PWD/influx/data:/var/lib/influxdb3/data \
  -v $PWD/influx/plugins:/var/lib/influxdb3/plugins \
  -v $PWD/admin_token.json:/var/lib/influxdb3/admin_token.json \
  influxdb:3-core influxdb3 serve \
    --node-id=node0 \
    --object-store=file \
    --data-dir=/var/lib/influxdb3/data \
    --plugin-dir=/var/lib/influxdb3/plugins \
    --admin-token-file=/var/lib/influxdb3/admin_token.json

```

for mingw based bash: insert before the command: ```MSYS_NO_PATHCONV=1```

## Grafana 

https://docs.influxdata.com/influxdb3/core/visualize-data/grafana/

# start grafana
docker run -d -p 3000:3000 --name=grafana \
  --volume grafana-storage:/var/lib/grafana \
  grafana/grafana-enterprise



## Influxdb 3 explorer

 https://docs.influxdata.com/influxdb3/explorer/



```docker run -d -p 3000:3000 --name=grafana grafana/grafana-oss
```


## building individual container from root dir
build  from dockerfile in folder, and copy from root with giving context```docker build -t my_image -f origin/Dockerfile ./```
```docker run my_image```


## clean up/reset
rm -r 

## ?
Last Value Cache: Using the Last Value Cache to return the most recent values?


# connect to influx that runs in compose:

http://127.0.0.1:8181 -ok
http://localhost:8181 -ok  
http://0.0.0.0:8181 - fail

#connect to influx that runs in container:

todo


# to kubernetes:
https://kompose.io/installation/

https://kubernetes.io/docs/tasks/configure-pod-container/translate-compose-kubernetes/

```kompose convert```

# separated yml-s

```docker compose -f monitor-compose.yml up```
```docker compose -f simulation-compose.yml up```

#server:

```UID=$(id -u) GID=$(id -g) docker-compose up```
```UID=$(id -u) GID=$(id -g) docker compose -f monitor-compose.yml up```
# port forwarding
```ssh -R 8080:localhost:80 public.example.com```
ssh -R 8888:localhost:8888 ubuntu@192.168.176.65


temporary name rsolution failure:


get the dns server on ubuntu:
``` cat /etc/resolv.conf```
(https://stackoverflow.com/questions/24151129/network-calls-fail-during-image-build-on-corporate-network)
```sudo nano /etc/default/docker```
```sudo service docker restart```
 127.0.0.53

check ports on win: netstat -a | findstr :[port_no





update the project:


