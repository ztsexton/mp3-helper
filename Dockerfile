FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
# Secrets should be mounted at runtime via Kubernetes secrets or docker volume
# Example: -v /path/to/secrets:/secrets:ro
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
