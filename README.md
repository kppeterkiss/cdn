# CDN_DT
ELTE - DT - CDN - Digital Twin Repository

** data simulation** 
- 

2 main factor of expenses:
- cpu for serving proportional to requests served
- memory - proportional to chached content

![content distribution](./docs/cdn_data_assignment.png "content distribution")


## Optimization targets 
- maximize Cache Hit Ratio
- regarding cpu time-can be approximated by served requests, potentially serve bytes
- and some cost for memory
 cost for UX??? when we need to move data
multi
![multi tartget opt](./docs/cdn_multiopt.png "multi tartget opt")



## caching methods 
- content eviction?


![]

long tail exp decay function

each level  keeps larger 

cpu for serving more content in first layer less it needs to be served from second layer - so in 2nd less CPU

## Questions:
- Would per pop separate optimization different customers make sense?
- 


cost function changes over time..

what kind of throughput traffic needed 


parrallel caches/ servers are the same content


consisitent hashing for the second layer, route from first layer to 


Network distance


telegram measurements regarding the 


ux-cdn for tv service not standard c-cdn
video file over http?
why? not designed for that, not optimal:
- no setwork protocols firewalls etc needed - it always work




compressions
full frame - then only the difference are encoded


dependent frames

it makes sense to refresh the full frame time to time it get lost often


http: we download stuff
packeging after encoding
combine those frames into mp4 file


we have to wait untile encoding do


latency why oacking -live stream 10 sec behind 1.92n fragment lentght

8 second latency


logs are too big - need to wrok with them on ES servers

availbel bandwidgt of customer might change 


if drops for short time er can brige it 3 frames in advance


time to serve is higher or close to  1.92s that is problematic

ABR- adative bitrate 

![Adaptive bitrate](./docs/cdn_abr.png "multi tartget opt")


1.7 MB 1 fragment more or less

- encoded the same time for smaller and smaller resolution- smaller fragments-if bandwidth is down
  - 7 mbs
  - 5
  - 3
  store all of them inn exchange



in logs can be seemef if they change the resolution
1

profile

soccer 50 frame per socket - but green mosz of the time encoder guys


customer ip address is known 

what kind of Network issues-  wfigure out what happened 

http tcp are used

client side logging?
player knows available bw

yubora sreaming player connected to cdn - agent consumes the event what appears in the player= what happend on the client side

how do we combine that data? ip address - gdpr rpivate data

session id - fpor each session identifier

sha-  hashcat crack hashed values


user profile
ip is for enrichement then they have to throw away
user



dmc System(?) encription authentication
unicast vs multicast


 
load balancing: maintain a sliding window for served requests - gives  load


so we load all the services by type
distribute the hash function from influx - all the deliverer uses this

routing consistent hashing at 


Distribution of pops
per pop separate optimization different customers--






# v1


## Stack:
simulation->loadbalancer->delieverer->acquirerer->fetcher->origin

![Simulation v1](./docs/cdn_v1.png "v1 architecture")

## Simulation:
Generated requests based on real data distribution ([])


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




# v2
# TODO Dani: kis magyarázat
- Load Balancing


- Content profiling – if needed


- Sim. Of Time passage


- Visualization of sim.


- Replay os sim. Based on logs


- CDN DT Documentation



# Local development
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


# CDN-DT
#influx:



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

# TODO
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


