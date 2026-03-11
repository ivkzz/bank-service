"""RabbitMQ воркер для проверки статуса платежей в фоне."""

import asyncio
import json
import logging
import uuid

from core.database import AsyncSessionLocal
from infrastructure.rabbitmq import get_rabbitmq_connection, publish_check_payment_task
from services.payment_service import PaymentService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def process_message(message):
    """
    Обрабатывает одно входящее сообщение из очереди RabbitMQ.
    Если платеж все еще в процессе, возвращает задачу обратно в очередь
    во избежание блокировки.
    """
    async with message.process():
        data = json.loads(message.body)
        payment_id_str = data.get("payment_id")
        external_id = data.get("external_id")

        if not payment_id_str or not external_id:
            logger.error("Invalid message format: missing required fields.")
            return

        payment_id = uuid.UUID(payment_id_str)
        logger.info("Processing check_payment task for payment_id: %s", payment_id)

        async with AsyncSessionLocal() as session:
            service = PaymentService(session)
            # Синхронизация статуса платежа с внешним банковским API.
            resolved = await service.sync_external_payment(payment_id, external_id)

            if not resolved:
                # Статус платежа еще не определен банком.
                # Повторяем проверку через заданный интервал времени.
                logger.info("Payment %s still pending. Retrying later...", payment_id)
                await asyncio.sleep(2)
                await publish_check_payment_task(str(payment_id), external_id)
            else:
                logger.info("Payment %s resolved and finalized.", payment_id)


async def start_worker():
    """
    Точка входа для запуска воркера. Устанавливает соединение с RabbitMQ,
    начинает прослушку очереди и вызывает 'process_message' для каждой задачи.
    """
    logger.info("Starting RabbitMQ worker...")
    connection = await get_rabbitmq_connection()
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)

        queue = await channel.declare_queue("payment_sync_queue", durable=True)
        logger.info("Listening on payment_sync_queue...")

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                # Обработка сообщения
                await process_message(message)


if __name__ == "__main__":
    asyncio.run(start_worker())
