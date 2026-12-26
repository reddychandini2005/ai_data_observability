
from pathlib import Path

from ingestion.fingerprint import calculate_file_fingerprint
from ingestion.watermark import compare_fingerprint


PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASETS = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
}


print("\n========== SOURCE CHANGE DETECTION ==========")

for dataset_name, filename in DATASETS.items():

    fingerprint = calculate_file_fingerprint(
        RAW_DATA_DIR / filename
    )

    status = compare_fingerprint(
        dataset_name,
        fingerprint
    )

    print(f"{dataset_name}: {status}")
