
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv

from ingestion.incremental_loader import upsert_records


load_dotenv()

test_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host="127.0.0.1",
    port=5432,
    database="ai_data_observability_test",
)

test_engine = create_engine(test_url)


def test_insert_and_update():
    try:
        with test_engine.begin() as connection:

            # Insert a test customer.
            customer = pd.DataFrame([{
                "customer_id": "TEST_CUSTOMER_001",
                "customer_unique_id": "TEST_UNIQUE_001",
                "customer_zip_code_prefix": 50000,
                "customer_city": "test_city",
                "customer_state": "TS",
            }])

            inserted = upsert_records(
                connection,
                "customers",
                customer,
            )

            assert inserted == 1

            # Verify insertion.
            city = connection.execute(
                text("""
                    SELECT customer_city
                    FROM customers
                    WHERE customer_id = 'TEST_CUSTOMER_001'
                """)
            ).scalar_one()

            assert city == "test_city"

            # Update the same customer.
            updated_customer = customer.copy()
            updated_customer.loc[0, "customer_city"] = "updated_city"

            updated = upsert_records(
                connection,
                "customers",
                updated_customer,
            )

            assert updated == 1

            # Verify update.
            city = connection.execute(
                text("""
                    SELECT customer_city
                    FROM customers
                    WHERE customer_id = 'TEST_CUSTOMER_001'
                """)
            ).scalar_one()

            assert city == "updated_city"

            # Force transaction rollback.
            raise RuntimeError("ROLLBACK_TEST")

    except RuntimeError as error:
        if str(error) != "ROLLBACK_TEST":
            raise


def test_runner():
    test_insert_and_update()
    print("INSERT and UPDATE test passed.")
    print("Test transaction rolled back.")


if __name__ == "__main__":
    try:
        test_runner()
    finally:
        test_engine.dispose()
