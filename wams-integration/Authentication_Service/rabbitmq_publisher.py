"""
rabbitmq_publisher.py
Utility to publish events to RabbitMQ.
Place this file in the Authentication_Service root folder.

Usage:
    from rabbitmq_publisher import publish_event
    publish_event('user_registered', {'user_id': 1, 'username': 'alice'})
"""

import os
import json
import logging

logger = logging.getLogger(__name__)


def publish_event(event_type: str, data: dict, queue: str = "wams_events"):
    """
    Publish an event to RabbitMQ.
    Fire-and-forget — if RabbitMQ is down, we log the warning and continue.
    """
    try:
        import pika

        url = os.environ.get("RABBITMQ_URL", "amqp://admin:admin@localhost:5672/")
        connection = pika.BlockingConnection(pika.URLParameters(url))
        channel = connection.channel()

        # durable=True means the queue survives a RabbitMQ restart
        channel.queue_declare(queue=queue, durable=True)

        message = json.dumps({
            "event": event_type,
            "service": "auth_service",
            "data": data,
        })

        channel.basic_publish(
            exchange="",
            routing_key=queue,
            body=message,
            properties=pika.BasicProperties(
                delivery_mode=2,  # Make message persistent
            ),
        )

        connection.close()
        logger.info(f"[RabbitMQ] Published event: {event_type}")

    except Exception as e:
        # Never crash the main request because of RabbitMQ
        logger.warning(f"[RabbitMQ] Could not publish event '{event_type}': {e}")
