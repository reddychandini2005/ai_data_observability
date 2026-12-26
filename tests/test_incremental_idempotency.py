import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.change_detector import detect_changes


def test_identical_source_and_target_are_idempotent():

    source_df = pd.DataFrame([
        {
            "customer_id": "C001",
            "customer_city": "hyderabad",
        },
        {
            "customer_id": "C002",
            "customer_city": "vijayawada",
        },
    ])

    target_df = source_df.copy(deep=True)

    result = detect_changes(
        source_df=source_df,
        target_df=target_df,
        business_keys=["customer_id"],
    )

    assert len(result["inserts"]) == 0
    assert len(result["updates"]) == 0
    assert len(result["unchanged"]) == 2
    assert len(result["deletes"]) == 0

    assert len(target_df) == 2