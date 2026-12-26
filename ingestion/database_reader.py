
import pandas as pd
from sqlalchemy import text

from ingestion.db import engine


TABLE_CONFIG = {
    "customers": {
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


def read_database_table(dataset_name):
    """
    Read existing records from a configured PostgreSQL table.
    """

    if dataset_name not in TABLE_CONFIG:
        raise ValueError(
            f"Unsupported dataset: {dataset_name}"
        )

    config = TABLE_CONFIG[dataset_name]

    columns = ", ".join(
        f'"{column}"'
        for column in config["columns"]
    )

    query = text(
        f'SELECT {columns} FROM public."{config["table"]}"'
    )

    with engine.connect() as connection:
        dataframe = pd.read_sql(
            query,
            connection,
        )

    return dataframe
