#!/bin/bash
set -e

# Ожидание готовности базы данных
echo "Waiting for postgres..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "PostgreSQL started"

# Запуск юнит-тестов перед деплоем
echo "Running tests..."
env PYTHONPATH=. pytest tests/
echo "Tests passed successfully"

# Применение миграций
echo "Running migrations..."
alembic upgrade head

# Если переданы аргументы, выполняем их
if [ $# -gt 0 ]; then
  echo "Executing command: $@"
  exec "$@"
else
  # По умолчанию запуск приложения
  echo "Starting application..."
  exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload
fi
