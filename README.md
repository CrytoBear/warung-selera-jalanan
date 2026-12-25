# Warung Selera Jalanan

DevOps Essentials: Docker and Docker Hub practical test

- **Name:** Hilmi Haikal bin Hasan
- **Student ID:** 52227124091
- **Docker Hub:** [stall-web](https://hub.docker.com/r/imikal/stall-web), [stall-fridge-sim](https://hub.docker.com/r/imikal/stall-fridge-sim), [stall-delivery-sim](https://hub.docker.com/r/imikal/stall-delivery-sim)
- **Google Site:** https://sites.google.com/view/warung-selera-jalanan-52227124

This is a food stall system that runs in four Docker containers. Customers order food on the website, follow the delivery, and see the fridge temperature.

## What you need

- Docker Desktop (Docker 24 or later, with Compose v2)
- Git
- Ports 8080 and 1883 must be free

You do not need to build anything. The images are downloaded from Docker Hub.

## How to run it

Use PowerShell.

**1. Download the project**

```powershell
git clone https://github.com/CrytoBear/warung-selera-jalanan.git
cd warung-selera-jalanan
```

**2. Make the settings file**

```powershell
Copy-Item .env.example .env
```

Open `.env` and change these lines. Use letters and numbers only for the password.

```
DOCKERHUB_USER=imikal
STALL_NAME=Warung Selera Jalanan 52227124091
MQTT_USER=stall
MQTT_PASS=choose-your-own
```

**3. Make the broker login**

Type the same password as `MQTT_PASS`, two times. Nothing shows while you type.

```powershell
docker run --rm -it -v "${PWD}/mosquitto:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd -c /mosquitto/config/passwd stall
docker run --rm -v "${PWD}/mosquitto:/mosquitto/config" eclipse-mosquitto:2 chmod 644 /mosquitto/config/passwd
```

**4. Start the system**

```powershell
docker compose up -d
docker compose ps
```

Four services should be running, and `broker` should be healthy.

**5. Open the pages**

| Page | Address | What to try |
| --- | --- | --- |
| Order | http://localhost:8080 | Add food, type an address, press Place order |
| Fridge | http://localhost:8080/fridge | A new temperature comes every 5 seconds |
| Delivery | http://localhost:8080/delivery | The order reaches Delivered in about 45 seconds |

**6. Stop the system**

```powershell
docker compose down
```

The orders stay saved. `docker compose down -v` also deletes the orders.

## Folders

| Folder or file | What it is |
| --- | --- |
| `web/` | Ordering website (Flask) |
| `fridge-sim/` | Fake fridge sensor. It sends an alert after 3 readings above 5.0 °C |
| `delivery-sim/` | Moves each order from placed to delivered |
| `mosquitto/` | MQTT broker settings |
| `wokwi/` | ESP32 fridge circuit for the Wokwi simulator |
| `broken/` | Practice folder for Task 6 Part A |
| `docker-compose.yml` | Starts all four containers |

## If something goes wrong

| Problem | What to do |
| --- | --- |
| `broker` stops or is unhealthy | Do step 3 again, then `docker compose up -d --force-recreate` |
| Port is already in use | Stop the other program or container that uses 8080 or 1883 |
| Google Site pages do not load | They run from my laptop, so please contact me. The local setup above works without it |

## Notes

- `.env` and `mosquitto/passwd` are not in this repository because they hold passwords.
