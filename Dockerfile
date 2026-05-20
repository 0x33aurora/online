# syntax=docker/dockerfile:1
FROM python:3.11-slim

# -------------------------------------------------------
# Metadata
# -------------------------------------------------------
LABEL maintainer="online keeper"
LABEL description="online keeper"

# -------------------------------------------------------
# System deps tối thiểu
# -------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        git \
    && rm -rf /var/lib/apt/lists/*

# -------------------------------------------------------
# Working directory
# -------------------------------------------------------
WORKDIR /app

# -------------------------------------------------------
# Cài Python deps (cache layer riêng)
# -------------------------------------------------------
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# -------------------------------------------------------
# Copy source code
# -------------------------------------------------------
COPY selfbot.py main.py config.json ./

# -------------------------------------------------------
# Biến môi trường mặc định (override bằng docker-compose)
# -------------------------------------------------------
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# -------------------------------------------------------
# Entry point
# -------------------------------------------------------
CMD ["python", "main.py"]
