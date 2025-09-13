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
    --node-id=my-node0 \
    --object-store=file \
    --data-dir=/var/lib/influxdb3/data \
    --plugin-dir=/var/lib/influxdb3/plugins \
    --admin-token-file=/var/lib/influxdb3/admin_token.json

```

for mingw based bash: insert before the command: ```MSYS_NO_PATHCONV=1```

## building individual container from root dir
build  from dockerfile in folder, and copy from root with giving context```docker build -t my_image -f origin/Dockerfile ./```
```docker run my_image```


