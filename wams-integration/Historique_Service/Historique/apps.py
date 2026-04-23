"""
Historique/apps.py  —  registers with Consul on startup
and starts the RabbitMQ consumer in a background thread.
"""
from django.apps import AppConfig


class HistoriqueConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "Historique"

    def ready(self):
        import threading

        # ── 1. Register with Consul ───────────────────────────────
        def register():
            import time, os, socket, requests, logging
            logger = logging.getLogger(__name__)
            time.sleep(3)

            consul_host = os.environ.get("CONSUL_HOST", "localhost")
            consul_port = os.environ.get("CONSUL_PORT", "8500")
            service_ip = socket.gethostbyname(socket.gethostname())

            payload = {
                "ID": f"historique_service-{service_ip}",
                "Name": "historique_service",
                "Address": service_ip,
                "Port": 8003,
                "Tags": ["django", "historique", "wams"],
                "Check": {
                    "HTTP": f"http://{service_ip}:8003/api/history/health/",
                    "Interval": "10s",
                    "Timeout": "5s",
                    "DeregisterCriticalServiceAfter": "30s",
                },
            }
            try:
                resp = requests.put(
                    f"http://{consul_host}:{consul_port}/v1/agent/service/register",
                    json=payload, timeout=5,
                )
                if resp.status_code == 200:
                    logger.info("[Consul] historique_service registered ✓")
            except Exception as e:
                logger.warning(f"[Consul] Registration failed: {e}")

        threading.Thread(target=register, daemon=True).start()

        # ── 2. Start RabbitMQ consumer in background ──────────────
        def start_consumer():
            import time, logging
            logger = logging.getLogger(__name__)
            time.sleep(5)  # Wait for RabbitMQ to be ready
            try:
                from Historique.rabbitmq_consumer import start_consumer as consume
                logger.info("[Consumer] Starting RabbitMQ consumer thread...")
                consume()
            except Exception as e:
                logger.error(f"[Consumer] Failed to start: {e}")

        threading.Thread(target=start_consumer, daemon=True).start()
