
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

import ingestion.incremental_loader as incremental_loader

# Use modified test CSVs, not original Olist files.
incremental_loader.RAW_DATA_DIR = (
    PROJECT_ROOT / "data" / "test_changes"
)

test_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host="127.0.0.1",
    port=5432,
    database="ai_data_observability_test",
)

test_engine = create_engine(
    test_url,
    pool_pre_ping=True,
)

try:
    with test_engine.connect() as connection:
        database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        print(f"Connected database: {database}")

        if database != "ai_data_observability_test":
            raise RuntimeError("Incorrect test database!")

    print("Source directory:", incremental_loader.RAW_DATA_DIR)

    report = incremental_loader.run_incremental_ingestion(
        dry_run=False,
        db_engine=test_engine,
    )

    print("\nTest database live ingestion completed.")
    print(report.to_string(index=False))

finally:
    test_engine.dispose()
