
import os
import re
import time
import sqlite3
import subprocess
import platform
from datetime import datetime

import pandas as pd
import joblib

# ---------------- CONFIGURATION ----------------

MODEL_PATH = "internet_outage_model.pkl"
DB_PATH = "netguard_history.db"
INTERVAL = 10
PING_HOST = "1.1.1.1"
PING_COUNT = 4

# ---------------- LOAD MODEL ----------------

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        f"Model not found: {MODEL_PATH}"
    )

model = joblib.load(MODEL_PATH)

# ---------------- DATABASE ----------------

def initialize_database():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            ping_ms REAL,
            signal_dbm REAL,
            signal_percent REAL,
            packet_loss_pct REAL,
            prediction TEXT,
            connection_status TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_record(data):
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        INSERT INTO monitoring_history (
            timestamp,
            ping_ms,
            signal_dbm,
            signal_percent,
            packet_loss_pct,
            prediction,
            connection_status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        data["timestamp"],
        data["ping_ms"],
        data["signal_dbm"],
        data["signal_percent"],
        data["packet_loss_pct"],
        data["prediction"],
        data["connection_status"]
    ))

    conn.commit()
    conn.close()


# ---------------- PING MONITORING ----------------

def measure_network():

    command = [
        "ping",
        "-n", str(PING_COUNT),
        "-w", "1500",
        PING_HOST
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=10
    )

    output = result.stdout + result.stderr

    # Windows English output parser
    loss_match = re.search(
        r"\((\d+)%\s*loss\)",
        output,
        re.IGNORECASE
    )

    avg_match = re.search(
        r"Average\s*=\s*(\d+)ms",
        output,
        re.IGNORECASE
    )

    if loss_match:
        packet_loss = float(loss_match.group(1))
    else:
        packet_loss = None

    if avg_match:
        ping_ms = float(avg_match.group(1))
    else:
        times = re.findall(
            r"time[=<]\s*(\d+)ms",
            output,
            re.IGNORECASE
        )
        ping_ms = (
            sum(map(int, times)) / len(times)
            if times else None
        )

    # If every ping failed, record 100% loss.
    if packet_loss is None and not times_found(output):
        packet_loss = 100.0

    if ping_ms is None and packet_loss is not None and packet_loss == 100:
        ping_ms = 2000.0

    return ping_ms, packet_loss


def times_found(output):
    return bool(re.search(
        r"time[=<]\s*\d+ms",
        output,
        re.IGNORECASE
    ))


# ---------------- WIFI SIGNAL ----------------

def measure_wifi_signal():

    if platform.system() != "Windows":
        return None, None

    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5
        )

        match = re.search(
            r"Signal\s*:\s*(\d+)%",
            result.stdout,
            re.IGNORECASE
        )

        if not match:
            return None, None

        signal_percent = float(match.group(1))

        # Approximate conversion, not a direct dBm measurement.
        signal_dbm = (signal_percent / 2) - 100

        return signal_dbm, signal_percent

    except (subprocess.SubprocessError, OSError):
        return None, None


# ---------------- AI PREDICTION ----------------

def predict_status(ping, signal, packet_loss):

    if ping is None or packet_loss is None or signal is None:
        return "Prediction Unavailable"

    input_data = pd.DataFrame(
        [[ping, signal, packet_loss]],
        columns=[
            "ping_ms",
            "signal_dbm",
            "packet_loss_pct"
        ]
    )

    prediction = model.predict(input_data)[0]

    return (
        "Outage Warning"
        if prediction == 1
        else "Normal Connection"
    )


# ---------------- MAIN MONITOR ----------------

def run_monitor():

    initialize_database()

    print("=" * 55)
    print("       NETGUARD AI - LAPTOP MONITORING AGENT")
    print("=" * 55)
    print(f"Monitoring interval: {INTERVAL} seconds")
    print(f"Ping destination: {PING_HOST}")
    print("Press CTRL+C to stop monitoring.")
    print("=" * 55)

    while True:

        try:
            timestamp = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            ping, packet_loss = measure_network()

            signal, signal_percent = measure_wifi_signal()

            prediction = predict_status(
                ping,
                signal,
                packet_loss
            )

            connected = (
                ping is not None
                and packet_loss is not None
                and packet_loss < 100
            )

            status = (
                "Connected"
                if connected
                else "Disconnected"
            )

            record = {
                "timestamp": timestamp,
                "ping_ms": ping,
                "signal_dbm": signal,
                "signal_percent": signal_percent,
                "packet_loss_pct": packet_loss,
                "prediction": prediction,
                "connection_status": status
            }

            save_record(record)

            print("-" * 55)
            print("Time:", timestamp)
            print("Connection:", status)
            print("Ping:", ping, "ms")
            print("Wi-Fi Signal:", signal_percent, "%")
            print("Estimated Signal:", signal, "dBm")
            print("Packet Loss:", packet_loss, "%")
            print("AI Prediction:", prediction)
            print("Database: Record Saved")

            time.sleep(INTERVAL)

        except KeyboardInterrupt:
            print("\nMonitoring stopped by user.")
            break

        except Exception as error:
            print("Monitoring error:", error)
            time.sleep(INTERVAL)


if __name__ == "__main__":
    run_monitor()
