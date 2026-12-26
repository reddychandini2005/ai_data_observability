
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent

payments = pd.read_csv(
    ROOT / "data" / "raw" / "olist_order_payments_dataset.csv"
)

orders = pd.read_csv(
    ROOT / "data" / "raw" / "olist_orders_dataset.csv"
)

affected_ids = [
    "744bade1fcf9ff3f31d860ace076d422",
    "1a57108394169c0b47d8f876acc9ba2d",
]

# Get every payment record for the affected orders
payment_context = payments[
    payments["order_id"].isin(affected_ids)
].sort_values(["order_id", "payment_sequential"])

# Add order status and timestamps
payment_context = payment_context.merge(
    orders[
        [
            "order_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
        ]
    ],
    on="order_id",
    how="left",
)

print("\n========== COMPLETE PAYMENT CONTEXT ==========")
print(payment_context.to_string(index=False))

print("\n========== ZERO-INSTALLMENT SUMMARY ==========")
print(
    payments.groupby("payment_type")["payment_installments"]
    .agg(
        total_records="count",
        zero_installments=lambda x: (x == 0).sum(),
        minimum_installments="min",
    )
)
