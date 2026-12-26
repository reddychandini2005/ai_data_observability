
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw")

customers = pd.read_csv(DATA_DIR / "olist_customers_dataset.csv")
orders = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv")
payments = pd.read_csv(DATA_DIR / "olist_order_payments_dataset.csv")

print("\n========== PRIMARY KEY CHECKS ==========")

print("Duplicate customer_id:",
      customers["customer_id"].duplicated().sum())

print("Duplicate order_id:",
      orders["order_id"].duplicated().sum())

print("Duplicate payment business key:",
      payments.duplicated(
          subset=["order_id", "payment_sequential"]
      ).sum())

print("\n========== CUSTOMER-ORDER RELATIONSHIP ==========")

order_customer_check = orders.merge(
    customers[["customer_id"]],
    on="customer_id",
    how="left",
    indicator=True
)

orphan_customers = (
    order_customer_check["_merge"] == "left_only"
).sum()

print("Orders with customer IDs not found in Customers:",
      orphan_customers)

print("\n========== ORDER-PAYMENT RELATIONSHIP ==========")

payment_order_check = payments.merge(
    orders[["order_id"]],
    on="order_id",
    how="left",
    indicator=True
)

orphan_orders = (
    payment_order_check["_merge"] == "left_only"
).sum()

print("Payments with order IDs not found in Orders:",
      orphan_orders)

print("\n========== BUSINESS ANALYSIS ==========")

orders_per_customer = orders.groupby(
    "customer_id"
)["order_id"].count()

payments_per_order = payments.groupby(
    "order_id"
)["payment_sequential"].count()

print("Customers who placed multiple orders:",
      (orders_per_customer > 1).sum())

print("Orders with multiple payment records:",
      (payments_per_order > 1).sum())

print("\nOrders by status:")
print(orders["order_status"].value_counts())

print("\nPayment methods:")
print(payments["payment_type"].value_counts())

print("\n========== RELATIONSHIP PROFILING COMPLETED ==========")

print("\n========== REPEAT CUSTOMER ANALYSIS ==========")

customer_orders = orders.merge(
    customers[["customer_id", "customer_unique_id"]],
    on="customer_id",
    how="left"
)

orders_per_real_customer = customer_orders.groupby(
    "customer_unique_id"
)["order_id"].nunique()

repeat_customers = (
    orders_per_real_customer > 1
).sum()

print("Unique real customers:",
      orders_per_real_customer.shape[0])

print("Customers with multiple orders:",
      repeat_customers)

print("Maximum orders by one customer:",
      orders_per_real_customer.max())
