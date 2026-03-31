"""
Database Initialization Script for Payments Service (Test/Dev Only)

This script prepares the PostgreSQL database for the payments service by:
1. Waiting for the database to be ready.
2. Executing the schema SQL to create tables, types, domains, triggers, and views.
3. Executing test data SQL to populate initial sample data.

Important:
- This is a test/dev script, not for production.
- It assumes Postgres connection parameters are provided via environment variables.
- Future production migrations should use proper migration tools like Alembic.
"""

import os
import time

from pathlib import Path

import psycopg2

# Database connection parameters from environment.
DB_URL = {
    "host": os.environ.get("POSTGRES_HOST", "db"),
    "port": int(os.environ.get("POSTGRES_PORT", 5432)),
    "user": os.environ.get("POSTGRES_USER", "myuser"),
    "password": os.environ.get("POSTGRES_PASSWORD", "mypass"),
    "dbname": os.environ.get("POSTGRES_DB", "mydb"),
}

# Define paths relative to the script directory.
BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_FILE = BASE_DIR / "sql" / "schema.sql"
TEST_DATA_FILE = BASE_DIR / "sql" / "test_data.sql"


def wait_for_database():
    """
    Wait until Postgres is ready to accept connections.
    """

    print(f"Connecting to {DB_URL['host']}:{DB_URL['port']}...")

    while True:
        try:
            connection = psycopg2.connect(**DB_URL)
            connection.close()
            print("--- Postgres is ready! ---")
            break

        except psycopg2.OperationalError:
            print("Waiting for Postgres...")
            time.sleep(1)


def run_sql_file(file_path: Path):
    """
    Execute SQL from a file.
    """

    if not file_path.exists():
        print(f"ERROR: File not found at {file_path}")
        return

    print(f"Applying: {file_path.name}...")

    try:
        with file_path.open("r", encoding="utf-8") as file:
            sql = file.read()

        with psycopg2.connect(**DB_URL) as connection:
            # Disable autocommit for data to ensure transactionality.
            connection.autocommit = True

            with connection.cursor() as cursor:
                cursor.execute(sql)

                # For debugging: how many lines are affected?
                if cursor.statusmessage:
                    print(f"Result: {cursor.statusmessage}")

        print(f"Successfully finished {file_path.name}")

    except Exception as error:
        print(f"CRITICAL ERROR while running {file_path.name}:")
        print(error)
        exit(1)


if __name__ == "__main__":
    wait_for_database()
    run_sql_file(SCHEMA_FILE)
    run_sql_file(TEST_DATA_FILE)
