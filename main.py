
"""
FlightOps - Cloud-Native Data Ingestion Service (MySQL Version)
==============================================================
Fetches real-time flight states from the adsb.lol API, correlates them
with high-altitude atmospheric weather (250hPa flight level) from Open-Meteo,
and stores the merged telemetry into a MySQL database.
"""

import os
import sys
import time
import signal
import datetime
import argparse
import requests
import mysql.connector
from mysql.connector import Error
from prometheus_client import start_http_server, Counter, Gauge, Histogram

# -------------------------------------------------------------------
# Configuration (Environment Variables for Docker/Kubernetes)
# -------------------------------------------------------------------

ADSBLOL_URL = os.getenv("ADSBLOL_API_URL", "https://api.adsb.lol/v2")
ADSB_LAT = float(os.getenv("ADSB_LAT", "30.9"))
ADSB_LON = float(os.getenv("ADSB_LON", "31.0"))
ADSB_DIST = int(os.getenv("ADSB_DIST", "250"))
WEATHER_URL = os.getenv("OPENMETEO_API_URL", "https://api.open-meteo.com/v1/forecast")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "rootpass")
DB_NAME = os.getenv("DB_NAME", "flightops")

DEFAULT_INTERVAL = int(os.getenv("FETCH_INTERVAL_SECONDS", "60"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "8000"))


# -------------------------------------------------------------------
# Prometheus Metrics & Graceful Shutdown Setup
# -------------------------------------------------------------------

FLIGHTS_FETCHED = Gauge("flightops_flights_active", "Number of flights fetched in the last cycle")
RECORDS_SAVED = Counter("flightops_records_saved_total", "Total flight-weather records saved to MySQL")
API_ERRORS = Counter("flightops_api_errors_total", "Total external API errors", ["source"])
CYCLE_DURATION = Histogram("flightops_cycle_duration_seconds", "Time spent processing a single ingestion cycle")

shutdown_requested = False

def handle_shutdown_signal(signum, frame):
    global shutdown_requested
    print(f"\n[WARN] Received termination signal ({signum}). Initiating graceful shutdown...")
    shutdown_requested = True

signal.signal(signal.SIGTERM, handle_shutdown_signal)
signal.signal(signal.SIGINT, handle_shutdown_signal)


# -------------------------------------------------------------------
# 1) OpenSky Flight Telemetry Ingestion
# -------------------------------------------------------------------

def fetch_flights(bbox=None):
    url = f"{ADSBLOL_URL}/lat/{ADSB_LAT}/lon/{ADSB_LON}/dist/{ADSB_DIST}"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        API_ERRORS.labels(source="adsb_lol").inc()
        raise e

    raw_aircraft = data.get("ac") or []
    fetched_at = int(time.time())

    flights = []
    for aircraft in raw_aircraft:
        latitude = aircraft.get("lat")
        longitude = aircraft.get("lon")

        if latitude is None or longitude is None:
            continue

        altitude = aircraft.get("alt_baro")
        if not isinstance(altitude, (int, float)):
            altitude = aircraft.get("alt_geom")

        if not isinstance(altitude, (int, float)):
            altitude = None
        else:
            altitude = altitude * 0.3048

        velocity = aircraft.get("gs")
        if isinstance(velocity, (int, float)):
            velocity = velocity * 0.514444

        flights.append({
            "icao24": aircraft.get("hex", ""),
            "callsign": (aircraft.get("flight") or "").strip(),
            "origin_country": "Unknown",
            "latitude": latitude,
            "longitude": longitude,
            "altitude": altitude,
            "velocity": velocity,
            "heading": aircraft.get("track"),
            "fetched_at": fetched_at,
        })

    return flights

# -------------------------------------------------------------------
# 2) Open-Meteo High-Altitude Weather Ingestion (250hPa Flight Level)
# -------------------------------------------------------------------

def fetch_weather(lat, lon, retries=3, backoff=1.5):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            params = {
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_250hPa,wind_speed_250hPa,wind_direction_250hPa,weather_code",
            }
            response = requests.get(WEATHER_URL, params=params, timeout=10)
            response.raise_for_status()
            current = response.json().get("current", {})

            return {
                "temperature": current.get("temperature_250hPa"),
                "windspeed": current.get("wind_speed_250hPa"),
                "winddirection": current.get("wind_direction_250hPa"),
                "weathercode": current.get("weather_code"),
            }
        except requests.RequestException as e:
            last_error = e
            API_ERRORS.labels(source="openmeteo").inc()
            if attempt < retries:
                wait = backoff ** attempt
                print(f"    [RETRY] Attempt {attempt} failed for ({lat}, {lon}). Retrying in {wait:.1f}s...")
                time.sleep(wait)
    raise last_error


def get_weather_cached(lat, lon, cache):
    key = (round(lat * 2) / 2, round(lon * 2) / 2)
    if key not in cache:
        try:
            cache[key] = fetch_weather(*key)
        except requests.RequestException as e:
            print(f"  [ERROR] Failed to fetch weather for grid {key}: {e}")
            cache[key] = {}
        time.sleep(0.3)
    return cache[key]


# -------------------------------------------------------------------
# 3) MySQL Persistence Layer (UPSERT Enabled)
# -------------------------------------------------------------------

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME};")
        cursor.close()
        conn.close()

        conn = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS flight_weather (
                id INT AUTO_INCREMENT PRIMARY KEY,
                icao24 VARCHAR(255) UNIQUE,
                callsign VARCHAR(255),
                origin_country VARCHAR(255),
                latitude FLOAT,
                longitude FLOAT,
                altitude FLOAT,
                velocity FLOAT,
                heading FLOAT,
                temperature FLOAT,
                windspeed FLOAT,
                winddirection FLOAT,
                weathercode INT,
                fetched_at BIGINT,
                inserted_at VARCHAR(255)
            )
        """)
        conn.commit()
        cursor.close()
        return conn
    except Error as e:
        print(f"[ERROR] MySQL connection error: {e}")
        raise e


def save_records(conn, records):
    cursor = conn.cursor()
    query = """
        INSERT INTO flight_weather (
            icao24, callsign, origin_country, latitude, longitude,
            altitude, velocity, heading, temperature, windspeed,
            winddirection, weathercode, fetched_at, inserted_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            callsign = VALUES(callsign),
            origin_country = VALUES(origin_country),
            latitude = VALUES(latitude),
            longitude = VALUES(longitude),
            altitude = VALUES(altitude),
            velocity = VALUES(velocity),
            heading = VALUES(heading),
            temperature = VALUES(temperature),
            windspeed = VALUES(windspeed),
            winddirection = VALUES(winddirection),
            weathercode = VALUES(weathercode),
            fetched_at = VALUES(fetched_at),
            inserted_at = VALUES(inserted_at)
    """
    try:
        cursor.executemany(query, records)
        conn.commit()
    except Error as e:
        print(f"[ERROR] Failed to insert/update records into MySQL: {e}")
        conn.rollback()
    finally:
        cursor.close()


# -------------------------------------------------------------------
# 4) Main Ingestion Cycle
# -------------------------------------------------------------------

@CYCLE_DURATION.time()
def run_once(conn, bbox, limit=None):
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"[{now_str}] Fetching live flight telemetry...")

    try:
        flights = fetch_flights(bbox)
    except Exception as e:
        print(f"  [ERROR] Failed to fetch flights: {e}")
        return

    print(f"  -> Discovered {len(flights)} active flights.")
    FLIGHTS_FETCHED.set(len(flights))

    if limit:
        flights = flights[:limit]

    weather_cache = {}
    records = []
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    for f in flights:
        if shutdown_requested:
            print("  [WARN] Aborting weather correlation loop due to pending shutdown signal.")
            break
        weather = get_weather_cached(f["latitude"], f["longitude"], weather_cache)
        records.append((
            f["icao24"],
            f["callsign"],
            f["origin_country"],
            f["latitude"],
            f["longitude"],
            f["altitude"],
            f["velocity"],
            f["heading"],
            weather.get("temperature"),
            weather.get("windspeed"),
            weather.get("winddirection"),
            weather.get("weathercode"),
            f["fetched_at"],
            now_iso,
        ))

    if records:
        try:
            save_records(conn, records)
        except mysql.connector.OperationalError:
            print("  [WARN] MySQL connection lost. Reconnecting...")
            conn.reconnect(attempts=3, delay=2)
            save_records(conn, records)

        RECORDS_SAVED.inc(len(records))
        print(f"  -> Successfully committed {len(records)} records to MySQL ( across {len(weather_cache)} weather grids ).")


# -------------------------------------------------------------------
# Entrypoint
# -------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="FlightOps Data Ingestion Service")
    parser.add_argument("--once", action="store_true", help="Run a single ingestion cycle and exit")
    parser.add_argument("--interval", type=int, default=DEFAULT_INTERVAL, help="Polling interval in seconds (default: 60)")
    parser.add_argument("--limit", type=int, default=None, help="Maximum number of flights to process per cycle")
    args = parser.parse_args()

    bbox = None  # adsb.lol uses a center point and radius, configured through environment variables.

    print(f"[INFO] Connecting to MySQL at {DB_HOST}:{DB_PORT}...")
    conn = get_db_connection()

    if args.once:
        run_once(conn, bbox, limit=args.limit)
        conn.close()
        return

    start_http_server(METRICS_PORT)
    print(f"[INFO] Prometheus metrics and health endpoint exposed on port {METRICS_PORT}")
    print(f"[INFO] Connected successfully to MySQL database: {DB_NAME}")
    print(f"[INFO] Ingestion service running continuously (interval: {args.interval}s). Press Ctrl+C to stop.")

    while not shutdown_requested:
        try:
            run_once(conn, bbox, limit=args.limit)
        except requests.RequestException as e:
            print(f"  [ERROR] Network error during ingestion cycle: {e}")

        for _ in range(args.interval):
            if shutdown_requested:
                break
            time.sleep(1)

    if conn.is_connected():
        conn.close()
    print("[INFO] Database connection closed cleanly. Shutdown complete.")
    sys.exit(0)


if __name__ == "__main__":
    main()
