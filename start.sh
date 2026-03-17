#!/bin/bash

# 启动FastAPI应用
echo "Starting FastAPI application..."
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &

# 启动Celery worker
echo "Starting Celery worker..."
celery -A app.celery.celery_app worker --loglevel=info &

# 等待所有进程
trap 'kill $(jobs -p)' EXIT
wait
