"""
Historique/rabbitmq_consumer.py
Listens to the 'wams_events' RabbitMQ queue and saves every event
as an ActionLog entry in the database.

This runs as a separate Django management command:
    python manage.py start_consumer

It acts as a BACKUP to the HTTP log endpoint — if the HTTP call from
GalleryImage fails, the event still arrives here via RabbitMQ.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)


def handle_event(event: dict):
    """
    Process a single event from the queue and save it to the database.
    Called for every message received from RabbitMQ.
    """
    # Django ORM is available because this runs inside a management command
    from Historique.models import ActionLog

    event_type = event.get("event", "other")
    data = event.get("data", {})
    service = event.get("service", "unknown")

    # Map RabbitMQ event names to ActionLog action types
    ACTION_MAP = {
        "user_registered":      "user_registered",
        "user_login":           "user_login",
        "image_uploaded":       "image_uploaded",
        "image_deleted":        "image_deleted",
        "image_verified":       "image_verified",
        "history_image_uploaded": "image_uploaded",
        "history_image_deleted":  "image_deleted",
        "history_image_verified": "image_verified",
    }

    action = ACTION_MAP.get(event_type, "other")
    user_id = data.get("user_id")

    if not user_id:
        logger.warning(f"[Consumer] Event '{event_type}' has no user_id — skipping")
        return

    ActionLog.objects.create(
        user_id=user_id,
        action=action,
        details=data,
        service=service,
    )
    logger.info(f"[Consumer] Saved event '{event_type}' for user {user_id}")


def start_consumer():
    """
    Connect to RabbitMQ and start consuming messages.
    Blocks forever — meant to run in a background thread or process.
    """
    import pika

    url = os.environ.get("RABBITMQ_URL", "amqp://admin:admin@localhost:5672/")

    logger.info("[Consumer] Connecting to RabbitMQ...")
    connection = pika.BlockingConnection(pika.URLParameters(url))
    channel = connection.channel()
    channel.queue_declare(queue="wams_events", durable=True)

    # Only fetch one message at a time — don't overwhelm this service
    channel.basic_qos(prefetch_count=1)

    def callback(ch, method, properties, body):
        try:
            event = json.loads(body)
            logger.info(f"[Consumer] Received: {event.get('event')}")
            handle_event(event)
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            logger.error(f"[Consumer] Failed to process message: {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_consume(queue="wams_events", on_message_callback=callback)
    logger.info("[Consumer] Waiting for events. Press CTRL+C to stop.")
    channel.start_consuming()
