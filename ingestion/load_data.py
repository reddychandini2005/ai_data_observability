
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from ingestion.db import engine
from ingestion.audit import (
    create_run_id,
    start_audit,
    finish_audit,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


DATASETS = {
    "customers": {
        "file": "olist_customers_dataset.csv",
        "table": "customers",
        "columns": [
            "customer_id",
            "customer_unique_id",
            "customer_zip_code_prefix",
            "customer_city",
            "customer_state",
        ],
    },
    "orders": {
        "file": "olist_orders_dataset.csv",
        "table": "orders",
        "columns": [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    },
    "payments": {
        "file": "olist_order_payments_dataset.csv",
        "table": "payments",
        "columns": [
            "order_id",
            "payment_sequential",
            "payment_type",
            "payment_installments",
            "payment_value",
        ],
    },
}


def get_database_count(connection, table_name):
    query = text(f'SELECT COUNT(*) FROM public."{table_name}"')
    return connection.execute(query).scalar_one()


def load_csv(dataset_name, filename):
    file_path = RAW_DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Source dataset not found: {file_path}"
        )

    dataframe = pd.read_csv(file_path)

    print(
        f"{dataset_name}: loaded "
        f"{len(dataframe)} source records."
    )

    return dataframe


def validate_source_schema(source_data):
    for dataset_name, dataframe in source_data.items():
        expected = DATASETS[dataset_name]["columns"]

        if list(dataframe.columns) != expected:
            raise ValueError(
                f"Unexpected columns in {dataset_name}. "
                f"Expected: {expected}. "
                f"Found: {list(dataframe.columns)}"
            )


def ingest_datasets():
    run_id = create_run_id()

    source_data = {}
    audit_records = {}
    ingestion_results = []

    print("=" * 55)
    print("DATA INGESTION STARTED")
    print(f"Run ID: {run_id}")
    print("=" * 55)

    try:
        # Start one audit record for each dataset.
        for dataset_name, config in DATASETS.items():
            audit_id, start_time = start_audit(
                run_id,
                dataset_name,
                config["file"],
            )

            audit_records[dataset_name] = {
                "audit_id": audit_id,
                "start_time": start_time,
            }

        # Read source datasets.
        for dataset_name, config in DATASETS.items():
            source_data[dataset_name] = load_csv(
                dataset_name,
                config["file"],
            )

        # Validate source schemas.
        validate_source_schema(source_data)

        source_counts = {
            name: len(dataframe)
            for name, dataframe in source_data.items()
        }

        # One transaction for all three datasets.
        with engine.begin() as connection:

            existing_counts = {
                name: get_database_count(
                    connection,
                    config["table"],
                )
                for name, config in DATASETS.items()
            }

            all_empty = all(
                count == 0
                for count in existing_counts.values()
            )

            all_matching = all(
                existing_counts[name] == source_counts[name]
                for name in DATASETS
            )

            if all_empty:
                # Insert in foreign-key dependency order.
                for dataset_name, config in DATASETS.items():
                    dataframe = source_data[dataset_name]

                    dataframe.to_sql(
                        name=config["table"],
                        con=connection,
                        schema="public",
                        if_exists="append",
                        index=False,
                        chunksize=5000,
                        method="multi",
                    )

                    database_count = get_database_count(
                        connection,
                        config["table"],
                    )

                    if database_count != len(dataframe):
                        raise RuntimeError(
                            f"Row-count mismatch for "
                            f"{dataset_name}."
                        )

                    ingestion_results.append({
                        "dataset": dataset_name,
                        "source_records": len(dataframe),
                        "loaded_records": database_count,
                        "status": "SUCCESS",
                    })

                final_status = "SUCCESS"

            elif all_matching:
                # Existing data matches the source.
                # Do not insert duplicates.
                for dataset_name, config in DATASETS.items():
                    ingestion_results.append({
                        "dataset": dataset_name,
                        "source_records": source_counts[dataset_name],
                        "loaded_records": existing_counts[dataset_name],
                        "status": "VERIFIED",
                    })

                final_status = "VERIFIED"

            else:
                raise RuntimeError(
                    "Database tables are partially populated "
                    "or their row counts do not match the source. "
                    "Automatic insertion stopped."
                )

        # Update audit records after transaction completion.
        for result in ingestion_results:
            dataset_name = result["dataset"]
            audit = audit_records[dataset_name]

            finish_audit(
                audit_id=audit["audit_id"],
                start_time=audit["start_time"],
                source_records=result["source_records"],
                loaded_records=result["loaded_records"],
                status=result["status"],
            )

        print("\n========== INGESTION SUMMARY ==========")

        for result in ingestion_results:
            print(
                f"{result['dataset']} | "
                f"Source: {result['source_records']} | "
                f"Database: {result['loaded_records']} | "
                f"Status: {result['status']}"
            )

        print(f"\nRun ID: {run_id}")
        print(f"Pipeline status: {final_status}")

    except Exception as error:

        # Record failures independently of the data transaction.
        for dataset_name, audit in audit_records.items():
            try:
                finish_audit(
                    audit_id=audit["audit_id"],
                    start_time=audit["start_time"],
                    source_records=(
                        len(source_data[dataset_name])
                        if dataset_name in source_data
                        else None
                    ),
                    loaded_records=0,
                    status="FAILED",
                    error_message=str(error),
                )
            except Exception as audit_error:
                print(
                    f"Could not update audit for "
                    f"{dataset_name}: {audit_error}"
                )

        print("\nINGESTION FAILED")
        print(f"Run ID: {run_id}")
        print(f"Error: {error}")

        raise


if __name__ == "__main__":
    ingest_datasets()
