
import sys
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import pytest
from sqlalchemy.exc import OperationalError

from ingestion.retry_handler import execute_with_retry


def test_retry_success_after_transient_failure():
    attempts = {"count": 0}

    def operation():
        attempts["count"] += 1

        if attempts["count"] < 3:
            raise OperationalError(
                "SELECT 1",
                {},
                Exception("Temporary connection failure"),
            )

        return "SUCCESS"

    with patch("ingestion.retry_handler.time.sleep"):
        result = execute_with_retry(operation)

    assert result == "SUCCESS"
    assert attempts["count"] == 3


def test_retry_stops_after_maximum_attempts():
    attempts = {"count": 0}

    def operation():
        attempts["count"] += 1

        raise OperationalError(
            "SELECT 1",
            {},
            Exception("Database unavailable"),
        )

    with patch("ingestion.retry_handler.time.sleep"):
        with pytest.raises(OperationalError):
            execute_with_retry(operation)

    assert attempts["count"] == 3


def test_non_retryable_error_fails_immediately():
    attempts = {"count": 0}

    def operation():
        attempts["count"] += 1
        raise ValueError("Invalid data")

    with pytest.raises(ValueError):
        execute_with_retry(operation)

    assert attempts["count"] == 1
