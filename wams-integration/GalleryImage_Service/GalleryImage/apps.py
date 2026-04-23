"""
GalleryImage/apps.py  —  registers with Consul on startup.
"""
from django.apps import AppConfig


class GalleryImageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "GalleryImage"

    def ready(self):
        import threading

        def register():
            import time, os, socket, requests, logging
            logger = logging.getLogger(__name__)
            time.sleep(3)

            consul_host = os.environ.get("CONSUL_HOST", "localhost")
            consul_port = os.environ.get("CONSUL_PORT", "8500")
            service_ip = socket.gethostbyname(socket.gethostname())

            payload = {
                "ID": f"gallery_service-{service_ip}",
                "Name": "gallery_service",
                "Address": service_ip,
                "Port": 8001,
                "Tags": ["django", "gallery", "wams"],
                "Check": {
                    "HTTP": f"http://{service_ip}:8001/gallery/api/health/",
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
                    logger.info("[Consul] gallery_service registered ✓")
            except Exception as e:
                logger.warning(f"[Consul] Registration failed: {e}")

        threading.Thread(target=register, daemon=True).start()
