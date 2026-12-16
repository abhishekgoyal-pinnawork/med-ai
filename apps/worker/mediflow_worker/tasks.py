"""Baseline Celery tasks for health verification and example execution."""

import structlog

from mediflow_worker.celery_app import celery_app

logger = structlog.get_logger(__name__)


@celery_app.task(name="mediflow.health.ping")
def health_check_task() -> dict[str, str]:
    """Return a simple health payload to verify worker execution."""
    logger.info("worker_health_ping")
    return {"status": "ok", "service": "worker"}


@celery_app.task(name="mediflow.example.echo")
def example_echo_task(message: str) -> dict[str, str]:
    """Example task echoing a non-PHI message."""
    logger.info("worker_example_echo", message_length=len(message))
    return {"echo": message}
