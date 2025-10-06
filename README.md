# CDN_DT
ELTE - DT - CDN - Digital Twin Repository


## Stack:
simulation->loadbalancer->delieverer->acquirerer->fetcher->origin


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

check ports on win: netstat -a | findstr :[port_no]