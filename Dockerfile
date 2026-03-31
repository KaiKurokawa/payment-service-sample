# Use Python slim image for minimal footprint.
FROM python:3.12-slim

# Set working directory inside container.
WORKDIR /app

# Copy requirements first to leverage Docker cache.
COPY requirements.txt .

# Install system dependencies needed for psycopg2 and builds.
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    bash \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies.
RUN pip install --no-cache-dir -r requirements.txt

# Copy entire project into container.
COPY . .

# Expose FastAPI port.
EXPOSE 8000

# Default command to run FastAPI with auto-reload.
CMD ["uvicorn", "main:application", "--host", "0.0.0.0", "--port", "8000", "--reload"]
