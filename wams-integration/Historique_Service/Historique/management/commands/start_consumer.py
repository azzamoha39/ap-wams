"""
Historique/management/commands/start_consumer.py

Adds the command:  python manage.py start_consumer

This starts the RabbitMQ consumer in the foreground.
In Docker, it runs automatically via apps.py in a background thread.
You can also run it manually for testing.
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Start the RabbitMQ consumer for the Historique service"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting RabbitMQ consumer..."))
        from Historique.rabbitmq_consumer import start_consumer
        start_consumer()
