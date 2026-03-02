FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

EXPOSE 8000

CMD ["sh", "-c", "test -d /app/src && watchmedo auto-restart --directory=/app/src --patterns=*.py --recursive -- uvicorn src.crm.api.crm_api:app --host 0.0.0.0 --port 8000"]
