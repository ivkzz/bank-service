"""Модуль инициализации соединения с базой данных."""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from core.config import settings

# Создаем асинхронный движок SQLAlchemy
engine = create_async_engine(settings.DATABASE_URL, echo=False)

# Фабрика сессий для работы с БД
# pylint: disable=invalid-name
AsyncSessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)

# Базовый класс для моделей
Base = declarative_base()


# Зависимость для получения сессии базы данных
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Асинхронный генератор сессий базы данных (FastAPI dependency)."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
