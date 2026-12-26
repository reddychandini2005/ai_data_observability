
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from ingestion.change_detector import detect_changes


def test_missing_target_record_detected_as_delete():

    source_df = pd.DataFrame([
        {"customer_id": "C001", "customer_city": "hyderabad"},
        {"customer_id": "C002", "customer_city": "vijayawada"},
    ])

    target_df = pd.DataFrame([
        {"customer_id": "C001", "customer_city": "hyderabad"},
        {"customer_id": "C002", "customer_city": "vijayawada"},
        {"customer_id": "C003", "customer_city": "vizag"},
    ])

    result = detect_changes(
        source_df,
        target_df,
        business_keys=["customer_id"],
    )

    assert len(result["inserts"]) == 0
    assert len(result["updates"]) == 0
    assert len(result["unchanged"]) == 2
    assert len(result["deletes"]) == 1

    assert result["deletes"].iloc[0]["customer_id"] == "C003"


def test_delete_detection_does_not_modify_target():

    source_df = pd.DataFrame([
        {"customer_id": "C001", "customer_city": "hyderabad"}
    ])

    target_df = pd.DataFrame([
        {"customer_id": "C001", "customer_city": "hyderabad"},
        {"customer_id": "C002", "customer_city": "vizag"},
    ])

    original_target_count = len(target_df)

    result = detect_changes(
        source_df,
        target_df,
        business_keys=["customer_id"],
    )

    assert len(result["deletes"]) == 1
    assert len(target_df) == original_target_count
