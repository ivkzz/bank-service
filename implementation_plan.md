# Архитектура и План Реализации (Implementation Plan)

## Цель (Goal Description)
Спроектировать и реализовать REST API сервис на FastAPI для обработки платежей по заказам (наличные и банковский эквайринг). Решение должно демонстрировать навыки проектирования чистой архитектуры (Service Layer, Repository), асинхронного программирования (FastAPI, aio-pika) и работы с внешними системами через REST-клиентов и брокеры сообщений (RabbitMQ).

## Архитектурный Подход

### 1. Доменные Сущности (Модели БД)
Мы будем использовать PostgreSQL и `SQLAlchemy` (асинхронный движок).
- **Order (Заказ):**
  - `id` (UUID)
  - `amount` (Decimal)
  - `status` (Enum: `not_paid`, `partially_paid`, `paid`)
- **Payment (Платеж):**
  - `id` (UUID)
  - `order_id` (FK)
  - `amount` (Decimal)
  - `type` (Enum: `cash`, `acquiring`)
  - `status` (Enum: `pending`, `success`, `failed`, `refunded`)
  - `external_id` (String, nullable) - для хранения ID платежа в банке.
  - `created_at`, `updated_at`

### 2. Паттерны Проектирования
- **Repository Pattern:** Абстрагирует работу с БД (CRUD операции для Order и Payment).
- **Service Layer (Бизнес-логика):** Содержит основную логику валидации (сумма платежей не превышает заказ) и пересчета статуса заказа (`recalculate_order_status`). Общий интерфейс для `deposit` и `refund`.
- **Strategy / Abstract Factory (Полиморфизм платежей):** Интерфейс `PaymentProvider` с методами `process_deposit` и `process_refund`.
  - `CashPaymentProvider`: Сразу переводит статус в `success`.
  - `AcquiringPaymentProvider`: Вызывает `bank.api/acquiring_start`. Если ок — статус `pending`, внешний ID сохраняется, и задача отправляется в RabbitMQ.

### 3. Интеграция с API Банка (HTTP Client)
Отдельный класс `BankAPIClient`, использующий `httpx` (асинхронный клиент), для вызовов:
- `POST /bank.api/acquiring_start`
- `GET /bank.api/acquiring_check`
Клиент должен обрабатывать таймауты и ошибки 5xx (возможно, паттерн Retry).

### 4. Фоновая Синхронизация (RabbitMQ)
- **Producer:** При создании эквайрингового платежа в статус `pending`, сервис отправляет сообщение (JSON с `payment_id` и `external_id`) в очередь `payment_sync_queue`.
- **Consumer (Worker):** Отдельный или встроенный `asyncio` таск (используем `aio-pika`), который слушает очередь.
  - При получении сообщения вызывает `BankAPIClient.check_payment(external_id)`.
  - Если статус в банке изменился на `success` или `error` — через `PaymentService` обновляет статус платежа и пересчитывает статус заказа.
  - Если всё ещё `pending` — возвращает сообщение в очередь с задержкой (Dead Letter Exchange / TTL подход для отложенного retry).

## Структура Проекта (Proposed Structure)

```
payment_service/
├── api/
│   ├── routes/          # RESTful ручки (FastAPI routers)
│   ├── schemas/         # Pydantic модели (DTO)
│   └── dependencies.py  # DI (Database, Services)
├── core/
│   ├── config.py        # Настройки (Pydantic BaseSettings)
│   └── database.py      # SQLAlchemy engine/session
├── domain/
│   ├── models.py        # SQLAlchemy сущности (Order, Payment)
│   └── enums.py         # Перечисления (PaymentType, OrderStatus)
├── services/
│   ├── payment_service.py # Основная бизнес-логика
│   ├── payment_providers.py # Стратегии (Cash, Acquiring)
│   └── bank_client.py   # Клиент к bank.api
├── infrastructure/
│   ├── repositories.py  # Паттерн Repository
│   └── rabbitmq.py      # aio-pika producer и consumer
├── worker.py            # Точка входа для фонового процесса RabbitMQ
├── main.py              # Точка входа FastAPI
├── alembic/             # Миграции БД
├── tests/               # Pytest (unit & integration)
├── docker-compose.yml   # Запуск PostgreSQL и RabbitMQ
├── Dockerfile
└── requirements.txt
```

## План тестирования (Verification Plan)
1. **Unit-тесты (`pytest`):** Тестирование `PaymentService` и `PaymentProvider` с замокированными репозиториями и `BankAPIClient` (через `pytest-mock`), проверка правила суммы.
2. **Интеграционные тесты:** Запуск на тестовой БД (пересчет статусов заказа при множественных платежах).
3. **Ручное тестирование:** Поднять стек через `docker-compose up`, создать заказ через Swagger (`/orders`), оплатить наличными, оплатить через эквайринг (увидеть, как воркер синхронизирует статус).
