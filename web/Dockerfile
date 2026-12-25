# Pinned slim base keeps the image small and repeatable
FROM python:3.12-slim

# Defaults only. The broker login is passed in at run time, never stored here.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STALL_NAME="Warung Selera Jalanan" \
    PORT=8080 \
    DB_PATH=/data/orders.db

WORKDIR /srv/web

# Dependencies first: this layer stays cached when only the source changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Unprivileged user that owns only the order data folder
RUN groupadd --gid 1500 warung \
 && useradd --uid 1500 --gid warung --no-create-home --shell /usr/sbin/nologin warung \
 && install -d -o warung -g warung /data

# Source last, because it changes most often
COPY . .

USER warung
EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=4s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import os,urllib.request as u; u.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health', timeout=3)"]

# One worker keeps one MQTT connection; threads serve several customers at once.
# gunicorn listens on $PORT by itself when no --bind is given.
CMD ["gunicorn", "--workers", "1", "--threads", "8", "--no-control-socket", "--worker-tmp-dir", "/dev/shm", "--access-logfile", "-", "app:app"]
