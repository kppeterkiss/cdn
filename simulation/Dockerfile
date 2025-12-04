# Use an official Python runtime as a parent image
FROM python:3.13-slim

#COPY ./resources /resources

# Set the working directory
WORKDIR /app

# Copy the current directory contents into the container
COPY ./simulation /app/simulation/
COPY ./microservice /app/microservice/
COPY ./cdn_cache /app/cdn_cache/
COPY ./admin_token.json /app/admin_token.json
COPY ./tv_viewing_data.csv /app/tv_viewing_data.csv
COPY ./peak_time_data.csv /app/peak_time_data.csv

# Install dependencies
RUN pip install --no-cache-dir -r simulation/requirements.txt

# Expose the port FastAPI runs on
#EXPOSE 8000

#in order to keep awake
#ENTRYPOINT ["tail", "-f", "/dev/null"]

#CMD ["python","-m","simulation.simulation",  "--influx_path","http://influxdb3-core:8181","--simulation_start_time","2024-05-15_18:20:00","--simulation_lenght","180","--real_time","1"]