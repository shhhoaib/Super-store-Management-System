import sqlite3
import logging
from pathlib import Path
from utils.hash_utils import hash_password

logger = logging.getLogger("SuperStore.DB")


class DatabaseManager:
    def __init__(self, db_path: str = "superstore.db"):
        self._db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.row_factory = sqlite3.Row

    def initialize(self):
        schema_path = Path(__file__).parent / "schema.sql"
        if schema_path.exists():
            with open(schema_path, "r") as f:
                self.conn.executescript(f.read())
        self._migrate_schema()
        self._seed_defaults()

    def _migrate_schema(self):
        for col, col_def in [
            ("customer_id", "INTEGER REFERENCES customers(id)"),
            ("customer_name", "TEXT DEFAULT ''"),
            ("special_message", "TEXT DEFAULT ''"),
        ]:
            try:
                self.conn.execute(f"ALTER TABLE sales ADD COLUMN {col} {col_def}")
            except Exception:
                pass
        for col, col_def in [
            ("customer_code", "TEXT"),
        ]:
            try:
                self.conn.execute(f"ALTER TABLE customers ADD COLUMN {col} {col_def}")
            except Exception:
                pass
        for col, col_def in [
            ("supplier_code", "TEXT"),
            ("business_type", "TEXT DEFAULT ''"),
            ("gst_number", "TEXT DEFAULT ''"),
            ("opening_balance", "REAL DEFAULT 0"),
            ("total_purchases", "REAL DEFAULT 0"),
            ("total_payments_received", "REAL DEFAULT 0"),
            ("total_payments_given", "REAL DEFAULT 0"),
            ("outstanding_balance", "REAL DEFAULT 0"),
            ("advance_balance", "REAL DEFAULT 0"),
            ("last_transaction_date", "DATETIME"),
            ("last_payment_date", "DATETIME"),
        ]:
            try:
                self.conn.execute(f"ALTER TABLE suppliers ADD COLUMN {col} {col_def}")
            except Exception:
                pass

    def _seed_defaults(self):
        categories = [
            ("Trader", "General trader items", "store"),
            ("Grocery", "Grocery and food items", "shopping_cart"),
            ("Dairy", "Milk, cheese, yogurt and dairy products", "egg"),
            ("Beverages", "Soft drinks, juices, water", "coffee"),
            ("Household", "Cleaning and household supplies", "home"),
            ("Electronics", "Electronic gadgets and accessories", "monitor"),
        ]
        for name, desc, icon in categories:
            try:
                self.conn.execute(
                    "INSERT OR IGNORE INTO categories (name, description, icon) VALUES (?, ?, ?)",
                    (name, desc, icon),
                )
            except sqlite3.Error:
                pass
        admin_hash = hash_password("admin123")
        try:
            self.conn.execute(
                "INSERT OR IGNORE INTO users (username, password_hash, role, full_name) VALUES (?, ?, ?, ?)",
                ("admin", admin_hash, "admin", "System Admin"),
            )
        except sqlite3.Error:
            pass
        self.conn.commit()

    def execute_query(self, sql: str, params=()):
        try:
            cursor = self.conn.execute(sql, params)
            self.conn.commit()
            return cursor
        except sqlite3.Error as e:
            self.conn.rollback()
            logger.error(f"execute_query failed: {e} | SQL: {sql[:80]}")
            raise

    def fetch_one(self, sql: str, params=()):
        try:
            cursor = self.conn.execute(sql, params)
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except sqlite3.Error as e:
            logger.error(f"fetch_one failed: {e} | SQL: {sql[:80]}")
            raise

    def fetch_all(self, sql: str, params=()):
        try:
            cursor = self.conn.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        except sqlite3.Error as e:
            logger.error(f"fetch_all failed: {e} | SQL: {sql[:80]}")
            raise

    def insert(self, sql: str, params=()):
        try:
            cursor = self.conn.execute(sql, params)
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            self.conn.rollback()
            logger.error(f"insert failed: {e} | SQL: {sql[:80]}")
            raise

    def execute_many(self, sql: str, data: list):
        try:
            self.conn.executemany(sql, data)
            self.conn.commit()
        except sqlite3.Error as e:
            self.conn.rollback()
            logger.error(f"execute_many failed: {e}")
            raise

    def close(self):
        if self.conn:
            self.conn.close()

    def begin(self):
        self.conn.execute("BEGIN")

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def reset_all_data(self):
        import os
        self.conn.execute("PRAGMA foreign_keys=OFF")
        self.conn.execute("PRAGMA journal_mode=DELETE")
        self.conn.close()
        db_path = self._db_path
        if os.path.exists(db_path):
            os.remove(db_path)
        wal_path = db_path + "-wal"
        shm_path = db_path + "-shm"
        for p in [wal_path, shm_path]:
            if os.path.exists(p):
                os.remove(p)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.row_factory = sqlite3.Row
        self.initialize()
