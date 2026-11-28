#!/bin/bash
# Entrypoint script that sources .env and starts the application

set -e

# Source environment variables from .env if it exists
if [ -f /root/.env ]; then
  echo "Loading environment from /root/.env..."
  export $(cat /root/.env | grep -v '^#' | xargs)
fi

# Also check for .env in app directory
if [ -f /app/.env ]; then
  echo "Loading environment from /app/.env..."
  export $(cat /app/.env | grep -v '^#' | xargs)
elif [ -f /root/vrenum/.env ]; then
  echo "Loading environment from /root/vrenum/.env..."
  export $(cat /root/vrenum/.env | grep -v '^#' | xargs)
fi

# Verify critical variables
echo "Current JWT settings:"
echo "  JWT_EXPIRATION_MINUTES=${JWT_EXPIRATION_MINUTES:-15}"
echo "  JWT_SECRET_KEY=${JWT_SECRET_KEY:0:20}..."
echo ""

# Run migrations
echo "Running database migrations..."
cd /root/vrenum || cd /app
alembic upgrade head

# Start the application
echo "Starting Gunicorn with ${WORKERS:-2} workers on ${PORT:-8000}..."
exec gunicorn main:app \
  -w ${WORKERS:-2} \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:${PORT:-8000} \
  --timeout 120 \
  --access-logfile - \
  --error-logfile -
