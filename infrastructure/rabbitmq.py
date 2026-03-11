"""Модуль работы с RabbitMQ для асинхронных задач."""

import json
import logging

import aio_pika
from aio_pika.abc import AbstractRobustConnection

from core.config import settings

logger = logging.getLogger(__name__)


async def get_rabbitmq_connection() -> AbstractRobustConnection:
    """Устанавливает устойчивое (robust) соединение с RabbitMQ."""
    return await aio_pika.connect_robust(settings.RABBITMQ_URL)


async def publish_check_payment_task(payment_id: str, external_id: str):
    """
    Публикует задачу в очередь RabbitMQ для асинхронной проверки статуса платежа в банковском шлюзе.
    Использует стандартную очередь (durable=True) для гарантии доставки.
    В высоконагруженных системах здесь может применяться delayed exchange для отложенной проверки.
    """
    connection = await get_rabbitmq_connection()
    async with connection:
        channel = await connection.channel()

        # Объявляем стандартную очередь с флагом durable для персистентности
        queue = await channel.declare_queue("payment_sync_queue", durable=True)
        message_body = json.dumps(
            {"payment_id": payment_id, "external_id": external_id}
        ).encode()

        message = aio_pika.Message(
            body=message_body, delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )

        await channel.default_exchange.publish(message, routing_key=queue.name)
        logger.info("Published check_payment task for payment_id %s", payment_id)
