
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def calculate_completeness(df, required_columns):
    """Percentage of populated values in required columns."""

    total_cells = len(df) * len(required_columns)

    if total_cells == 0:
        return 100.0

    populated_cells = df[required_columns].notna().sum().sum()

    return round((populated_cells / total_cells) * 100, 2)


def calculate_uniqueness(df, key_columns):
    """Percentage of records with unique business keys."""

    if df.empty:
        return 100.0

    duplicate_count = df.duplicated(subset=key_columns).sum()

    return round(
        ((len(df) - duplicate_count) / len(df)) * 100,
        2
    )


def calculate_validity(df, dataset_name):
    """Percentage of records passing defined business validity rules."""

    if df.empty:
        return 100.0

    if dataset_name == "customers":
        valid = (
            df["customer_id"].notna()
            & df["customer_unique_id"].notna()
            & df["customer_state"].notna()
        )

    elif dataset_name == "orders":
        valid = (
            df["order_id"].notna()
            & df["customer_id"].notna()
            & df["order_status"].isin([
                "delivered", "shipped", "canceled",
                "unavailable", "invoiced", "processing",
                "created", "approved"
            ])
        )

    elif dataset_name == "payments":
        valid = (
            df["order_id"].notna()
            & df["payment_sequential"].notna()
            & (df["payment_sequential"] >= 1)
            & df["payment_type"].isin([
                "credit_card", "boleto", "voucher",
                "debit_card", "not_defined"
            ])
            & df["payment_value"].notna()
            & (df["payment_value"] >= 0)
        )

    else:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    return round(valid.mean() * 100, 2)


def calculate_consistency(df, dataset_name, reference_df=None):
    """Percentage of records satisfying referential integrity."""

    if dataset_name == "customers":
        return None

    if reference_df is None or df.empty:
        return None

    if dataset_name == "orders":
        valid = df["customer_id"].isin(reference_df["customer_id"])

    elif dataset_name == "payments":
        valid = df["order_id"].isin(reference_df["order_id"])

    else:
        return None

    return round(valid.mean() * 100, 2)


def main():

    print("\n========== DATA QUALITY METRICS ==========")

    customers = pd.read_csv(RAW_DIR / "olist_customers_dataset.csv")
    orders = pd.read_csv(RAW_DIR / "olist_orders_dataset.csv")
    payments = pd.read_csv(RAW_DIR / "olist_order_payments_dataset.csv")

    datasets = {
        "customers": customers,
        "orders": orders,
        "payments": payments
    }

    required_columns = {
        "customers": [
            "customer_id",
            "customer_unique_id",
            "customer_zip_code_prefix",
            "customer_city",
            "customer_state"
        ],
        "orders": [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date"
        ],
        "payments": [
            "order_id",
            "payment_sequential",
            "payment_type",
            "payment_installments",
            "payment_value"
        ]
    }

    key_columns = {
        "customers": ["customer_id"],
        "orders": ["order_id"],
        "payments": ["order_id", "payment_sequential"]
    }

    results = []

    for name, df in datasets.items():

        completeness = calculate_completeness(
            df, required_columns[name]
        )

        uniqueness = calculate_uniqueness(
            df, key_columns[name]
        )

        validity = calculate_validity(df, name)

        if name == "orders":
            consistency = calculate_consistency(
                df, name, customers
            )

        elif name == "payments":
            consistency = calculate_consistency(
                df, name, orders
            )

        else:
            consistency = None

        results.append({
            "dataset": name,
            "total_records": len(df),
            "completeness_pct": completeness,
            "uniqueness_pct": uniqueness,
            "validity_pct": validity,
            "consistency_pct": consistency
        })

    metrics_df = pd.DataFrame(results)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    output_path = PROCESSED_DIR / "quality_metrics.csv"
    metrics_df.to_csv(output_path, index=False)

    print(metrics_df.to_string(index=False))

    print("\nMetrics report saved to:")
    print(output_path)


if __name__ == "__main__":
    main()
