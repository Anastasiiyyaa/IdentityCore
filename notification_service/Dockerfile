# Notification Service Dockerfile
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy shared module first
COPY shared /app/shared

# Copy requirements and install dependencies
COPY notification_service/requirements.txt /app/requirements.txt
RUN sed -i 's|^-e ../shared.*$||' /app/requirements.txt && \
    pip install --no-cache-dir -r /app/requirements.txt

# Copy application code
COPY notification_service/notification_app /app/notification_app

EXPOSE 8000

CMD ["uvicorn", "notification_app.main:app", "--host", "0.0.0.0", "--port", "8000"]