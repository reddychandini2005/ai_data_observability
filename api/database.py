from sqlalchemy import text

from ingestion.db import engine


def check_database_connection():

    with engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar()

    return {
        "database": database_name,
        "status": "connected",
    }