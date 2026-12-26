
from sqlalchemy import text

from ingestion.db import engine
from pathlib import Path
import pandas as pd


def get_ingestion_summary():

    query = text("""
        WITH run_summary AS (
            SELECT
                run_id,
                BOOL_AND(status IN ('SUCCESS', 'VERIFIED')) AS run_success
            FROM ingestion_audit
            GROUP BY run_id
        )

        SELECT
            (SELECT COUNT(*) FROM run_summary) AS total_runs,

            (SELECT COUNT(*)
             FROM run_summary
             WHERE run_success = TRUE) AS successful_runs,

            (SELECT COUNT(*)
             FROM run_summary
             WHERE run_success = FALSE) AS failed_runs,

            COUNT(*) FILTER (
                WHERE status IN ('SUCCESS', 'VERIFIED')
            ) AS successful_dataset_runs,

            COUNT(*) FILTER (
                WHERE status = 'FAILED'
            ) AS failed_dataset_runs,

            COALESCE(SUM(source_records), 0) AS total_source_records,

            COALESCE(SUM(loaded_records), 0) AS total_loaded_records,

            COALESCE(SUM(deleted_records), 0) AS total_deleted_records

        FROM ingestion_audit
    """)

    with engine.connect() as connection:
        result = connection.execute(query).mappings().one()

    summary = dict(result)

    total_runs = summary["total_runs"]

    summary["pipeline_success_rate"] = (
        round((summary["successful_runs"] / total_runs) * 100, 2)
        if total_runs > 0
        else 0
    )

    return summary


def get_recent_ingestion_runs(limit=10):

    query = text("""
        SELECT
            run_id,
            dataset_name,
            source_file,
            start_time,
            end_time,
            source_records,
            loaded_records,
            deleted_records,
            status,
            duration_seconds
        FROM ingestion_audit
        ORDER BY start_time DESC
        LIMIT :limit
    """)

    with engine.connect() as connection:
        result = connection.execute(
            query,
            {"limit": limit},
        ).mappings().all()

    return [dict(row) for row in result]


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def get_quality_metrics():
    file_path = PROCESSED_DIR / "quality_metrics.csv"

    if not file_path.exists():
        raise FileNotFoundError("Quality metrics report not found")

    df = pd.read_csv(file_path)
    df = df.astype(object).where(pd.notna(df), None)

    return df.to_dict(orient="records")


def get_quality_issues():
    file_path = PROCESSED_DIR / "quality_issues.csv"

    if not file_path.exists():
        raise FileNotFoundError("Quality issues report not found")

    df = pd.read_csv(file_path)
    df = df.astype(object).where(pd.notna(df), None)

    return df.to_dict(orient="records")

def get_current_record_counts():

    query = text("""
        SELECT
            (SELECT COUNT(*) FROM customers) AS customers,
            (SELECT COUNT(*) FROM orders) AS orders,
            (SELECT COUNT(*) FROM payments) AS payments
    """)

    with engine.connect() as connection:
        result = connection.execute(query).mappings().one()

    counts = dict(result)

    counts["total_records"] = sum(counts.values())

    return counts
