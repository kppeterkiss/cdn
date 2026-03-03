# CDN DT

This project, **CDN_DT**, is a Digital Twin (DT) platform designed to simulate and analyze Content Delivery Networks (CDN). It leverages real-world data distributions to model traffic, cache performance, and network resilience, providing a visual and data-driven environment for optimizing content delivery strategies.

The following is a comprehensive README for the project.

***

## Table of Contents

- [CDN_DT: Content Delivery Network Digital Twin](#cdn_dt-content-delivery-network-digital-twin)
- [🚀 Overview](#-overview)
  - [Key Features](#key-features)
- [🛠 Tech Stack](#-tech-stack)
- [📂 Project Structure](#-project-structure)
- [🏃 Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Running the Simulation Locally](#running-the-simulation-locally)
  - [Accessing the Dashboard](#accessing-the-dashboard)
- [📊 Simulation Logic](#-simulation-logic)
  - [Metrics Collected](#metrics-collected)
- [🎓 Contributors](#-contributors)
- [Implementation](#implementation)
  - [Stack:](#stack)
  - [Simulation:](#simulation)
  - [Deployment Options](#deployment-options)
    - [Docker Compose](#docker-compose)
    - [Docker Swarm](#docker-swarm)
      - [build service images and push to dockerhub](#build-service-images-and-push-to-dockerhub)
      - [create configs for grafana](#create-configs-for-grafana)
      - [start](#start)
      - [remove](#remove)
  - [Statistics and visualisation:](#statistics-and-visualisation)
  - [Creating service stack architecture:](#creating-service-stack-architecture)
  - [Parameterizing `cdn_cache.cache_server` instances](#parameterizing-cdn_cachecache_server-instances)
    - [CLI flags you can use](#cli-flags-you-can-use)
    - [The key behavioral split: **origin vs non-origin**](#the-key-behavioral-split-origin-vs-non-origin)
    - [Practical Compose examples (patterns)](#practical-compose-examples-patterns)
  - [Parameterizing `simulation.simulation` (based on `simulation.py` CLI arguments)](#parameterizing-simulationsimulation-based-on-simulationpy-cli-arguments)
    - [CLI flags you can use](#cli-flags-you-can-use-1)
    - [What you typically parametrize in Compose](#what-you-typically-parametrize-in-compose)
    - [Notes that help avoid “why didn’t it do what I expected?” moments](#notes-that-help-avoid-why-didnt-it-do-what-i-expected-moments)

## CDN_DT: Content Delivery Network Digital Twin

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

### Running the Simulation Locally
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



## 🎓 Contributors
**ELTE - DT - CDN Team**
*Part of the Digital Twin Research initiative.*

# Implementation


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
        
## Deployment Options

    
### Docker Compose
(on server) tunneling out port 3000 for Grafana:
- ``` ssh -L 3000:127.0.0.1:3000 <user>@<ip>```
- ```git clone https://github.com/ELTE-DSED/CDN_DT.git``` or ```git pull``` to update 
- check branch: ```git branch```, if not on ```feature/demo```, switch:```git switch feature/demo```
- **single compose**: ```docker compose up``` (starts database, grafana an runs the simulation)


- **monitor + simulation**:
  - another ssh ```ssh <user>@<ip>```
  - run the simulation: ```docker compose  up```
  - stop the simulation ```docker compose  down```



### Docker Swarm
#### build service images and push to dockerhub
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

#### create configs for grafana


```bash
    docker config create dashboard_json ./grafana/dashboards/json/graph-and-load.json   
    docker config create dashboards_yaml ./grafana/dashboards/dashboards.yaml
    docker config create influx_yaml ./grafana/datasources/influxdb.yaml
```

Question: ahould we create secret separately?

#### start

- ```docker swarm init```
- ```docker stack deploy -c swarm/docker-compose.yml sim_stack```

#### remove
- ```docker stack rm sim_stack```

![Explorer connection](./docs/iflux-explorer-docker.png "Explorer connection")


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

## Creating service stack architecture:

- we can use whatever layer structure we want, defining the name of the service type, and the name of service type we want to use as upstream.
- for example:
  - ```load_balancer``` - name: load balancer, upstream: deliverer
  - ```deliverer``` - name: delivererm, upstream: acquirer
  - ```acquirer``` - name: acquirer, upstream:fetcher
  - ```fetcher``` - name: fetcher, upstream: origin
  - ```origin``` - name: origin, upstream: -

- We might create multiple service stacks, defining a ```pop_id```, using this our new service will search for unstreams from the stack with the same ```pop_id```.
- in ```./setups``` forlder there are predefined configs (```docker-compose.yml```)s for single and double pop setups, with 2 services  per layer per pop.

## Parameterizing `cdn_cache.cache_server` instances

Each cache-server container is started like:

```yaml
command: ["python", "-m", "cdn_cache.cache_server", "<flags...>"]
```


The flags configure **(a)** what kind of service the container represents (origin/fetcher/…), **(b)** how it finds and routes to its upstreams, and **(c)** performance/capacity + caching behavior.

### CLI flags you can use

| Flag | Type | Default | What it controls | When it matters most |
|---|---:|---:|---|
| `--influx_path` | `str` | `127.0.0.1:8181` | Where the service reports/queries runtime state & metrics (InfluxDB endpoint URL). | Always (stack wiring). In Compose you typically pass `http://influxdb3-core:8181`. |
| `--service_type` | `str` | `"origin"` | What this instance *is* (e.g., `origin`, `fetcher`, `acquirer`, `deliverer`, `load_balancer`). | Always; also affects whether it behaves as an origin vs non-origin. |
| `--port` | `str` | `"5000"` | The port the service binds to inside the container. | If multiple services share a network namespace/host ports, or you publish ports. (In your stack you mostly don’t publish these, so it’s mainly internal.) |
| `--cache_type` | `str` | `None` | Cache eviction policy selector. If set to `"LRU"` it uses LRU; otherwise it falls back to LFU-style behavior. | For *non-origin* caches (fetcher/acquirer/deliverer). |
| `--cache_size` | `int` | `1000` | Cache capacity in “chunks” (comment suggests ~2MB per chunk). | Same as above; impacts hit ratio and memory behavior. |
| `--upstream_service_type` | `str` | `None` | What type of services this instance forwards misses/requests to upstream. | Required for non-origin services (fetcher→origin, acquirer→fetcher, deliverer→acquirer, etc.). |
| `--upstream_routing` | `str` | `"closest"` | How to choose among multiple upstream instances (`"closest"` vs `"hashing"`). | When there are multiple upstream replicas and routing matters. |
| `--pop_id` | `str` | `"1"` | Logical PoP identifier the service belongs to. | Multi-PoP simulations and dashboards/queries. |
| `--location` | `str` | `None` | Location string (example format: `"(12.0,1.0)"`). Used to place the node for “closest” routing / topology. | Especially for `origin` (and generally anything using “closest”). |
| `--time_resolution` | `float` | `10.0` | Refresh/aggregation window for network refresh + aggregated statistics. | Affects how often connections/stats are updated (and how capacities are interpreted). |
| `--service_capacity` | `float` | `1000.0` | How many requests can be served per `time_resolution`. | Used for load metrics / throttling visualization. |
| `--down_stream_bandwidth` | `float` | `1000.0` | Channel capacity (requests per `time_resolution`) for downstream edges in the graph. | Impacts “edge load” metrics/visualization. |

### The key behavioral split: **origin vs non-origin**

- If `--service_type origin`:
  - It behaves like the content source.
  - `--location` is meaningful to place it on the “map”.
  - Upstream-related flags (`--upstream_service_type`, `--upstream_routing`) are typically irrelevant.

- If `--service_type` is anything else (fetcher/acquirer/deliverer/load_balancer):
  - It is treated as “non-origin” and will **route upstream on misses**.
  - You should set:
    - `--upstream_service_type <type>`
    - optionally `--upstream_routing closest|hashing`
  - Cache behavior (`--cache_type`, `--cache_size`) becomes important.

### Practical Compose examples (patterns)

**Origin node (no upstream):**
```yaml
command:
  ["python","-m","cdn_cache.cache_server",
   "--influx_path","http://influxdb3-core:8181",
   "--service_type","origin",
   "--location","(-50,-50)"]
```


**Fetcher nodes (cache + upstream to origin):**
```yaml
command:
  ["python","-m","cdn_cache.cache_server",
   "--influx_path","http://influxdb3-core:8181",
   "--service_type","fetcher",
   "--upstream_service_type","origin",
   "--cache_type","LRU",
   "--cache_size","2000",
   "--upstream_routing","closest",
   "--pop_id","1",
   "--service_capacity","1500",
   "--down_stream_bandwidth","1500"]
```


**Deliverers behind multiple upstreams (hashing fan-out):**
```yaml
command:
  ["python","-m","cdn_cache.cache_server",
   "--influx_path","http://influxdb3-core:8181",
   "--service_type","deliverer",
   "--upstream_service_type","acquirer",
   "--upstream_routing","hashing"]
```


---

## Parameterizing `simulation.simulation` (based on `simulation.py` CLI arguments)

The simulation container is started like:

```yaml
command: ["python","-m","simulation.simulation","<flags...>"]
```


These flags control the **time window**, **speed**, and **dataset/load profile** of the generated requests.

### CLI flags you can use

| Flag | Type | Default | What it controls |
|---|---:|---:|---|
| `--influx_path` | `str` | `127.0.0.1:8181` | Influx endpoint the simulation uses for health checks + reporting graph/connection metrics. In Compose: `http://influxdb3-core:8181`. |
| `--simulation_start_time` | `str` | `2024-05-15_18:20:00` | Simulation start timestamp. Expected format: `YYYY-MM-DD_HH:MM:SS`. |
| `--simulation_lenght` | `str` | `60` | Length of the simulation window in seconds (note it’s a string argument, but interpreted as an integer). |
| `--real_time` | `int` | `1` | `1` = replay roughly in real time (paced), `0` = run as fast as possible. |
| `--max_sessions` | `int` | `-1` | Maximum sessions cap (`-1` means “no limit”). *(Whether it is actively enforced depends on the current implementation path.)* |
| `--load` | `str` | `"normal"` | Chooses the workload profile. `"peak"` switches to the peak dataset and also adjusts start time to a peak-hour baseline; `"normal"` uses the normal dataset behavior. |

### What you typically parametrize in Compose

**Normal load, 3 minutes, paced (real-time):**
```yaml
command:
  ["python","-m","simulation.simulation",
   "--influx_path","http://influxdb3-core:8181",
   "--simulation_start_time","2024-05-15_18:20:00",
   "--simulation_lenght","180",
   "--real_time","1",
   "--load","normal"]
```


**Peak load, 10 minutes, fast replay:**
```yaml
command:
  ["python","-m","simulation.simulation",
   "--influx_path","http://influxdb3-core:8181",
   "--simulation_lenght","600",
   "--real_time","0",
   "--load","peak"]
```


### Notes that help avoid “why didn’t it do what I expected?” moments

- **Time format is strict**: use `2024-05-15_18:20:00` (underscore between date and time).
- `--simulation_lenght` is seconds.
- `--real_time=1` will pace the run; `0` will blast requests quickly (useful for quick tests, less realistic for “live” dashboard feel).
- `--load=peak` changes behavior beyond just “more traffic” (it switches the input dataset and can override the start time baseline used for peak).

---

If you tell me which services you intend to replicate (e.g., multiple PoPs, multiple deliverers per PoP), I can propose a clean parameter scheme (naming + `pop_id` + `location` grid + routing choice) that scales without turning your Compose file into a novel.