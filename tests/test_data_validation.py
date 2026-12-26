
import pandas as pd

from quality_engine.validate_data import (
    validate_required_columns,
    validate_primary_key,
    validate_payment_key,
    validate_business_rules,
    validate_referential_integrity,
)

from quality_engine.rules import DATASET_RULES


def get_result(results, rule_id):
    return next(
        result for result in results
        if result["rule_id"] == rule_id
    )


def test_duplicate_customer_primary_key():
    df = pd.DataFrame({
        "customer_id": ["C1", "C2", "C2"]
    })

    results = []

    validate_primary_key(
        df,
        "customers",
        DATASET_RULES["customers"],
        results
    )

    result = get_result(results, "KEY_001")

    assert result["failed_records"] == 1
    assert result["severity"] == "CRITICAL"


def test_duplicate_order_primary_key():
    df = pd.DataFrame({
        "order_id": ["O1", "O2", "O2"]
    })

    results = []

    validate_primary_key(
        df,
        "orders",
        DATASET_RULES["orders"],
        results
    )

    result = get_result(results, "KEY_001")

    assert result["failed_records"] == 1


def test_missing_required_columns():
    df = pd.DataFrame({
        "customer_id": ["C1"],
        "customer_city": ["Bhimavaram"]
    })

    results = []

    validate_required_columns(
        df,
        "customers",
        DATASET_RULES["customers"],
        results
    )

    result = get_result(results, "SCHEMA_001")

    assert result["failed_records"] > 0


def test_duplicate_payment_business_key():
    payments = pd.DataFrame({
        "order_id": ["O1", "O1"],
        "payment_sequential": [1, 1],
        "payment_type": ["credit_card", "credit_card"],
        "payment_installments": [1, 1],
        "payment_value": [100.0, 100.0]
    })

    results = []

    validate_payment_key(payments, results)

    result = get_result(results, "KEY_002")

    assert result["failed_records"] == 1


def test_zero_installments_are_warning():
    payments = pd.DataFrame({
        "order_id": ["O1"],
        "payment_sequential": [1],
        "payment_type": ["credit_card"],
        "payment_installments": [0],
        "payment_value": [100.0]
    })

    results = []

    validate_payment_key(payments, results)

    result = get_result(
        results, "BUSINESS_PAYMENT_INSTALLMENTS"
    )

    assert result["failed_records"] == 1
    assert result["severity"] == "WARNING"


def test_invalid_order_status():
    orders = pd.DataFrame({
        "order_id": ["O1"],
        "order_status": ["invalid_status"]
    })

    payments = pd.DataFrame({
        "order_id": ["O1"],
        "payment_sequential": [1],
        "payment_type": ["credit_card"],
        "payment_installments": [1],
        "payment_value": [100.0]
    })

    results = []

    validate_business_rules(orders, payments, results)

    result = get_result(results, "BUSINESS_001")

    assert result["failed_records"] == 1


def test_negative_payment_value():
    orders = pd.DataFrame({
        "order_id": ["O1"],
        "order_status": ["delivered"]
    })

    payments = pd.DataFrame({
        "order_id": ["O1"],
        "payment_sequential": [1],
        "payment_type": ["credit_card"],
        "payment_installments": [1],
        "payment_value": [-100.0]
    })

    results = []

    validate_business_rules(orders, payments, results)

    result = get_result(results, "BUSINESS_003")

    assert result["failed_records"] == 1


def test_broken_customer_order_relationship():
    customers = pd.DataFrame({
        "customer_id": ["C1"]
    })

    orders = pd.DataFrame({
        "order_id": ["O1"],
        "customer_id": ["C999"]
    })

    payments = pd.DataFrame({
        "order_id": ["O1"]
    })

    results = []

    validate_referential_integrity(
        customers, orders, payments, results
    )

    result = get_result(results, "RELATION_001")

    assert result["failed_records"] == 1


def test_broken_order_payment_relationship():
    customers = pd.DataFrame({
        "customer_id": ["C1"]
    })

    orders = pd.DataFrame({
        "order_id": ["O1"],
        "customer_id": ["C1"]
    })

    payments = pd.DataFrame({
        "order_id": ["O999"]
    })

    results = []

    validate_referential_integrity(
        customers, orders, payments, results
    )

    result = get_result(results, "RELATION_002")

    assert result["failed_records"] == 1
