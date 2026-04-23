"""
GalleryImage/services.py  —  updated to use Consul for service discovery.

Changes from original:
  - AuthService, AIVerificationService, HistoriqueService now look up
    service URLs from Consul instead of relying only on settings.py.
  - HistoriqueService.log_action now ALSO publishes to RabbitMQ so the
    history is recorded even if the HTTP call fails.
Everything else (method signatures, return values) is unchanged.
"""

import os
import requests
import logging
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════
#  Consul helper — looks up a service URL by name
# ══════════════════════════════════════════════════════════════════

def get_service_url(service_name: str, fallback: str) -> str:
    """
    Ask Consul for the address of a service.
    Falls back to the hardcoded URL if Consul is unavailable.
    """
    consul_host = os.environ.get("CONSUL_HOST", "localhost")
    consul_port = os.environ.get("CONSUL_PORT", "8500")

    try:
        resp = requests.get(
            f"http://{consul_host}:{consul_port}/v1/health/service/{service_name}?passing=true",
            timeout=2,
        )
        if resp.status_code == 200:
            services = resp.json()
            if services:
                svc = services[0]["Service"]
                address = svc.get("Address") or consul_host
                port = svc["Port"]
                url = f"http://{address}:{port}"
                logger.debug(f"[Consul] Resolved '{service_name}' → {url}")
                return url
    except requests.exceptions.RequestException as e:
        logger.warning(f"[Consul] Could not resolve '{service_name}': {e}")

    # Consul unavailable — use environment variable or settings fallback
    return fallback


# ══════════════════════════════════════════════════════════════════
#  RabbitMQ publisher (fire-and-forget)
# ══════════════════════════════════════════════════════════════════

def publish_event(event_type: str, data: dict, queue: str = "wams_events"):
    """Publish an event to RabbitMQ. Never raises — gallery must not crash."""
    try:
        import pika, json
        url = os.environ.get("RABBITMQ_URL", "amqp://admin:admin@localhost:5672/")
        connection = pika.BlockingConnection(pika.URLParameters(url))
        channel = connection.channel()
        channel.queue_declare(queue=queue, durable=True)
        channel.basic_publish(
            exchange="",
            routing_key=queue,
            body=json.dumps({"event": event_type, "service": "gallery_service", "data": data}),
            properties=pika.BasicProperties(delivery_mode=2),
        )
        connection.close()
        logger.info(f"[RabbitMQ] Published: {event_type}")
    except Exception as e:
        logger.warning(f"[RabbitMQ] Could not publish '{event_type}': {e}")


# ══════════════════════════════════════════════════════════════════
#  AuthService
# ══════════════════════════════════════════════════════════════════

class AuthService:
    """Client for Authentication_Service with Consul discovery."""

    @staticmethod
    def _base_url():
        fallback = getattr(settings, "AUTH_SERVICE_URL", "http://localhost:8000")
        return get_service_url("auth_service", fallback)

    @classmethod
    def verify_token(cls, token):
        cache_key = f"auth_token_{hash(token)}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        try:
            resp = requests.get(
                f"{cls._base_url()}/api/auth/verify/",
                headers={"Authorization": f"Bearer {token}"},
                timeout=5,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("valid"):
                    user_info = {
                        "user_id": data["user_id"],
                        "username": data["username"],
                        "email": data.get("email", ""),
                    }
                    cache.set(cache_key, user_info, 60 * 30)
                    return user_info
            return None
        except requests.exceptions.RequestException as e:
            logger.warning(f"Auth service unavailable: {e}")
            return cached

    @classmethod
    def register(cls, username, email, password, password_confirm, first_name="", last_name=""):
        try:
            resp = requests.post(
                f"{cls._base_url()}/api/auth/register/",
                json={
                    "username": username, "email": email,
                    "password": password, "password_confirm": password_confirm,
                    "first_name": first_name, "last_name": last_name,
                },
                timeout=5,
            )
            return resp.json(), resp.status_code
        except requests.exceptions.RequestException as e:
            logger.error(f"Auth service unavailable: {e}")
            return {"error": "Authentication service unavailable."}, 503

    @classmethod
    def login(cls, username, password):
        try:
            resp = requests.post(
                f"{cls._base_url()}/api/auth/login/",
                json={"username": username, "password": password},
                timeout=5,
            )
            return resp.json(), resp.status_code
        except requests.exceptions.RequestException as e:
            logger.error(f"Auth service unavailable: {e}")
            return {"error": "Authentication service unavailable."}, 503

    @classmethod
    def is_healthy(cls):
        try:
            return requests.get(f"{cls._base_url()}/api/auth/health/", timeout=0.5).status_code == 200
        except requests.exceptions.RequestException:
            return False


# ══════════════════════════════════════════════════════════════════
#  AIVerificationService
# ══════════════════════════════════════════════════════════════════

class AIVerificationService:
    """Client for smart_preprocessing_service with Consul discovery."""

    @staticmethod
    def _base_url():
        fallback = getattr(settings, "AI_SERVICE_URL", "http://localhost:8002")
        return get_service_url("ai_service", fallback)

    @classmethod
    def analyze_image(cls, image_file_path):
        import mimetypes
        try:
            mime_type = mimetypes.guess_type(image_file_path)[0] or "image/jpeg"
            filename = os.path.basename(image_file_path)
            with open(image_file_path, "rb") as f:
                resp = requests.post(
                    f"{cls._base_url()}/api/analyze/",
                    files={"image": (filename, f, mime_type)},
                    timeout=30,
                )
            if resp.status_code == 200:
                return resp.json()
            logger.error(f"AI service returned {resp.status_code}: {resp.text}")
            return None
        except requests.exceptions.RequestException as e:
            logger.warning(f"AI service unavailable: {e}")
            return None

    @classmethod
    def is_healthy(cls):
        try:
            return requests.get(f"{cls._base_url()}/api/health/", timeout=0.5).status_code == 200
        except requests.exceptions.RequestException:
            return False


# ══════════════════════════════════════════════════════════════════
#  HistoriqueService
# ══════════════════════════════════════════════════════════════════

class HistoriqueService:
    """
    Client for Historique_Service.
    Logs via HTTP AND publishes to RabbitMQ so history is
    captured even if the HTTP call fails.
    """

    @staticmethod
    def _base_url():
        fallback = getattr(settings, "HISTORIQUE_SERVICE_URL", "http://localhost:8003")
        return get_service_url("historique_service", fallback)

    @classmethod
    def log_action(cls, user_id, action, details=None):
        payload = {
            "user_id": user_id,
            "action": action,
            "details": details or {},
            "service": "GalleryImage_Service",
        }

        # ✅ Also publish to RabbitMQ (backup channel)
        publish_event(f"history_{action}", payload)

        # HTTP call to Historique service (original behavior)
        try:
            requests.post(
                f"{cls._base_url()}/api/history/log/",
                json=payload,
                timeout=2,
            )
        except requests.exceptions.RequestException as e:
            logger.warning(f"History service unavailable (HTTP): {e}")

    @classmethod
    def is_healthy(cls):
        try:
            return requests.get(f"{cls._base_url()}/api/history/health/", timeout=0.5).status_code == 200
        except requests.exceptions.RequestException:
            return False
