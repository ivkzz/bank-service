FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Установка зависимостей для ожидания базы (nc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x /app/entrypoint.sh

EXPOSE 8000
