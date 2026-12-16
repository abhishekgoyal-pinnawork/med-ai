"""Unit tests for Celery worker tasks."""

from mediflow_worker.tasks import example_echo_task, health_check_task


def test_health_check_task() -> None:
    result = health_check_task()
    assert result == {"status": "ok", "service": "worker"}


def test_example_echo_task() -> None:
    result = example_echo_task("hello-mediflow")
    assert result == {"echo": "hello-mediflow"}
