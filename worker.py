import asyncio
import logging
import json
import uuid
from infrastructure.rabbitmq import get_rabbitmq_connection
from core.database import AsyncSessionLocal
from services.payment_service import PaymentService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def process_message(message):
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
                # В случае, если статус платежа еще не определен (например, ожидает подтверждения банком),
                # повторяем проверку через заданный интервал времени.
                logger.info("Payment %s still pending or temp error. Retrying later...", payment_id)
                from infrastructure.rabbitmq import publish_check_payment_task
                await asyncio.sleep(2)
                await publish_check_payment_task(str(payment_id), external_id)
            else:
                logger.info("Payment %s resolved and finalized.", payment_id)

async def start_worker():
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
