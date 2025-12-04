# Use an official lightweight Python image
FROM python:3.13-slim

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file and install dependencies
COPY ./dashboard /app/dashboard/
COPY ./admin_token.json /app/admin_token.json

RUN pip install --no-cache-dir -r  dashboard/requirements.txt

# Copy the rest of the application code into the container
# Expose the port the app will run on
EXPOSE 8888

# Command to run the application using Gunicorn (a production-ready server)
#CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
CMD ["python","-m", "dashboard.app", "--influx_path","http://influxdb3-core:8181"]