FROM python:3.12.13-slim

# Python environment configuration
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    caddy \
    curl \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .

RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Copy project files
COPY . .

# Create storage directories
RUN mkdir -p documents vectorstore

# Startup script permissions
RUN chmod +x /app/start.sh

ENV PORT=8080

EXPOSE 8080

CMD ["/bin/bash", "/app/start.sh"]
