# Auth Service Dockerfile
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy shared module first
COPY shared /app/shared

# Copy requirements and install dependencies
COPY auth_service/requirements.txt /app/requirements.txt
# Replace editable shared reference for container build
RUN sed -i 's|^-e ../shared.*$||' /app/requirements.txt && \
    pip install --no-cache-dir -r /app/requirements.txt

# Copy application code
COPY auth_service/auth_app /app/auth_app

EXPOSE 8000

CMD ["uvicorn", "auth_app.main:app", "--host", "0.0.0.0", "--port", "8000"]