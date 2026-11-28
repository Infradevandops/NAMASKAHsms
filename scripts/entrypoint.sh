#!/bin/bash
# Entrypoint script that sources .env and starts the application

# Ensure we're in the app directory
cd /root/vrenum || cd /app

# Copy .env to current directory if it exists elsewhere
if [ -f /root/.env ] && [ ! -f .env ]; then
  echo "Copying .env to app directory..."
  cp /root/.env .env
fi

# Source environment variables from .env if it exists
if [ -f .env ]; then
  echo "Loading environment from .env..."
  set -a
  source .env
  set +a
fi

# Verify critical variables are set
echo "Current JWT settings:"
echo "  JWT_EXPIRATION_MINUTES=${JWT_EXPIRATION_MINUTES:-15}"
echo "  JWT_SECRET_KEY=${JWT_SECRET_KEY:0:20}..."
echo ""

# Run migrations (skip if alembic not available)
if command -v alembic &> /dev/null; then
  echo "Running database migrations..."
  alembic upgrade head || echo "Warning: alembic migrations skipped"
else
  echo "Note: alembic not in PATH, skipping migrations"
fi

# Start the application
echo "Starting Gunicorn with ${WORKERS:-2} workers on ${PORT:-8000}..."
exec gunicorn main:app \
  -w ${WORKERS:-2} \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:${PORT:-8000} \
  --timeout 120 \
  --access-logfile - \
  --error-logfile -
