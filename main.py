from fastapi import FastAPI
from api.routes import orders, payments, bank_mock
import logging

logging.basicConfig(level=logging.INFO)

# Инициализация приложения FastAPI
app = FastAPI(title="Payment Service API")

# Подключение роутеров
app.include_router(orders.router)
app.include_router(payments.router)
# Подключение роутера банковской заглушки для эмуляции эквайринга
app.include_router(bank_mock.router)

@app.get("/health")
async def health_check():
    """Проверка доступности сервиса"""
    return {"status": "ok"}
