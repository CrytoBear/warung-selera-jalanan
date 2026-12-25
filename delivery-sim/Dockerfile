FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /srv/delivery

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --uid 1502 --no-create-home --shell /usr/sbin/nologin rider

COPY delivery.py .

USER rider
CMD ["python", "delivery.py"]
