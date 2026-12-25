FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /srv/fridge

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --uid 1501 --no-create-home --shell /usr/sbin/nologin sensor

COPY fridge.py .

USER sensor
CMD ["python", "fridge.py"]
