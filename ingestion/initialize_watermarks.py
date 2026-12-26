
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from ingestion.db import engine
from ingestion.fingerprint import calculate_file_fingerprint


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASETS = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
}


def initialize_watermarks():

    print("\n========== WATERMARK INITIALIZATION ==========")

    updates = []

    with engine.begin() as connection:

        for dataset_name, filename in DATASETS.items():

            file_path = RAW_DATA_DIR / filename

            fingerprint = calculate_file_fingerprint(file_path)

            source_records = len(
                pd.read_csv(file_path)
            )

            database_records = connection.execute(
                text(
                    f'SELECT COUNT(*) FROM public."{dataset_name}"'
                )
            ).scalar_one()

            if source_records != database_records:
                raise RuntimeError(
                    f"Record count mismatch for {dataset_name}. "
                    f"Source: {source_records}, "
                    f"Database: {database_records}"
                )

            connection.execute(
                text("""
                    UPDATE ingestion_watermarks
                    SET
                        last_source_records = :source_records,
                        last_processed_at = :processed_at,
                        source_fingerprint = :fingerprint,
                        status = 'BASELINE'
                    WHERE dataset_name = :dataset_name
                """),
                {
                    "dataset_name": dataset_name,
                    "source_records": source_records,
                    "processed_at": datetime.now(timezone.utc).replace(tzinfo=None),
                    "fingerprint": fingerprint,
                }
            )

            updates.append({
                "dataset": dataset_name,
                "source_records": source_records,
                "fingerprint": fingerprint,
                "status": "BASELINE",
            })

    print("\n========== BASELINE SUMMARY ==========")

    for result in updates:
        print(
            f"{result['dataset']} | "
            f"Records: {result['source_records']} | "
            f"Status: {result['status']}"
        )

    print("\nWatermark baseline initialized successfully.")


if __name__ == "__main__":
    initialize_watermarks()
