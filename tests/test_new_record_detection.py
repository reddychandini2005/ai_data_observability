
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.change_detector import detect_changes


def test_new_customer_detection():
    source = pd.DataFrame([
        {
            "customer_id": "C001",
            "customer_unique_id": "U001",
            "customer_zip_code_prefix": 10001,
            "customer_city": "franca",
            "customer_state": "SP",
        },
        {
            "customer_id": "C002",
            "customer_unique_id": "U002",
            "customer_zip_code_prefix": 20002,
            "customer_city": "sao_paulo",
            "customer_state": "SP",
        },
    ])

    target = pd.DataFrame([
        {
            "customer_id": "C001",
            "customer_unique_id": "U001",
            "customer_zip_code_prefix": 10001,
            "customer_city": "franca",
            "customer_state": "SP",
        }
    ])

    result = detect_changes(
        source_df=source,
        target_df=target,
        business_keys=["customer_id"],
    )

    print("\n========== NEW RECORD DETECTION ==========")
    print("Inserts:", len(result["inserts"]))
    print("Updates:", len(result["updates"]))
    print("Unchanged:", len(result["unchanged"]))

    assert len(result["inserts"]) == 1
    assert len(result["updates"]) == 0
    assert len(result["unchanged"]) == 1

    assert (
        result["inserts"].iloc[0]["customer_id"] == "C002"
    )

    print("\nNew customer detection passed.")


if __name__ == "__main__":
    test_new_customer_detection()
