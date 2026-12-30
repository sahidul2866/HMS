FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.lock ./requirements.lock
RUN pip install --no-cache-dir --require-hashes -r requirements.lock \
    && pip uninstall -y pip setuptools wheel \
    && rm -rf /usr/local/lib/python3.11/ensurepip
COPY backend/ ./
COPY deployment/hospitals/saveon.json /app/hospital.json
COPY deployment/hospitals/saveon.json deployment/hospitals/saveon-directory.json deployment/hospitals/saveon-investigations.csv /deployment/hospitals/
COPY deployment/hospitals/saveon-catalog.enc /deployment/hospitals/
COPY deployment/digitalocean/backend-entrypoint.sh /app/entrypoint.sh
RUN chmod 755 /app/entrypoint.sh && useradd --uid 10001 --create-home hms
USER hms
EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]
