
import logging
from pathlib import Path

import pandas as pd

from quality_engine.rules import (
    DATASET_RULES,
    ALLOWED_ORDER_STATUSES,
    ALLOWED_PAYMENT_TYPES,
)
from quality_engine.issue_tracker import (
    track_payment_installment_issues,
    save_issue_report,
)

# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
LOG_DIR = PROJECT_ROOT / "logs"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    filename=LOG_DIR / "data_quality.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("data_observability")


# ============================================================
# DATA LOADING
# ============================================================

def load_dataset(dataset_name, filename):
    """Load a source CSV without modifying the original."""
    file_path = RAW_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    df = pd.read_csv(file_path)

    logger.info(
        "%s loaded successfully: %s rows, %s columns",
        dataset_name,
        len(df),
        len(df.columns),
    )

    return df


# ============================================================
# COMMON REPORT FUNCTION
# ============================================================

def add_result(
    results,
    dataset,
    rule_id,
    severity,
    failed,
    total,
    message,
):
    """Add a validation result to the report."""

    results.append({
        "dataset": dataset,
        "rule_id": rule_id,
        "severity": severity,
        "failed_records": int(failed),
        "total_records": int(total),
        "message": message,
    })


# ============================================================
# SCHEMA VALIDATION
# ============================================================

def validate_required_columns(df, dataset, rules, results):
    missing = set(rules["required_columns"]) - set(df.columns)

    add_result(
        results,
        dataset,
        "SCHEMA_001",
        "CRITICAL",
        len(missing),
        len(df),
        f"Missing required columns: {sorted(missing)}"
        if missing
        else "All required columns are present.",
    )


# ============================================================
# PRIMARY KEY VALIDATION
# ============================================================

def validate_primary_key(df, dataset, rules, results):
    key = rules["primary_key"]

    if not key or key not in df.columns:
        return

    failed = int(
        df[key].isna().sum()
        + df[key].duplicated().sum()
    )

    add_result(
        results,
        dataset,
        "KEY_001",
        "CRITICAL",
        failed,
        len(df),
        f"Null or duplicate values found in {key}."
        if failed
        else f"{key} is unique and contains no nulls.",
    )


# ============================================================
# NULL VALIDATION
# ============================================================

def validate_nulls(df, dataset, rules, results):
    for column in rules["required_columns"]:

        if column not in df.columns:
            continue

        if column in rules["allowed_null_columns"]:
            continue

        failed = int(df[column].isna().sum())

        add_result(
            results,
            dataset,
            f"NULL_{column.upper()}",
            "HIGH",
            failed,
            len(df),
            f"{failed} null values found in {column}."
            if failed
            else f"No null values found in {column}.",
        )


# ============================================================
# PAYMENT KEY AND INSTALLMENT VALIDATION
# ============================================================

def validate_payment_key(payments, results):

    # Composite payment business key
    key_columns = ["order_id", "payment_sequential"]

    if not all(column in payments.columns for column in key_columns):
        return

    failed_key = int(
        payments[key_columns].isna().any(axis=1).sum()
        + payments.duplicated(subset=key_columns).sum()
    )

    add_result(
        results,
        "payments",
        "KEY_002",
        "CRITICAL",
        failed_key,
        len(payments),
        "Null or duplicate payment business keys found."
        if failed_key
        else "Payment business key is unique.",
    )

    # Payment sequence must be at least 1
    failed_sequence = int(
        (
            (payments["payment_sequential"] < 1)
            | payments["payment_sequential"].isna()
        ).sum()
    )

    add_result(
        results,
        "payments",
        "BUSINESS_PAYMENT_SEQUENTIAL",
        "HIGH",
        failed_sequence,
        len(payments),
        "Invalid payment sequence values found."
        if failed_sequence
        else "All payment sequence values are valid.",
    )

    # Zero installments are warnings, not automatic rejection
    zero_installments = int(
        (payments["payment_installments"] == 0).sum()
    )

    invalid_installments = int(
        (
            (payments["payment_installments"] < 0)
            | payments["payment_installments"].isna()
        ).sum()
    )

    add_result(
        results,
        "payments",
        "BUSINESS_PAYMENT_INSTALLMENTS",
        "WARNING",
        zero_installments + invalid_installments,
        len(payments),
        (
            f"{zero_installments} zero-installment and "
            f"{invalid_installments} negative/null records "
            "require investigation."
        )
        if zero_installments or invalid_installments
        else "All installment values are positive.",
    )


# ============================================================
# OTHER BUSINESS VALIDATION
# ============================================================

def validate_business_rules(orders, payments, results):

    # Allowed order statuses
    if "order_status" in orders.columns:

        failed = int(
            (~orders["order_status"].isin(ALLOWED_ORDER_STATUSES)).sum()
        )

        add_result(
            results,
            "orders",
            "BUSINESS_001",
            "HIGH",
            failed,
            len(orders),
            "Invalid order statuses found."
            if failed
            else "All order statuses are recognized.",
        )

    # Allowed payment types
    if "payment_type" in payments.columns:

        failed = int(
            (~payments["payment_type"].isin(ALLOWED_PAYMENT_TYPES)).sum()
        )

        add_result(
            results,
            "payments",
            "BUSINESS_002",
            "HIGH",
            failed,
            len(payments),
            "Unrecognized payment types found."
            if failed
            else "All payment types are recognized.",
        )

    # Payment amount validation
    if "payment_value" in payments.columns:

        failed = int(
            (
                (payments["payment_value"] < 0)
                | payments["payment_value"].isna()
            ).sum()
        )

        add_result(
            results,
            "payments",
            "BUSINESS_003",
            "HIGH",
            failed,
            len(payments),
            "Negative or null payment values found."
            if failed
            else "Payment values are non-negative and non-null.",
        )


# ============================================================
# REFERENTIAL INTEGRITY
# ============================================================

def validate_referential_integrity(
    customers,
    orders,
    payments,
    results,
):

    # Orders.customer_id -> Customers.customer_id
    if (
        "customer_id" in customers.columns
        and "customer_id" in orders.columns
    ):

        failed = int(
            (~orders["customer_id"].isin(customers["customer_id"])).sum()
        )

        add_result(
            results,
            "orders",
            "RELATION_001",
            "CRITICAL",
            failed,
            len(orders),
            "Orders contain customer IDs missing from customers."
            if failed
            else "All order customer IDs exist in customers.",
        )

    # Payments.order_id -> Orders.order_id
    if (
        "order_id" in orders.columns
        and "order_id" in payments.columns
    ):

        failed = int(
            (~payments["order_id"].isin(orders["order_id"])).sum()
        )

        add_result(
            results,
            "payments",
            "RELATION_002",
            "CRITICAL",
            failed,
            len(payments),
            "Payments contain order IDs missing from orders."
            if failed
            else "All payment order IDs exist in orders.",
        )


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    logger.info("Data Quality Pipeline started")

    datasets = {
        "customers": load_dataset(
            "customers",
            "olist_customers_dataset.csv",
        ),

        "orders": load_dataset(
            "orders",
            "olist_orders_dataset.csv",
        ),

        "payments": load_dataset(
            "payments",
            "olist_order_payments_dataset.csv",
        ),
    }

    results = []

    # Run dataset-specific validations
    for dataset_name, df in datasets.items():

        rules = DATASET_RULES[dataset_name]

        validate_required_columns(
            df,
            dataset_name,
            rules,
            results,
        )

        missing_columns = (
            set(rules["required_columns"]) - set(df.columns)
        )

        if not missing_columns:

            validate_primary_key(
                df,
                dataset_name,
                rules,
                results,
            )

            validate_nulls(
                df,
                dataset_name,
                rules,
                results,
            )

    # Run cross-dataset and business validations
    orders = datasets["orders"]
    payments = datasets["payments"]
    customers = datasets["customers"]

    orders_ready = not (
        set(DATASET_RULES["orders"]["required_columns"])
        - set(orders.columns)
    )

    payments_ready = not (
        set(DATASET_RULES["payments"]["required_columns"])
        - set(payments.columns)
    )

    if orders_ready and payments_ready:

        validate_payment_key(payments, results)

        validate_business_rules(
            orders,
            payments,
            results,
        )

    if (
        "customer_id" in customers.columns
        and "customer_id" in orders.columns
        and "order_id" in orders.columns
        and "order_id" in payments.columns
    ):

        validate_referential_integrity(
            customers,
            orders,
            payments,
            results,
        )

    # Generate report
    report = pd.DataFrame(results)

    report_path = PROCESSED_DIR / "quality_report.csv"

    report.to_csv(
        report_path,
        index=False,
    )
    # Generate row-level payment issue report
    payment_issues = track_payment_installment_issues(
        datasets["payments"]
    )

    issue_report_path = PROCESSED_DIR / "quality_issues.csv"

    save_issue_report(
        payment_issues,
        issue_report_path,
    )

    logger.info("Data Quality Pipeline completed")

    print("\n========== DATA QUALITY REPORT ==========")

    print(report.to_string(index=False))

    print("\nReport saved to:")
    print(report_path)


# ============================================================
# EXECUTION ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
