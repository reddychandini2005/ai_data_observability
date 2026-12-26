
from pathlib import Path

import pandas as pd

from ingestion.change_detector import detect_changes
from ingestion.database_reader import read_database_table


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "olist_order_payments_dataset.csv"
)


def main():
    print("\n========== PAYMENT CHANGE DETECTION ==========")

    source_df = pd.read_csv(SOURCE_FILE)

    target_df = read_database_table("payments")

    print(f"Source records: {len(source_df)}")
    print(f"Database records: {len(target_df)}")

    changes = detect_changes(
        source_df=source_df,
        target_df=target_df,
        business_keys=[
            "order_id",
            "payment_sequential",
        ],
    )

    print("\n========== CHANGE SUMMARY ==========")
    print(f"New records: {len(changes['inserts'])}")
    print(f"Modified records: {len(changes['updates'])}")
    print(f"Unchanged records: {len(changes['unchanged'])}")


if __name__ == "__main__":
    main()
