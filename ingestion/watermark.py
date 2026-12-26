
from sqlalchemy import text

from ingestion.db import engine


def get_watermark(dataset_name):
    """Retrieve the saved watermark for a dataset."""

    query = text("""
        SELECT
            dataset_name,
            last_successful_run_id,
            last_source_records,
            last_processed_at,
            source_fingerprint,
            status
        FROM ingestion_watermarks
        WHERE dataset_name = :dataset_name
    """)

    with engine.connect() as connection:
        result = connection.execute(
            query,
            {"dataset_name": dataset_name}
        ).mappings().first()

    return dict(result) if result else None


def compare_fingerprint(dataset_name, current_fingerprint):
    """Compare current source fingerprint with saved fingerprint."""

    watermark = get_watermark(dataset_name)

    if watermark is None:
        return "INITIAL"

    previous_fingerprint = watermark["source_fingerprint"]

    if not previous_fingerprint:
        return "INITIAL"

    if previous_fingerprint == current_fingerprint:
        return "UNCHANGED"

    return "CHANGED"
