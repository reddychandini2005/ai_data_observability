
from ingestion.row_hash import add_row_hash


def detect_changes(
    source_df,
    target_df,
    business_keys,
):
    """
    Compare source records with existing target records.

    Returns INSERT, UPDATE, UNCHANGED, and DELETE records.

    DELETE records are report-only.
    No database records are deleted.
    """

    source = add_row_hash(source_df)
    target = add_row_hash(target_df)

    # Validate business keys.
    if source.duplicated(subset=business_keys).any():
        raise ValueError(
            "Duplicate business keys found in source data."
        )

    if target.duplicated(subset=business_keys).any():
        raise ValueError(
            "Duplicate business keys found in target data."
        )

    # Compare source with target.
    comparison = source.merge(
        target[business_keys + ["_row_hash"]],
        on=business_keys,
        how="left",
        suffixes=("_source", "_target"),
        indicator=True,
    )

    inserts = comparison[
        comparison["_merge"] == "left_only"
    ]

    updates = comparison[
        (comparison["_merge"] == "both")
        & (
            comparison["_row_hash_source"]
            != comparison["_row_hash_target"]
        )
    ]

    unchanged = comparison[
        (comparison["_merge"] == "both")
        & (
            comparison["_row_hash_source"]
            == comparison["_row_hash_target"]
        )
    ]

    # Detect records present in target but missing from source.
    delete_comparison = target.merge(
        source[business_keys],
        on=business_keys,
        how="left",
        indicator=True,
    )

    deletes = delete_comparison[
        delete_comparison["_merge"] == "left_only"
    ]

    return {
        "inserts": inserts,
        "updates": updates,
        "unchanged": unchanged,
        "deletes": deletes,
    }
