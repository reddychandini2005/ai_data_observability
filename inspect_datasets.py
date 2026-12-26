
import pandas as pd
from pathlib import Path

# Project dataset location
DATA_DIR = Path("data/raw")

# Our three real-world datasets
datasets = {
    "Customers": "olist_customers_dataset.csv",
    "Orders": "olist_orders_dataset.csv",
    "Payments": "olist_order_payments_dataset.csv"
}

for dataset_name, filename in datasets.items():

    file_path = DATA_DIR / filename

    print("\n" + "=" * 60)
    print(f"DATASET: {dataset_name}")
    print("=" * 60)

    df = pd.read_csv(file_path)

    print(f"\nTotal records: {df.shape[0]}")
    print(f"Total columns: {df.shape[1]}")

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDuplicate records:")
    print(df.duplicated().sum())

    print("\nFirst 5 records:")
    print(df.head())
