
from pathlib import Path

import pandas as pd

from ingestion.change_detector import detect_changes
from ingestion.database_reader import read_database_table


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "olist_customers_dataset.csv"
)


def main():
    print("\n========== CUSTOMER CHANGE DETECTION ==========")

    # Read source CSV.
    source_df = pd.read_csv(SOURCE_FILE)

    # Read existing PostgreSQL records.
    target_df = read_database_table("customers")

    print(f"Source records: {len(source_df)}")
    print(f"Database records: {len(target_df)}")

    # Compare using customer_id.
    changes = detect_changes(
        source_df=source_df,
        target_df=target_df,
        business_keys=["customer_id"],
    )

    print("\n========== CHANGE SUMMARY ==========")
    print(f"New records: {len(changes['inserts'])}")
    print(f"Modified records: {len(changes['updates'])}")
    print(f"Unchanged records: {len(changes['unchanged'])}")


if __name__ == "__main__":
    main()
