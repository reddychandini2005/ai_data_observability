
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from ingestion.incremental_loader import update_watermark
from ingestion.audit import create_run_id

test_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host="127.0.0.1",
    port=5432,
    database="ai_data_observability_test",
)

test_engine = create_engine(test_url, pool_pre_ping=True)


def test_watermark_rollback():
    dataset_name = "customers"

    with test_engine.connect() as connection:
        original = connection.execute(
            text("""
                SELECT last_successful_run_id,
                       last_source_records,
                       status,
                       source_fingerprint
                FROM ingestion_watermarks
                WHERE dataset_name = :name
            """),
            {"name": dataset_name},
        ).one()

    fake_run_id = create_run_id()

    try:
        with test_engine.begin() as connection:
            update_watermark(
                connection=connection,
                dataset_name=dataset_name,
                run_id=fake_run_id,
                source_records=123,
                fingerprint="f" * 64,
            )

            print("Temporary watermark update executed.")

            raise RuntimeError("SIMULATED_WATERMARK_FAILURE")

    except RuntimeError as error:
        if str(error) != "SIMULATED_WATERMARK_FAILURE":
            raise

        print("Simulated failure detected.")
        print("Watermark transaction rolled back.")

    with test_engine.connect() as connection:
        current = connection.execute(
            text("""
                SELECT last_successful_run_id,
                       last_source_records,
                       status,
                       source_fingerprint
                FROM ingestion_watermarks
                WHERE dataset_name = :name
            """),
            {"name": dataset_name},
        ).one()

    assert current == original

    print("Original watermark preserved:", current)
    print("\nWATERMARK ROLLBACK TEST PASSED.")


if __name__ == "__main__":
    try:
        test_watermark_rollback()
    finally:
        test_engine.dispose()
