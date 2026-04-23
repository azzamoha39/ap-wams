"""
Auth/apps.py  —  updated to register with Consul on startup
and publish login/register events to RabbitMQ.
"""
from django.apps import AppConfig


class AuthConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "Auth"

    def ready(self):
        """Called once when Django finishes loading. Register with Consul."""
        import threading

        def register():
            # Small delay so the server is fully up before we register
            import time
            time.sleep(3)
            from consul_register import register_with_consul
            register_with_consul(
                service_name="auth_service",
                service_port=8000,
                health_endpoint="/api/auth/health/",
            )

        # Run in background thread — don't block server startup
        t = threading.Thread(target=register, daemon=True)
        t.start()
