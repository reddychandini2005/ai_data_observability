
import pandas as pd

from quality_engine.metrics import (
    calculate_completeness,
    calculate_uniqueness,
    calculate_validity,
    calculate_consistency,
)


def test_completeness():
    df = pd.DataFrame({
        "customer_id": ["C1", "C2", None],
        "customer_state": ["SP", "RJ", "MG"]
    })

    score = calculate_completeness(
        df, ["customer_id", "customer_state"]
    )

    assert score == 83.33


def test_uniqueness():
    df = pd.DataFrame({
        "customer_id": ["C1", "C2", "C2"]
    })

    score = calculate_uniqueness(
        df, ["customer_id"]
    )

    assert score == 66.67


def test_validity():
    df = pd.DataFrame({
        "order_id": ["O1", "O2", "O3"],
        "customer_id": ["C1", "C2", "C3"],
        "order_status": ["delivered", "shipped", "invalid"]
    })

    score = calculate_validity(df, "orders")

    assert score == 66.67


def test_consistency():
    orders = pd.DataFrame({
        "customer_id": ["C1", "C2", "C4"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C1", "C2", "C3"]
    })

    score = calculate_consistency(
        orders, "orders", customers
    )

    assert score == 66.67


def test_customer_consistency_is_not_applicable():
    customers = pd.DataFrame({
        "customer_id": ["C1", "C2"]
    })

    score = calculate_consistency(
        customers, "customers"
    )

    assert score is None
