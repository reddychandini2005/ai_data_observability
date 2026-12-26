import pytest
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from sqlalchemy.exc import OperationalError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ingestion import incremental_loader


def test_live_ingestion_retries_transaction_successfully(monkeypatch):
    attempts = {"count": 0}

    source_data = {
        name: pd.DataFrame()
        for name in incremental_loader.DATASETS
    }

    empty_changes = {
        "inserts": pd.DataFrame(),
        "updates": pd.DataFrame(),
        "unchanged": pd.DataFrame(),
        "deletes": pd.DataFrame(),
    }

    changes = {
        name: empty_changes
        for name in incremental_loader.DATASETS
    }

    fingerprints = {
        name: "a" * 64
        for name in incremental_loader.DATASETS
    }

    def fake_load_source_data():
        return source_data

    def fake_prepare_changes(data, db_engine):
        return changes, fingerprints

    def fake_transaction(**kwargs):
        attempts["count"] += 1

        if attempts["count"] == 1:
            raise OperationalError(
                "SELECT 1",
                {},
                Exception("Temporary database failure"),
            )

        return None

    monkeypatch.setattr(
        incremental_loader,
        "load_source_data",
        fake_load_source_data,
    )

    monkeypatch.setattr(
        incremental_loader,
        "prepare_changes",
        fake_prepare_changes,
    )

    monkeypatch.setattr(
        incremental_loader,
        "execute_live_transaction",
        fake_transaction,
    )

    with patch("ingestion.retry_handler.time.sleep"):
        report = incremental_loader.run_incremental_ingestion(
            dry_run=False,
            db_engine=object(),
        )

    assert attempts["count"] == 2
    assert len(report) == 3


def test_live_ingestion_does_not_retry_validation_errors(monkeypatch):
    attempts = {"count": 0}
    failure_audits = {"count": 0}

    source_data = {
        name: pd.DataFrame()
        for name in incremental_loader.DATASETS
    }

    empty_changes = {
        "inserts": pd.DataFrame(),
        "updates": pd.DataFrame(),
        "unchanged": pd.DataFrame(),
        "deletes": pd.DataFrame(),
    }

    changes = {
        name: empty_changes
        for name in incremental_loader.DATASETS
    }

    fingerprints = {
        name: "a" * 64
        for name in incremental_loader.DATASETS
    }

    monkeypatch.setattr(
        incremental_loader,
        "load_source_data",
        lambda: source_data,
    )

    monkeypatch.setattr(
        incremental_loader,
        "prepare_changes",
        lambda data, db_engine: (changes, fingerprints),
    )

    def fake_transaction(**kwargs):
        attempts["count"] += 1
        raise ValueError("Invalid data")

    def fake_failed_audits(*args, **kwargs):
        failure_audits["count"] += 1

    monkeypatch.setattr(
        incremental_loader,
        "execute_live_transaction",
        fake_transaction,
    )

    monkeypatch.setattr(
        incremental_loader,
        "record_failed_audits",
        fake_failed_audits,
    )

    with pytest.raises(ValueError):
        incremental_loader.run_incremental_ingestion(
            dry_run=False,
            db_engine=object(),
        )

    assert attempts["count"] == 1
    assert failure_audits["count"] == 1
