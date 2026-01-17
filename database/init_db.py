#!/usr/bin/env python3
"""
Database initialization and migration script.
Run this script to set up the database and apply migrations.
"""

import sqlite3
import os
from pathlib import Path

DATABASE_DIR = Path(__file__).parent
MIGRATIONS_DIR = DATABASE_DIR / "migrations"
SEEDS_DIR = DATABASE_DIR / "seeds"
DATABASE_PATH = DATABASE_DIR / "account.db"


def get_connection():
    """Create and return a database connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def run_migrations():
    """Run all migration files in order."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create migrations tracking table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS _migrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL UNIQUE,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Get already applied migrations
    cursor.execute("SELECT filename FROM _migrations")
    applied = {row[0] for row in cursor.fetchall()}
    
    # Get migration files
    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    
    for migration_file in migration_files:
        if migration_file.name not in applied:
            print(f"Applying migration: {migration_file.name}")
            sql = migration_file.read_text()
            cursor.executescript(sql)
            cursor.execute(
                "INSERT INTO _migrations (filename) VALUES (?)",
                (migration_file.name,)
            )
            conn.commit()
            print(f"  ✓ Applied successfully")
        else:
            print(f"Skipping migration (already applied): {migration_file.name}")
    
    conn.close()
    print("\nMigrations completed!")


def run_seeds():
    """Run all seed files to populate test data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get seed files
    seed_files = sorted(SEEDS_DIR.glob("*.sql"))
    
    for seed_file in seed_files:
        print(f"Running seed: {seed_file.name}")
        sql = seed_file.read_text()
        try:
            cursor.executescript(sql)
            conn.commit()
            print(f"  ✓ Seeded successfully")
        except sqlite3.IntegrityError as e:
            print(f"  ⚠ Skipped (data may already exist): {e}")
            conn.rollback()
    
    conn.close()
    print("\nSeeding completed!")


def reset_database():
    """Delete and recreate the database."""
    if DATABASE_PATH.exists():
        os.remove(DATABASE_PATH)
        print(f"Deleted existing database: {DATABASE_PATH}")
    
    run_migrations()
    run_seeds()
    print("\nDatabase reset completed!")


def show_accounts():
    """Display all accounts in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM account")
    rows = cursor.fetchall()
    
    print(f"\n{'='*60}")
    print(f"Total accounts: {len(rows)}")
    print(f"{'='*60}")
    
    for row in rows:
        print(f"\nID: {row['id']}")
        print(f"  Name: {row['account_name']}")
        print(f"  Username: @{row['username']}")
        print(f"  Email: {row['email_address']}")
        print(f"  Birthday: {row['birthday']}")
        print(f"  Bio: {row['bio'] or '(not set)'}")
        print(f"  Location: {row['location'] or '(not set)'}")
    
    conn.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python init_db.py <command>")
        print("\nCommands:")
        print("  migrate  - Run pending migrations")
        print("  seed     - Run seed files to populate test data")
        print("  reset    - Delete database and recreate from scratch")
        print("  show     - Show all accounts in database")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "migrate":
        run_migrations()
    elif command == "seed":
        run_seeds()
    elif command == "reset":
        reset_database()
    elif command == "show":
        show_accounts()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
