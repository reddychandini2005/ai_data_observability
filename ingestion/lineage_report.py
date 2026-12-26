
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from ingestion.db import engine


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_ROOT / "data" / "processed"


def generate_lineage_report(db_engine=None, run_id=None):

    db_engine = db_engine or engine

    query = """
        SELECT
            run_id,
            dataset_name,
            source_file,
            start_time,
            end_time,
            source_records,
            inserted_records,
            updated_records,
            loaded_records,
            deleted_records,
            status,
            error_message,
            duration_seconds
        FROM ingestion_audit
    """

    params = {}

    if run_id is not None:
        query += " WHERE run_id = :run_id"
        params["run_id"] = run_id

    query += """
        ORDER BY start_time DESC, dataset_name
    """

    with db_engine.connect() as connection:
        report = pd.read_sql(
            text(query),
            connection,
            params=params,
        )

    if report.empty:
        print("No ingestion audit records found.")
        return report

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "ingestion_lineage_report.csv"
    report.to_csv(report_path, index=False)

    print("\n========== DATA LINEAGE REPORT ==========")
    print(report.to_string(index=False))
    print(f"\nReport saved to: {report_path}")

    return report


if __name__ == "__main__":
    generate_lineage_report()
