"""Warung Selera Jalanan ordering app (Flask + SQLite + MQTT)."""
import json
import logging
import os
import re
import sqlite3
import threading
from collections import deque
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, render_template, request

from menu import BY_ID, ITEMS

STALL_NAME = os.getenv("STALL_NAME", "Warung Selera Jalanan")
DB_PATH = os.getenv("DB_PATH", "/data/orders.db")
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASS = os.getenv("MQTT_PASS")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
PREFIX = os.getenv("TOPIC_PREFIX", "stall")

STATUSES = ["placed", "preparing", "out_for_delivery", "delivered"]

logging.basicConfig(level=logging.INFO, format="%(asctime)s web %(levelname)s %(message)s")
log = logging.getLogger("web")
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- orders (SQLite) ----------
def db():
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = db()
    with conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 items TEXT NOT NULL, address TEXT NOT NULL, total REAL NOT NULL,
                 status TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL)"""
        )
    conn.close()


def order_code(row_id):
    return f"WSJ{row_id:04d}"


def set_status(code, status):
    """Move an order forward only, so a late message never sends it backwards."""
    match = re.fullmatch(r"WSJ(\d{4,9})", code)
    if not match or status not in STATUSES:
        return
    earlier = STATUSES[: STATUSES.index(status)]
    if not earlier:
        return
    marks = ",".join("?" * len(earlier))
    conn = db()
    with conn:
        conn.execute(
            f"UPDATE orders SET status=?, updated=? WHERE id=? AND status IN ({marks})",
            (status, now(), int(match[1]), *earlier),
        )
    conn.close()


# ---------- fridge readings and order status (MQTT) ----------
fridges = {}
lock = threading.Lock()


def on_connect(client, userdata, flags, reason, properties):
    if reason.is_failure:
        log.error("MQTT login refused by %s:%s (%s)", MQTT_HOST, MQTT_PORT, reason)
        return
    log.info("MQTT connected to %s:%s", MQTT_HOST, MQTT_PORT)
    client.subscribe(
        [(f"{PREFIX}/fridge/+/telemetry", 0), (f"{PREFIX}/fridge/+/alert", 1), (f"{PREFIX}/orders/+/status", 1)]
    )


def on_disconnect(client, userdata, flags, reason, properties):
    log.warning("MQTT disconnected (%s), retrying", reason)


def on_connect_fail(client, userdata):
    log.warning("MQTT broker %s:%s not reachable, retrying", MQTT_HOST, MQTT_PORT)


def on_message(client, userdata, msg):
    try:
        area, name, kind = msg.topic[len(PREFIX) + 1 :].split("/")
        text = msg.payload.decode()
        if area == "orders":
            log.info("order %s is %s", name, text)
            set_status(name, text)
            return
        data = json.loads(text)
        temp = round(float(data["tempC"]), 1)
        with lock:
            if name not in fridges and len(fridges) >= 8:
                return
            fridge = fridges.setdefault(name, {"history": deque(maxlen=60), "alert": None})
            if kind == "alert":
                fridge["alert"] = {"message": str(data.get("message", "Too warm"))[:120], "tempC": temp, "at": now()}
                log.warning("fridge %s alert at %.1f C", name, temp)
            else:
                fridge.update(tempC=temp, doorOpen=bool(data.get("doorOpen")), at=now())
                fridge["history"].append(temp)
                if temp <= 5.0:
                    fridge["alert"] = None
    except (ValueError, KeyError, TypeError, AttributeError) as err:
        log.warning("ignored bad message on %s: %s", msg.topic, err)
    except sqlite3.Error as err:
        log.error("could not save order status: %s", err)


def start_mqtt():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="stall-web", clean_session=False)
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)
    if MQTT_TLS:
        client.tls_set()
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_connect_fail = on_connect_fail
    client.on_message = on_message
    client.reconnect_delay_set(1, 15)
    client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
    client.loop_start()
    return client


# ---------- pages ----------
@app.context_processor
def shared():
    return {"stall_name": STALL_NAME}


@app.get("/")
def home():
    return render_template("order.html", items=ITEMS, page="order")


@app.get("/fridge")
def fridge_page():
    return render_template("fridge.html", page="fridge")


@app.get("/delivery")
def delivery_page():
    return render_template("delivery.html", page="delivery")


# ---------- JSON API ----------
@app.post("/api/orders")
def create_order():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="The order could not be read."), 400
    address = str(body.get("address", "")).strip()
    if not 5 <= len(address) <= 160:
        return jsonify(error="Enter a delivery address of 5 to 160 characters."), 400
    items, total = [], 0
    wanted = body.get("items")
    for item_id, qty in (wanted.items() if isinstance(wanted, dict) else []):
        item = BY_ID.get(item_id)
        if not item or type(qty) is not int or not 1 <= qty <= 20:
            return jsonify(error="Choose 1 to 20 of each item on the menu."), 400
        items.append({"id": item_id, "name": item["name"], "qty": qty, "price": item["price"]})
        total += item["price"] * qty
    if not items:
        return jsonify(error="Your order is empty. Add something first."), 400

    conn = db()
    with conn:
        row_id = conn.execute(
            "INSERT INTO orders (items, address, total, status, created, updated) VALUES (?,?,?,?,?,?)",
            (json.dumps(items), address, round(total, 2), "placed", now(), now()),
        ).lastrowid
    conn.close()
    code = order_code(row_id)
    message = {"orderId": code, "items": [{"name": i["name"], "qty": i["qty"]} for i in items], "address": address}
    client.publish(f"{PREFIX}/orders/new", json.dumps(message), qos=1)
    log.info("order %s saved and published", code)
    return jsonify(orderId=code), 201


@app.get("/api/orders")
def list_orders():
    conn = db()
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 20").fetchall()
    conn.close()
    # The address stays private: this page is public.
    return jsonify(
        [
            {
                "orderId": order_code(r["id"]),
                "items": [{"name": i["name"], "qty": i["qty"]} for i in json.loads(r["items"])],
                "total": r["total"],
                "status": r["status"],
                "created": r["created"],
            }
            for r in rows
        ]
    )


@app.get("/api/fridge")
def fridge_data():
    with lock:
        return jsonify(
            connected=client.is_connected(),
            now=now(),
            fridges=[{"id": k, **v, "history": list(v["history"])} for k, v in sorted(fridges.items()) if "at" in v],
        )


@app.get("/health")
def health():
    try:
        conn = db()
        conn.execute("SELECT 1 FROM orders LIMIT 1")
        conn.close()
    except sqlite3.Error as err:
        return jsonify(status="error", detail=str(err)), 503
    return jsonify(status="ok", mqtt=client.is_connected())


init_db()
client = start_mqtt()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
