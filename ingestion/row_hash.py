
import hashlib
import json
from datetime import date, datetime

import pandas as pd


def normalize_value(value):
    """Normalize values consistently across CSV and PostgreSQL."""

    if pd.isna(value):
        return None

    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat(sep=" ")

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, str):
        value = value.strip()

        # Parse only strings that resemble timestamps.
        if len(value) >= 19 and value[4:5] == "-" and value[10:11] == " ":
            try:
                parsed = pd.Timestamp(value)
                return parsed.isoformat(sep=" ")
            except (ValueError, TypeError):
                pass

        return value

    return str(value)


def calculate_row_hash(row):
    """Generate a deterministic SHA-256 hash for one record."""

    normalized_row = {
        column: normalize_value(value)
        for column, value in row.items()
    }

    serialized_row = json.dumps(
        normalized_row,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        serialized_row.encode("utf-8")
    ).hexdigest()


def add_row_hash(dataframe):
    """Add a SHA-256 hash column to a dataset."""

    result = dataframe.copy()

    result["_row_hash"] = result.apply(
        calculate_row_hash,
        axis=1,
    )

    return result
