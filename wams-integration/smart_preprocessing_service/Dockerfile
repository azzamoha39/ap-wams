FROM python:3.11-slim

WORKDIR /app

# OpenCV and PyTorch need these
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install PyTorch (CPU version — no GPU needed for inference)
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

COPY . .

# Create models folder (drop your .pth file here)
RUN mkdir -p /app/ai_engine/models

CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8002"]
