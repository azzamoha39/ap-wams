# WAMS Project — Traefik + Consul + RabbitMQ Integration Guide

## What Each Tool Does In Your Project

| Tool       | Role                                                                 |
|------------|----------------------------------------------------------------------|
| Traefik    | Single entry point — routes all traffic through port 80              |
| Consul     | Service registry — services register themselves so others find them  |
| RabbitMQ   | Message queue — services send events (login, upload) asynchronously  |

---

## STEP 1 — Install Docker Desktop

Download and install Docker Desktop for Windows:
https://www.docker.com/products/docker-desktop

After installing, open Docker Desktop and make sure it is running
(you will see the whale icon in the system tray).

Verify in terminal:
    docker --version
    docker compose version

---

## STEP 2 — Copy the New Files Into Your Project

Copy each file from this folder into your project:

    wams-integration/
    ├── docker-compose.yml                        → project root
    ├── requirements.txt                          → project root (REPLACE existing)
    │
    ├── Authentication_Service/
    │   ├── Dockerfile                            → Authentication_Service/
    │   ├── consul_register.py                   → Authentication_Service/
    │   ├── rabbitmq_publisher.py                → Authentication_Service/
    │   └── Auth/
    │       ├── apps.py                           → Authentication_Service/Auth/  (REPLACE)
    │       └── views.py                          → Authentication_Service/Auth/  (REPLACE)
    │
    ├── GalleryImage_Service/
    │   ├── Dockerfile                            → GalleryImage_Service/
    │   └── GalleryImage/
    │       ├── apps.py                           → GalleryImage_Service/GalleryImage/  (REPLACE)
    │       └── services.py                       → GalleryImage_Service/GalleryImage/  (REPLACE)
    │
    ├── smart_preprocessing_service/
    │   ├── Dockerfile                            → smart_preprocessing_service/
    │   └── ai_engine/
    │       └── apps.py                           → smart_preprocessing_service/ai_engine/  (REPLACE)
    │
    ├── Historique_Service/
    │   ├── Dockerfile                            → Historique_Service/
    │   └── Historique/
    │       ├── apps.py                           → Historique_Service/Historique/  (REPLACE)
    │       ├── rabbitmq_consumer.py             → Historique_Service/Historique/
    │       └── management/
    │           ├── __init__.py                   → Historique_Service/Historique/management/
    │           └── commands/
    │               ├── __init__.py               → Historique_Service/Historique/management/commands/
    │               └── start_consumer.py         → Historique_Service/Historique/management/commands/
    │
    └── frontend/
        ├── Dockerfile                            → frontend/
        └── api.js                                → frontend/src/  (REPLACE)

---

## STEP 3 — Build and Start Everything

Open a terminal in the project root folder
(where docker-compose.yml is located) and run:

    docker compose up --build

The first time will take 5-10 minutes to download images and build containers.
You will see logs from all services in the same terminal.

To run in the background (after first build):
    docker compose up -d

To stop everything:
    docker compose down

---

## STEP 4 — Verify Everything is Running

Open these URLs in your browser:

    http://localhost          → Your React frontend (same as before)
    http://localhost:8080     → Traefik dashboard (see all routes)
    http://localhost:8500     → Consul UI (see all registered services)
    http://localhost:15672    → RabbitMQ dashboard (user: admin / pass: admin)

---

## STEP 5 — Verify Services Registered in Consul

Open http://localhost:8500 → click "Services"

You should see:
  ✓ auth_service
  ✓ gallery_service
  ✓ ai_service
  ✓ historique_service

Green = healthy, Red = unhealthy (check logs with: docker compose logs <service_name>)

---

## STEP 6 — Verify Traefik Routes

Open http://localhost:8080 → click "HTTP" → "Routers"

You should see these routes:
  /api/auth     → auth_service
  /gallery      → gallery_service
  /api/analyze  → ai_service
  /api/history  → historique_service
  /             → frontend

---

## STEP 7 — Verify RabbitMQ is Receiving Events

1. Open your frontend at http://localhost and log in
2. Go to http://localhost:15672 (admin / admin)
3. Click "Queues" → "wams_events"
4. You should see message counts going up as you use the app

---

## How The Three Tools Work Together (Summary)

### Before (without these tools):
    Frontend → http://localhost:8000  (auth)
    Frontend → http://localhost:8001  (gallery)
    Gallery  → http://localhost:8003  (history) via HTTP directly

### After (with these tools):
    Frontend → http://localhost  (Traefik routes to the right service)
    Gallery  → Consul asks "where is historique_service?" → gets IP
    Gallery  → also publishes to RabbitMQ → Historique saves it even if HTTP fails

---

## Useful Docker Commands

View logs of one service:
    docker compose logs auth_service
    docker compose logs gallery_service -f    (follow in real time)

Restart one service:
    docker compose restart gallery_service

Rebuild one service after code change:
    docker compose up --build gallery_service

Open a shell inside a container:
    docker compose exec auth_service bash

---

## Troubleshooting

Problem: Port 80 is already in use
Solution: Stop IIS or any other web server, or change "80:80" to "8888:80"
          in docker-compose.yml and use http://localhost:8888

Problem: Services not showing in Consul
Solution: Wait 10-15 seconds after startup for health checks to pass

Problem: RabbitMQ connection refused
Solution: The services wait for RabbitMQ to be healthy before starting.
          If it still fails: docker compose restart auth_service

Problem: Frontend shows CORS error
Solution: Make sure you are using http://localhost (not http://localhost:5173)
          Traefik serves the frontend on port 80.
