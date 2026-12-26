import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from ingestion.lineage_report import generate_lineage_report
def test_lineage_report_filters_run_id_and_saves_csv(tmp_path, monkeypatch):

    sample_data = pd.DataFrame([
        {
            "run_id": "test-run-001",
            "dataset_name": "customers",
            "source_file": "customers.csv",
            "start_time": "2026-12-25 10:00:00",
            "end_time": "2026-12-25 10:00:10",
            "source_records": 100,
            "inserted_records": 2,
            "updated_records": 1,
            "loaded_records": 3,
            "deleted_records": 0,
            "status": "SUCCESS",
            "error_message": None,
            "duration_seconds": 10,
        }
    ])

    class FakeEngine:
        def connect(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    def fake_read_sql(query, connection, params):
        assert params == {"run_id": "test-run-001"}
        return sample_data

    monkeypatch.setattr(pd, "read_sql", fake_read_sql)
    monkeypatch.setattr(
        "ingestion.lineage_report.REPORT_DIR",
        tmp_path,
    )

    report = generate_lineage_report(
        db_engine=FakeEngine(),
        run_id="test-run-001",
    )

    assert len(report) == 1
    assert report.iloc[0]["inserted_records"] == 2
    assert report.iloc[0]["updated_records"] == 1
    assert report.iloc[0]["loaded_records"] == 3

    assert (tmp_path / "ingestion_lineage_report.csv").exists()