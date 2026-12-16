"""Celery application configured from shared platform settings."""

from celery import Celery

from mediflow.platform.config import get_settings
from mediflow.platform.logging import configure_logging

settings = get_settings()
configure_logging(log_level=settings.log_level, log_json=settings.log_json)

celery_app = Celery(
    "mediflow_worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["mediflow_worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
)
