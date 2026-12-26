
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from ingestion.incremental_loader import (
    DATASETS,
    insert_audit_records,
    update_watermark,
    record_failed_audits,
)
from ingestion.audit import create_run_id, get_utc_time


test_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host="127.0.0.1",
    port=5432,
    database="ai_data_observability_test",
)

test_engine = create_engine(test_url, pool_pre_ping=True)


def test_failure_rollback():
    run_id = create_run_id()
    now = get_utc_time()

    audit_times = {
        name: now for name in DATASETS
    }

    source_data = {
        name: [] for name in DATASETS
    }

    try:
        with test_engine.begin() as connection:

            # Deliberately create a database change.
            connection.execute(
                text("""
                    UPDATE customers
                    SET customer_city = 'ROLLBACK_TEST_CITY'
                    WHERE customer_id = (
                        SELECT customer_id
                        FROM customers
                        LIMIT 1
                    )
                """)
            )

            print("Temporary database change executed.")

            # Simulate an ingestion failure.
            raise RuntimeError("SIMULATED_INGESTION_FAILURE")

    except RuntimeError as error:
        if str(error) != "SIMULATED_INGESTION_FAILURE":
            raise

        print("Simulated failure detected.")
        print("Transaction rolled back.")

        # Record failure outside the rolled-back transaction.
        record_failed_audits(
            test_engine,
            run_id,
            source_data,
            audit_times,
            error,
        )

    with test_engine.connect() as connection:

        city = connection.execute(
            text("""
                SELECT customer_city
                FROM customers
                LIMIT 1
            """)
        ).scalar_one()

        failed_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM ingestion_audit
                WHERE run_id = :run_id
                AND status = 'FAILED'
            """),
            {"run_id": run_id},
        ).scalar_one()

        print("Customer city after rollback:", city)
        print("Failure audit records:", failed_count)

        assert city != "ROLLBACK_TEST_CITY"
        assert failed_count == 3

    print("\nFAILURE ROLLBACK TEST PASSED.")


if __name__ == "__main__":
    try:
        test_failure_rollback()
    finally:
        test_engine.dispose()
