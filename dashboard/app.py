import argparse
import json
import os
from datetime import timedelta, datetime, timezone
import time

import pandas as pd
import requests
from flask import Flask, jsonify, render_template, request, abort, Response
from influxdb_client_3 import InfluxDBClient3, Point
from requests.exceptions import RequestException
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.DEBUG
)

# Load configuration
'''
try:
    with open('config.json') as config_file:
        config = json.load(config_file)
except FileNotFoundError:
    print("Error: config.json not found.")
    exit(1)
'''
# Initialize Flask app
app = Flask(__name__)
influx_client=None
def init_influx(influx_path):
    global influx_client
    if os.environ.get("${INFLUXDB_TOKEN}"):
        print("Environment variable INFLUXDB_TOKEN is set.")
        pass
    with open('./admin_token.json') as f:
        d = json.load(f)
        print("setting INFLUXDB_TOKEN ->", d['token'])
        os.environ["INFLUXDB_TOKEN"] = d['token']
    # Initialize InfluxDB client
    try:
        influx_client = InfluxDBClient3(
            host=influx_path,
            token=os.environ["INFLUXDB_TOKEN"],
            database="CDN"
        )
    except Exception as e:
        print(f"Error connecting to InfluxDB: {e}")
        # We don't exit, but the /api/services endpoint will fail

def connect_influx(Influx_db_url: str,db: str = "CDN")-> bool:
    # token="apiv3_bUkzmjxXF6zW4E6J-3syy9nxP3td39mZP99j9Aja_fDCI47bpEB_uIaI-OS0G8Xwygq2t0zpkhcFLCS3fcNPpg"
    # client = InfluxDBClient(url=Influx_db_url, token=token )
    if os.environ.get("${INFLUXDB_TOKEN}"):
        print("Environment variable INFLUXDB_TOKEN is set.")
        pass
    with open('./admin_token.json') as f:
        d = json.load(f)
        print("setting INFLUXDB_TOKEN ->", d['token'])
        os.environ["INFLUXDB_TOKEN"] = d['token']
    # Initialize InfluxDB client
    influx_client = InfluxDBClient3(host=Influx_db_url, token=os.environ.get("INFLUXDB_TOKEN"), database=db)
    for trial in range(5):
        print(f"Influx Connection Trial {trial + 1}")
        try:
            if influx_client.get_server_version():
                # self.client.__del__()
                return influx_client
        except Exception as e:
            print(f"InfluxDB connection failed: {e}")
            print(f"InfluxDB connection retry in 3 seconds")
            time.sleep(3)

    exit(1)
# === Frontend Route ===

@app.route('/')
def index():
    """Serves the main HTML dashboard page."""
    return render_template('index.html')


# === API Routes ===

@app.route('/api/services')
def get_services():
    """API endpoint to get the list of services from InfluxDB."""
    try:
        global influx_client

        now = datetime.now(timezone.utc)
        stop = (now + timedelta(minutes=3)).isoformat()
        start = (now - timedelta(minutes=3)).isoformat()
        query = f'SELECT * FROM "Active_Service" WHERE time >= \'{start}\' AND time <= \'{stop}\''
        logger.info(f"Query: {query}")

        reader = influx_client.query(query=query, language='sql')
        services_df = reader.to_pandas()

        if services_df is None or services_df.empty:
            return jsonify([])

        services_df = services_df.sort_values(['Host', 'time'])
        last_rows = services_df.groupby('Host', as_index=False).last()

        # Ensure time is readable (optional, but nice)
        if 'time' in last_rows.columns:
            last_rows['time'] = last_rows['time'].astype(str)

        # IMPORTANT: Pandas will emit NaN as null in JSON
        json_body = last_rows.to_json(orient='records', date_format='iso')

        return Response(json_body, mimetype='application/json')

    except Exception as e:
        logger.exception("Error querying InfluxDB")
        return jsonify({"error": str(e)}), 500
# ... existing code ...

@app.route('/api/set_status')
def set_service_status():
    """
    API endpoint to proxy status change requests to the microservices.
    This avoids CORS issues in the browser.
    """
    host = request.args.get('host')  # e.g., "service-a:8000"
    status = request.args.get('status')  # e.g., "1" or "0"

    if not host or status not in ('0', '1'):
        return jsonify({"error": "Invalid 'host' or 'status' parameter"}), 400

    try:
        # Assumes the 'Host' attribute is like 'service-name:port'
        # and the endpoint is at '/set_status'
        service_url = f"http://{host}/set_status"
        params = {"status": status}

        # Send the request to the microservice
        # This request happens from server-to-server inside the Docker network
        response = requests.get(service_url, params=params, timeout=5)
        response.raise_for_status()  # Raise an error for 4xx/5xx responses

        return jsonify({
            "success": True,
            "target": service_url,
            "status_sent": status
        })

    except RequestException as e:
        print(f"Error contacting service {host}: {e}")
        return jsonify({"error": f"Failed to contact {host}: {str(e)}"}), 502


# === Run the App ===

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="A simple example script.")
    # Add arguments
    parser.add_argument("--influx_path", type=str, help="Address of influx server",default="127.0.0.1:8181")
    args = parser.parse_args()
    refresh_freq=args.influx_path
    influx_client=connect_influx(args.influx_path,"CDN")
    # '0.0.0.0' makes it accessible within the Docker network
    app.run(host='0.0.0.0', port=8888,debug=True)
