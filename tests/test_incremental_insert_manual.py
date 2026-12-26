
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from ingestion.incremental_loader import upsert_records


test_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host="127.0.0.1",
    port=5432,
    database="ai_data_observability_test",
)

test_engine = create_engine(test_url, pool_pre_ping=True)


def test_insert_customer():
    customer = pd.DataFrame([
        {
            "customer_id": "TEST_NEW_CUSTOMER_001",
            "customer_unique_id": "TEST_UNIQUE_001",
            "customer_zip_code_prefix": 12345,
            "customer_city": "test_city",
            "customer_state": "TS",
        }
    ])

    try:
        with test_engine.begin() as connection:
            inserted = upsert_records(
                connection,
                "customers",
                customer,
            )

            result = connection.execute(
                text("""
                    SELECT customer_city
                    FROM customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": "TEST_NEW_CUSTOMER_001"},
            ).scalar_one()

            assert inserted == 1
            assert result == "test_city"

            print("Inserted records:", inserted)
            print("Customer city:", result)

            raise RuntimeError("ROLLBACK_TEST")

    except RuntimeError as error:
        if str(error) != "ROLLBACK_TEST":
            raise

    print("Insertion verified; transaction rolled back successfully.")


if __name__ == "__main__":
    try:
        test_insert_customer()
    finally:
        test_engine.dispose()
