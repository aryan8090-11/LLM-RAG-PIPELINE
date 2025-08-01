"""Celery application for background tasks."""

from celery import Celery
from app.config import get_settings

settings = get_settings()

# Create Celery instance
celery_app = Celery(
    "rag_pipeline",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks"]
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Periodic tasks
celery_app.conf.beat_schedule = {
    "cleanup-failed-documents": {
        "task": "app.tasks.cleanup_failed_documents",
        "schedule": 3600.0,  # Every hour
    },
    "update-vector-store-stats": {
        "task": "app.tasks.update_vector_store_stats",
        "schedule": 300.0,  # Every 5 minutes
    },
}

if __name__ == "__main__":
    celery_app.start()