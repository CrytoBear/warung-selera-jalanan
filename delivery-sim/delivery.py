"""Delivery simulator: takes each new order through the four statuses."""
import json
import logging
import os
import re
import threading
import time

import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USER = os.getenv("MQTT_USER")
PASSWORD = os.getenv("MQTT_PASS")
TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
PREFIX = os.getenv("TOPIC_PREFIX", "stall")
STEP_S = float(os.getenv("STATUS_STEP_S", "15"))
STATUSES = ["placed", "preparing", "out_for_delivery", "delivered"]

logging.basicConfig(level=logging.INFO, format="%(asctime)s delivery-sim %(levelname)s %(message)s")
log = logging.getLogger("delivery-sim")


def deliver(client, order_id):
    for number, status in enumerate(STATUSES):
        if number:
            time.sleep(STEP_S)
        client.publish(f"{PREFIX}/orders/{order_id}/status", status, qos=1)
        log.info("%s -> %s", order_id, status)


def on_connect(client, userdata, flags, reason, properties):
    if reason.is_failure:
        log.error("login refused by %s:%s (%s)", HOST, PORT, reason)
        return
    client.subscribe(f"{PREFIX}/orders/new", qos=1)
    log.info("connected to %s:%s, waiting for orders", HOST, PORT)


def on_message(client, userdata, msg):
    try:
        order_id = str(json.loads(msg.payload)["orderId"])
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", order_id):
            raise ValueError("bad orderId")
    except (ValueError, KeyError, TypeError) as err:
        log.warning("ignored bad order: %s", err)
        return
    threading.Thread(target=deliver, args=(client, order_id), daemon=True).start()


def main():
    # A fixed id and a kept session let the broker hold orders while this container restarts
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="stall-delivery-sim", clean_session=False)
    if USER:
        client.username_pw_set(USER, PASSWORD)
    if TLS:
        client.tls_set()
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_connect_fail = lambda *_: log.warning("broker %s:%s not reachable, retrying", HOST, PORT)
    client.on_disconnect = lambda *args: log.warning("disconnected (%s), retrying", args[3])
    client.reconnect_delay_set(1, 15)
    client.connect_async(HOST, PORT, keepalive=30)
    client.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
