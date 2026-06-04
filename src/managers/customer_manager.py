class CustomerManager:
    def __init__(self, db):
        self._db = db

    def _generate_customer_code(self):
        row = self._db.fetch_one("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM customers")
        return f"CUS-{row['next_id']:05d}"

    def get_all_customers(self, premium_only=False):
        sql = "SELECT * FROM customers"
        params = []
        if premium_only:
            sql += " WHERE is_premium = 1"
        sql += " ORDER BY name"
        return self._db.fetch_all(sql, params)

    def get_customer_by_id(self, customer_id: int):
        return self._db.fetch_one(
            "SELECT * FROM customers WHERE id = ?", (customer_id,)
        )

    def get_customer_by_code(self, code: str):
        return self._db.fetch_one(
            "SELECT * FROM customers WHERE customer_code = ?", (code,)
        )

    def search_customers(self, query: str):
        return self._db.fetch_all(
            "SELECT * FROM customers WHERE name LIKE ? OR phone LIKE ? OR customer_code LIKE ? ORDER BY name",
            (f"%{query}%", f"%{query}%", f"%{query}%"),
        )

    def add_customer(self, name, phone="", email="", address="",
                     is_premium=False, discount_rate=0, notes=""):
        if not name or not name.strip():
            raise ValueError("Customer name is required")
        code = self._generate_customer_code()
        return self._db.insert(
            """INSERT INTO customers (customer_code, name, phone, email, address,
               is_premium, discount_rate, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (code, name.strip(), phone, email, address,
             1 if is_premium else 0, discount_rate, notes),
        )

    def update_customer(self, customer_id, **fields):
        allowed = {"name", "phone", "email", "address",
                   "is_premium", "discount_rate", "notes"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [customer_id]
        self._db.execute_query(
            f"UPDATE customers SET {set_clause} WHERE id = ?", values
        )
        return True

    def delete_customer(self, customer_id):
        self._db.execute_query(
            "DELETE FROM customers WHERE id = ?", (customer_id,)
        )

    def record_visit(self, customer_id, sale_amount):
        self._db.execute_query(
            """UPDATE customers SET
               total_spent = total_spent + ?,
               total_visits = total_visits + 1
               WHERE id = ?""",
            (sale_amount, customer_id),
        )

    def get_customers_count(self):
        row = self._db.fetch_one("SELECT COUNT(*) as count FROM customers")
        return row["count"] if row else 0

    def get_premium_count(self):
        row = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM customers WHERE is_premium = 1"
        )
        return row["count"] if row else 0
