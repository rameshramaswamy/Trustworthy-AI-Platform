# Stage 1: Builder
FROM python:3.9-slim as builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: Runtime
FROM python:3.9-slim

WORKDIR /app

# Install system runtime deps (e.g. libpq for postgres)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed python packages from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy Source Code
COPY src/ ./src/
COPY config/ ./config/

# Set Python Path
ENV PYTHONPATH="${PYTHONPATH}:/app"

# Default Command (Keep container alive or run worker)
CMD ["python", "-m", "aegis_core.testbed_phase1"]