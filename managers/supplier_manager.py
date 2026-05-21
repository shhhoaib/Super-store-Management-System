class SupplierManager:
    def __init__(self, db):
        self._db = db

    def get_all_suppliers(self):
        return self._db.fetch_all(
            """SELECT s.*,
                      (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.is_active = 1) as product_count
               FROM suppliers s ORDER BY s.name"""
        )

    def get_supplier_by_id(self, supplier_id: int):
        return self._db.fetch_one(
            """SELECT s.*,
                      (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.is_active = 1) as product_count
               FROM suppliers s WHERE s.id = ?""",
            (supplier_id,),
        )

    def search_suppliers(self, query: str):
        return self._db.fetch_all(
            """SELECT s.*,
                      (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.is_active = 1) as product_count
               FROM suppliers s
               WHERE s.name LIKE ? OR s.contact_person LIKE ? OR s.phone LIKE ?
               ORDER BY s.name""",
            (f"%{query}%", f"%{query}%", f"%{query}%"),
        )

    def add_supplier(self, name, contact_person="", phone="", email="", address="", notes=""):
        if not name or not name.strip():
            raise ValueError("Supplier name is required")
        return self._db.insert(
            "INSERT INTO suppliers (name, contact_person, phone, email, address, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (name.strip(), contact_person, phone, email, address, notes),
        )

    def update_supplier(self, supplier_id: int, **fields):
        allowed = {"name", "contact_person", "phone", "email", "address", "notes"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        if "name" in updates and not updates["name"].strip():
            raise ValueError("Supplier name cannot be empty")
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [supplier_id]
        self._db.execute_query(
            f"UPDATE suppliers SET {set_clause} WHERE id = ?", values
        )
        return True

    def delete_supplier(self, supplier_id: int):
        self._db.execute_query(
            "UPDATE products SET supplier_id = NULL WHERE supplier_id = ?", (supplier_id,)
        )
        self._db.execute_query(
            "DELETE FROM suppliers WHERE id = ?", (supplier_id,)
        )
        return True

    def get_supplier_products(self, supplier_id: int):
        return self._db.fetch_all(
            "SELECT * FROM products WHERE supplier_id = ? AND is_active = 1 ORDER BY name",
            (supplier_id,),
        )

    def get_supplier_purchase_summary(self, supplier_id: int):
        row = self._db.fetch_one(
            """SELECT COUNT(*) as product_count,
                      COALESCE(SUM(purchase_price * quantity), 0) as total_stock_value
               FROM products WHERE supplier_id = ? AND is_active = 1""",
            (supplier_id,),
        )
        return row or {"product_count": 0, "total_stock_value": 0}
