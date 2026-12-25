"""Fridge simulator: publishes a reading every few seconds and an alert when it stays warm."""
import json
import logging
import math
import os
import random
import time
import uuid
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASS")
TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
FRIDGE_ID = os.getenv("FRIDGE_ID", "fridge-01")
INTERVAL = float(os.getenv("PUBLISH_INTERVAL_S", "5"))
BASE_TEMP = float(os.getenv("BASE_TEMP_C", "3.5"))
THRESHOLD = float(os.getenv("ALERT_THRESHOLD_C", "5.0"))
TOPIC = f"{os.getenv('TOPIC_PREFIX', 'stall')}/fridge/{FRIDGE_ID}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s fridge-sim %(levelname)s %(message)s")
log = logging.getLogger("fridge-sim")


def on_connect(client, userdata, flags, reason, properties):
    if reason.is_failure:
        log.error("login refused by %s:%s (%s)", HOST, PORT, reason)
    else:
        log.info("connected to %s:%s, publishing on %s/telemetry", HOST, PORT, TOPIC)


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{FRIDGE_ID}-{uuid.uuid4().hex[:8]}")
    if USER:
        client.username_pw_set(USER, PASSWORD)
    if TLS:
        client.tls_set()
    client.on_connect = on_connect
    client.on_connect_fail = lambda *_: log.warning("broker %s:%s not reachable, retrying", HOST, PORT)
    client.on_disconnect = lambda *args: log.warning("disconnected (%s), retrying", args[3])
    client.reconnect_delay_set(1, 15)
    client.connect_async(HOST, PORT, keepalive=30)
    client.loop_start()

    step = door_left = warm = 0
    while True:
        if client.is_connected():
            # Slow compressor cycle, a little noise, and a small bump while the door is open
            if door_left:
                door_left -= 1
            elif random.random() < 0.06:
                door_left = 2
            temp = BASE_TEMP + 0.5 * math.sin(step / 6) + random.uniform(-0.15, 0.15) + (0.6 if door_left else 0)
            temp = round(temp, 1)
            reading = {"fridgeId": FRIDGE_ID, "tempC": temp, "doorOpen": bool(door_left)}
            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
            client.publish(f"{TOPIC}/telemetry", json.dumps({**reading, "ts": stamp}))
            log.info("tempC=%.1f doorOpen=%s", temp, bool(door_left))

            warm = warm + 1 if temp > THRESHOLD else 0
            # First alert on the third warm reading in a row, then a reminder every six
            if warm >= 3 and (warm - 3) % 6 == 0:
                alert = {
                    "fridgeId": FRIDGE_ID,
                    "tempC": temp,
                    "message": f"Above {THRESHOLD} C for {warm} readings in a row. Check the fridge.",
                    "ts": stamp,
                }
                client.publish(f"{TOPIC}/alert", json.dumps(alert), qos=1)
                log.warning("ALERT %s", alert["message"])
            step += 1
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
