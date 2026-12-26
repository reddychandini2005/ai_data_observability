import pandas as pd
from pathlib import Path

file_path = (
    Path(__file__).resolve().parent
    / "data"
    / "raw"
    / "olist_order_payments_dataset.csv"
)

payments = pd.read_csv(file_path)

issues = payments[
    payments["payment_installments"].isna()
    | (payments["payment_installments"] < 1)
]

print("\n========== INVALID PAYMENT INSTALLMENTS ==========")
print(issues.to_string(index=False))

print("\nTotal affected records:", len(issues))

print("\nInstallment value distribution:")
print(payments["payment_installments"].value_counts().sort_index())