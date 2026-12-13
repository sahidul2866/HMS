FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY deployment/hospitals/saveon.json /app/hospital.json
COPY deployment/digitalocean/backend-entrypoint.sh /app/entrypoint.sh
RUN chmod 755 /app/entrypoint.sh && useradd --uid 10001 --create-home hms
USER hms
EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]
