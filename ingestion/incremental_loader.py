
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from ingestion.db import engine
from ingestion.audit import create_run_id, get_utc_time
from ingestion.change_detector import detect_changes
from ingestion.database_reader import TABLE_CONFIG
from ingestion.fingerprint import calculate_file_fingerprint
from ingestion.retry_handler import execute_with_retry


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASETS = {
    "customers": {
        "file": "olist_customers_dataset.csv",
        "business_keys": ["customer_id"],
    },
    "orders": {
        "file": "olist_orders_dataset.csv",
        "business_keys": ["order_id"],
    },
    "payments": {
        "file": "olist_order_payments_dataset.csv",
        "business_keys": ["order_id", "payment_sequential"],
    },
}


def load_source_data():
    source_data = {}

    for name, config in DATASETS.items():
        path = RAW_DATA_DIR / config["file"]

        if not path.exists():
            raise FileNotFoundError(f"Missing source file: {path}")

        dataframe = pd.read_csv(path)

        expected_columns = TABLE_CONFIG[name]["columns"]

        if list(dataframe.columns) != expected_columns:
            raise ValueError(f"Unexpected schema in {name}.")

        keys = config["business_keys"]

        if dataframe[keys].isna().any().any():
            raise ValueError(f"Null business key found in {name}.")

        if dataframe.duplicated(subset=keys).any():
            raise ValueError(f"Duplicate business key found in {name}.")

        source_data[name] = dataframe

    return source_data


def read_database_table_with_engine(connection, dataset_name):
    config = TABLE_CONFIG[dataset_name]

    columns = ", ".join(
        f'"{column}"' for column in config["columns"]
    )

    query = text(
        f'SELECT {columns} FROM public."{config["table"]}"'
    )

    return pd.read_sql(query, connection)


def prepare_changes(source_data, db_engine):
    changes_by_dataset = {}
    fingerprints = {}

    with db_engine.connect() as connection:
        for name, config in DATASETS.items():
            source = source_data[name]

            target = read_database_table_with_engine(
                connection,
                name,
            )

            expected_columns = TABLE_CONFIG[name]["columns"]

            if list(target.columns) != expected_columns:
                raise ValueError(
                    f"Unexpected database schema in {name}."
                )

            keys = config["business_keys"]

            if target[keys].isna().any().any():
                raise ValueError(
                    f"Null database business key found in {name}."
                )

            if target.duplicated(subset=keys).any():
                raise ValueError(
                    f"Duplicate database business key found in {name}."
                )

            changes_by_dataset[name] = detect_changes(
                source_df=source,
                target_df=target,
                business_keys=keys,
            )

            source_path = RAW_DATA_DIR / config["file"]

            fingerprints[name] = calculate_file_fingerprint(
                source_path
            )

    return changes_by_dataset, fingerprints


def clean_changed_records(dataframe, columns):
    helper_columns = [
        "_row_hash",
        "_row_hash_source",
        "_row_hash_target",
        "_merge",
    ]

    result = dataframe.drop(
        columns=helper_columns,
        errors="ignore",
    )

    result = result[columns].copy()

    result = result.astype(object).where(
        pd.notna(result),
        None,
    )

    return result


def upsert_records(connection, dataset_name, records):
    if records.empty:
        return 0

    config = TABLE_CONFIG[dataset_name]
    table = config["table"]
    columns = config["columns"]

    business_keys = DATASETS[dataset_name]["business_keys"]

    update_columns = [
        column for column in columns
        if column not in business_keys
    ]

    column_sql = ", ".join(
        f'"{column}"' for column in columns
    )

    value_sql = ", ".join(
        f":{column}" for column in columns
    )

    conflict_sql = ", ".join(
        f'"{key}"' for key in business_keys
    )

    update_sql = ", ".join(
        f'"{column}" = EXCLUDED."{column}"'
        for column in update_columns
    )

    query = text(f"""
        INSERT INTO public."{table}" ({column_sql})
        VALUES ({value_sql})
        ON CONFLICT ({conflict_sql})
        DO UPDATE SET {update_sql}
    """)

    rows = records.to_dict(orient="records")

    connection.execute(query, rows)

    return len(rows)


def update_watermark(
    connection,
    dataset_name,
    run_id,
    source_records,
    fingerprint,
):
    query = text("""
        UPDATE ingestion_watermarks
        SET
            last_successful_run_id = :run_id,
            last_source_records = :source_records,
            last_processed_at = :processed_at,
            source_fingerprint = :fingerprint,
            status = 'SUCCESS'
        WHERE dataset_name = :dataset_name
    """)

    result = connection.execute(
        query,
        {
            "dataset_name": dataset_name,
            "run_id": run_id,
            "source_records": source_records,
            "processed_at": get_utc_time(),
            "fingerprint": fingerprint,
        },
    )

    if result.rowcount != 1:
        raise RuntimeError(
            f"Watermark missing for {dataset_name}."
        )



def insert_audit_records(
    connection,
    run_id,
    source_data,
    audit_times,
    changes,
):
    query = text("""
        INSERT INTO ingestion_audit (
            run_id,
            dataset_name,
            source_file,
            start_time,
            end_time,
            source_records,
            loaded_records,
            inserted_records,
            updated_records,
            deleted_records,
            status,
            duration_seconds
        )
        VALUES (
            :run_id,
            :dataset_name,
            :source_file,
            :start_time,
            :end_time,
            :source_records,
            :loaded_records,
            :inserted_records,
            :updated_records,
            :deleted_records,
            :status,
            :duration
        )
    """)

    now = get_utc_time()

    for name, config in DATASETS.items():
        start_time = audit_times[name]
        duration = (now - start_time).total_seconds()

        inserted_count = len(changes[name]["inserts"])
        updated_count = len(changes[name]["updates"])
        deleted_count = len(changes[name]["deletes"])

        changed_count = inserted_count + updated_count

        connection.execute(
            query,
            {
                "run_id": run_id,
                "dataset_name": name,
                "source_file": config["file"],
                "start_time": start_time,
                "end_time": now,
                "source_records": len(source_data[name]),
                "loaded_records": changed_count,
                "inserted_records": inserted_count,
                "updated_records": updated_count,
                "deleted_records": deleted_count,
                "status": "SUCCESS",
                "duration": duration,
            },
        )


def record_failed_audits(
    db_engine,
    run_id,
    source_data,
    audit_times,
    error,
):
    query = text("""
        INSERT INTO ingestion_audit (
            run_id,
            dataset_name,
            source_file,
            start_time,
            end_time,
            source_records,
            loaded_records,
            deleted_records,
            status,
            error_message,
            duration_seconds
        )
        VALUES (
            :run_id,
            :dataset_name,
            :source_file,
            :start_time,
            :end_time,
            :source_records,
            0,
            0,
            'FAILED',
            :error_message,
            :duration
        )
    """)

    now = get_utc_time()

    try:
        with db_engine.begin() as connection:
            for name, config in DATASETS.items():
                start_time = audit_times.get(name, now)

                connection.execute(
                    query,
                    {
                        "run_id": run_id,
                        "dataset_name": name,
                        "source_file": config["file"],
                        "start_time": start_time,
                        "end_time": now,
                        "source_records": (
                            len(source_data[name])
                            if name in source_data else None
                        ),
                        "error_message": str(error)[:4000],
                        "duration": (
                            now - start_time
                        ).total_seconds(),
                    },
                )

    except Exception as audit_error:
        print(f"Failed to record failure audit: {audit_error}")


def execute_live_transaction(
    db_engine,
    run_id,
    source_data,
    changes,
    fingerprints,
    audit_times,
):
    with db_engine.begin() as connection:

        for name in DATASETS:
            result = changes[name]
            columns = TABLE_CONFIG[name]["columns"]

            inserts = clean_changed_records(
                result["inserts"],
                columns,
            )

            updates = clean_changed_records(
                result["updates"],
                columns,
            )

            changed = pd.concat(
                [inserts, updates],
                ignore_index=True,
            )

            upsert_records(connection, name, changed)

        # Verify every source business key exists in target.
        for name in DATASETS:
            table = TABLE_CONFIG[name]["table"]
            keys = DATASETS[name]["business_keys"]

            key_columns = ", ".join(
                f'"{key}"' for key in keys
            )

            query = text(
                f'SELECT {key_columns} '
                f'FROM public."{table}"'
            )

            target_keys = pd.read_sql(
                query,
                connection,
            )

            source_keys = source_data[name][keys]

            verification = source_keys.merge(
                target_keys,
                on=keys,
                how="left",
                indicator=True,
            )

            missing_count = (
                verification["_merge"] == "left_only"
            ).sum()

            if missing_count:
                raise RuntimeError(
                    f"Verification failed for {name}: "
                    f"{missing_count} source records missing."
                )

        # Watermarks and audit records share this transaction.
        for name in DATASETS:
            update_watermark(
                connection=connection,
                dataset_name=name,
                run_id=run_id,
                source_records=len(source_data[name]),
                fingerprint=fingerprints[name],
            )

        insert_audit_records(
            connection,
            run_id,
            source_data,
            audit_times,
            changes,
        )


def run_incremental_ingestion(dry_run=True, db_engine=None):
    db_engine = db_engine or engine

    run_id = create_run_id()

    audit_times = {
        name: get_utc_time()
        for name in DATASETS
    }

    source_data = {}

    print("\n========== INCREMENTAL INGESTION ==========")
    print(f"Run ID: {run_id}")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")

    try:
        source_data = load_source_data()

        changes, fingerprints = prepare_changes(
            source_data,
            db_engine,
        )

        summary = []

        for name in DATASETS:
            result = changes[name]

            summary.append({
                "dataset": name,
                "inserts": len(result["inserts"]),
                "updates": len(result["updates"]),
                "unchanged": len(result["unchanged"]),
                "deletes": len(result["deletes"]),
            })

        report = pd.DataFrame(summary)

        print("\n========== CHANGE SUMMARY ==========")
        print(report.to_string(index=False))

        if dry_run:
            print(
                "\nDRY RUN: No database records or watermarks modified."
            )
            return report

        # Retry the complete transaction, not individual SQL statements.
        execute_with_retry(
            lambda: execute_live_transaction(
                db_engine=db_engine,
                run_id=run_id,
                source_data=source_data,
                changes=changes,
                fingerprints=fingerprints,
                audit_times=audit_times,
            )
        )

        print("\nINCREMENTAL INGESTION SUCCESSFUL.")
        return report

    except Exception as error:
        record_failed_audits(
            db_engine,
            run_id,
            source_data,
            audit_times,
            error,
        )

        print("\nINCREMENTAL INGESTION FAILED.")
        print(f"Error: {error}")
        raise


if __name__ == "__main__":
    run_incremental_ingestion(dry_run=True)
