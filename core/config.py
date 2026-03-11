"""Модуль содержит настройки конфигурации приложения."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Класс настроек приложения с использованием Pydantic."""

    DATABASE_URL: str = "postgresql+asyncpg://user:password@db:5432/payment_db"
    RABBITMQ_URL: str = "amqp://guest:guest@rabbitmq:5672/"
    BANK_API_URL: str = "http://api:8000/bank.api"  # self host bank api mock

    # Позволяет переопределять через .env или системные переменные
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
