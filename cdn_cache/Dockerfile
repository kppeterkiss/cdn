# Use an official Python runtime as a parent image
FROM python:3.13-slim

#COPY ./resources /resources

# Set the working directory
WORKDIR /app

# Copy the current directory contents into the container
COPY ./cdn_cache /app/cdn_cache/
COPY ./admin_token.json /app/admin_token.json

# Install dependencies
RUN pip install --no-cache-dir -r cdn_cache/requirements.txt

# Expose the port FastAPI runs on
#EXPOSE 8000

#in order to keep awake
#ENTRYPOINT ["tail", "-f", "/dev/null"]

#CMD ["python","-m", "load_balancer.load_balancer", "http://influxdb3-core:8181"]