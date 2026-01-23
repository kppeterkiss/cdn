This project, **CDN_DT**, is a Digital Twin (DT) platform designed to simulate and analyze Content Delivery Networks (CDN). It leverages real-world data distributions to model traffic, cache performance, and network resilience, providing a visual and data-driven environment for optimizing content delivery strategies.

The following is a comprehensive README for the project.

***

# CDN_DT: Content Delivery Network Digital Twin

![Architecture](./docs/cdn_v1.png)

CDN_DT is a simulation framework and Digital Twin of a Content Delivery Network. It allows researchers and engineers to model complex CDN topologies, test load-balancing algorithms, and visualize performance metrics (like cache hit ratios and node loads) using real-world traffic patterns.

## 🚀 Overview

The system simulates the full lifecycle of a content request through a specialized stack:
**Simulation** → **Load Balancer** → **Deliverer** → **Acquirer** → **Fetcher** → **Origin**

### Key Features
*   **Data-Driven Simulation:** Generates chunk-level requests based on real viewing data (start time, play time, and content ID).
*   **Cache Modeling:** Refactored `cdn_cache` logic to simulate hits, misses, and memory capacity.
*   **Dynamic Topology:** Supports multiple Points of Presence (PoPs) with distance-matrix-based load balancing (Euclidean distance).
*   **Resilience Testing:** Features mechanisms for node failure, request redirection, and "soft shutdown" scenarios.
*   **Real-time Visualization:** Integrated Grafana dashboards showing node/edge load, cache hit ratios, and operational status.

---

## 🛠 Tech Stack

*   **Language:** Python 3.14.2
*   **Environment:** `virtualenv` / `uv`
*   **Containerization:** Docker & Docker Compose
*   **Monitoring:** Grafana & InfluxDB (via `iflux-explorer`)
*   **Architecture:** Microservices-based simulation components

---

## 📂 Project Structure

*   `/agent`: Monitoring and control agents for the nodes.
*   `/cdn_cache`: Core caching logic and state management.
*   `/dashboard`: Custom visualization components.
*   `/docs`: Architecture diagrams, goal summaries (`tk-dt-v1.pptx`), and technical notes.
*   `/load_balancer`: Consistent hashing and request routing logic.
*   `/simulation`: The engine responsible for replaying traffic from CSV datasets.
*   `*.csv`: Dataset files (viewing data, peak time workload, etc.).

---

## 🏃 Getting Started

### Prerequisites
*   Docker and Docker Compose
*   Python 3.14+ (if running components locally)

### Running the Simulation
The easiest way to start the entire environment (database, Grafana, and the simulation) is using Docker Compose:

```shell script
# Clone the repository
git clone https://github.com/ELTE-DSED/CDN_DT.git
cd CDN_DT

# Start the stack
docker compose up
```


### Accessing the Dashboard
1.  The simulation pushes metrics to a local database.
2.  Open **Grafana** (usually at `http://localhost:3000`).
3.  View the network graph to monitor:
    *   **Node Load:** Green-to-red arcs indicating capacity usage.
    *   **Cache Hit Ratio:** Displayed as secondary statistics on nodes.
    *   **Channel Load:** Traffic volume and bandwidth usage on the edges between services.

---

## 📊 Simulation Logic

The simulation processes data in three main steps:
1.  **Read Requests:** Parses CSV data (e.g., `tv_viewing_data.csv`) into structured stream requests.
2.  **Chunking:** Breaks down long-form stream requests into individual 2-second chunk requests.
3.  **Execution:** Replays requests asynchronously based on the simulated "actual time" clock.

### Metrics Collected
*   **Cache Hit Ratio:** Success rate of content retrieval from local storage.
*   **Relative Load:** Proportion of requests vs. the defined `service_capacity`.
*   **Operational Status:** Visual indicators for whether a node is active or in standby.

---

## 🗺 Roadmap

- [x] Consistent hashing for cache distribution.
- [x] Euclidean distance-based Load Balancing.
- [ ] **Prediction Engine:** Integrate ML models to forecast traffic spikes.
- [ ] **Kubernetes/Swarm Support:** Scale services across multiple containers.
- [ ] **Content Profiling:** Categorize VOD vs. Live stream behavior.

---

## 🎓 Contributors
**ELTE - DT - CDN Team**
*Part of the Digital Twin Research initiative.*

# CDN_DT
ELTE - DT - CDN - Digital Twin Repository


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
  - run the simulation: ```docker compose  up```
  - stop the simulation ```docker compose  down```



# run simulation in swarm mode:
## build service images and push to dockerhub
(from root, in case there have been changes)
```bash
docker build --no-cache -t kppeterkiss/cdn-cache -f cdn_cache/Dockerfile .
docker build --no-cache -t kppeterkiss/cdn-simulation -f simulation/Dockerfile .
docker build --no-cache -t kppeterkiss/cdn-dashboard -f dashboard/Dockerfile .
```
where kppeterkiss is my dockerhub username.

```bash
docker push kppeterkiss/cdn-cache
docker push kppeterkiss/cdn-simulation
docker push kppeterkiss/cdn-dashboard 
```

***!!! stack deploy will always use the latest version in docker hub !!!***

## create configs for grafana


```bash
    docker config create dashboard_json ./grafana/dashboards/json/graph-and-load.json   
    docker config create dashboards_yaml ./grafana/dashboards/dashboards.yaml
    docker config create influx_yaml ./grafana/datasources/influxdb.yaml
```

Question: ahould we create secret separately?

## start

- ```docker swarm init```
- ```docker stack deploy -c swarm/docker-compose.yml sim_stack```

## remove
- ```docker stack rm sim_stack```

![Explorer connection](./docs/iflux-explorer-docker.png "Explorer connection")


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
