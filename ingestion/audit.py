
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import text

from ingestion.db import engine


def get_utc_time():
    """Return current UTC time as a timezone-naive datetime."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


def start_audit(run_id, dataset_name, source_file):
    """Create an audit record before dataset ingestion starts."""

    start_time = get_utc_time()

    query = text("""
        INSERT INTO ingestion_audit (
            run_id,
            dataset_name,
            source_file,
            start_time,
            status
        )
        VALUES (
            :run_id,
            :dataset_name,
            :source_file,
            :start_time,
            'RUNNING'
        )
        RETURNING audit_id
    """)

    with engine.begin() as connection:
        audit_id = connection.execute(
            query,
            {
                "run_id": run_id,
                "dataset_name": dataset_name,
                "source_file": source_file,
                "start_time": start_time,
            }
        ).scalar_one()

    return audit_id, start_time


def finish_audit(
    audit_id,
    start_time,
    source_records,
    loaded_records,
    status,
    error_message=None,
):
    """Update an audit record after ingestion finishes."""

    end_time = get_utc_time()

    duration = (
        end_time - start_time
    ).total_seconds()

    query = text("""
        UPDATE ingestion_audit
        SET
            end_time = :end_time,
            source_records = :source_records,
            loaded_records = :loaded_records,
            status = :status,
            error_message = :error_message,
            duration_seconds = :duration
        WHERE audit_id = :audit_id
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {
                "audit_id": audit_id,
                "end_time": end_time,
                "source_records": source_records,
                "loaded_records": loaded_records,
                "status": status,
                "error_message": error_message,
                "duration": duration,
            }
        )

        if result.rowcount != 1:
            raise RuntimeError(
                f"Expected to update one audit record "
                f"for audit_id {audit_id}."
            )


def create_run_id():
    """Generate a unique ID for one ingestion execution."""

    return uuid4()
