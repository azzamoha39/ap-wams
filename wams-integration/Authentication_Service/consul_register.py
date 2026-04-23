"""
consul_register.py
Registers this microservice with Consul on startup so other services
can discover it by name instead of hardcoded URLs.

Place this file in the Authentication_Service root folder.
It is called automatically from apps.py (AppConfig.ready).
"""

import os
import socket
import logging
import requests

logger = logging.getLogger(__name__)


def get_container_ip():
    """Get this container's IP address."""
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return "127.0.0.1"


def register_with_consul(
    service_name: str,
    service_port: int,
    health_endpoint: str = "/api/auth/health/",
):
    """
    Register this service with Consul.
    Called once when Django starts up.
    """
    consul_host = os.environ.get("CONSUL_HOST", "localhost")
    consul_port = os.environ.get("CONSUL_PORT", "8500")
    base_url = f"http://{consul_host}:{consul_port}"

    service_ip = get_container_ip()
    service_id = f"{service_name}-{service_ip}"

    payload = {
        "ID": service_id,
        "Name": service_name,
        "Address": service_ip,
        "Port": service_port,
        "Tags": ["django", "auth", "wams"],
        # Consul will call this URL every 10s to check if service is alive
        "Check": {
            "HTTP": f"http://{service_ip}:{service_port}{health_endpoint}",
            "Interval": "10s",
            "Timeout": "5s",
            "DeregisterCriticalServiceAfter": "30s",
        },
    }

    try:
        resp = requests.put(
            f"{base_url}/v1/agent/service/register",
            json=payload,
            timeout=5,
        )
        if resp.status_code == 200:
            logger.info(
                f"[Consul] Registered '{service_name}' "
                f"({service_ip}:{service_port}) ✓"
            )
        else:
            logger.warning(f"[Consul] Registration failed: {resp.status_code} {resp.text}")
    except requests.exceptions.RequestException as e:
        # Don't crash the service if Consul is unavailable
        logger.warning(f"[Consul] Could not register — Consul unreachable: {e}")
