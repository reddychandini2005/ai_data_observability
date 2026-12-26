
from pathlib import Path

import pandas as pd

from ingestion.change_detector import detect_changes
from ingestion.database_reader import read_database_table


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_DIR = PROJECT_ROOT / "data" / "processed"

DATASETS = {
    "customers": {
        "file": "olist_customers_dataset.csv",
        "business_keys": ["customer_id"],
    },
    "orders": {
        "file": "olist_orders_dataset.csv",
        "business_keys": ["order_id"],
    },
    "payments": {
        "file": "olist_order_payments_dataset.csv",
        "business_keys": ["order_id", "payment_sequential"],
    },
}


def generate_dry_run_report():
    print("\n========== INCREMENTAL INGESTION DRY RUN ==========")

    overall_results = []

    for dataset_name, config in DATASETS.items():
        source_file = RAW_DATA_DIR / config["file"]

        source_df = pd.read_csv(source_file)
        target_df = read_database_table(dataset_name)

        changes = detect_changes(
            source_df=source_df,
            target_df=target_df,
            business_keys=config["business_keys"],
        )

        result = {
            "dataset": dataset_name,
            "source_records": len(source_df),
            "database_records": len(target_df),
            "inserts": len(changes["inserts"]),
            "updates": len(changes["updates"]),
            "unchanged": len(changes["unchanged"]),
        }

        overall_results.append(result)

        print(f"\nDataset: {dataset_name}")
        print(f"New records: {result['inserts']}")
        print(f"Modified records: {result['updates']}")
        print(f"Unchanged records: {result['unchanged']}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame(overall_results)
    report_path = REPORT_DIR / "incremental_dry_run_report.csv"

    report.to_csv(report_path, index=False)

    print("\n========== DRY RUN SUMMARY ==========")
    print(report.to_string(index=False))
    print(f"\nReport saved to: {report_path}")
    print("\nDRY RUN ONLY: No database records were modified.")


if __name__ == "__main__":
    generate_dry_run_report()
