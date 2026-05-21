from datetime import datetime


class ProductManager:
    def __init__(self, db):
        self._db = db

    def get_all_products(self, category_id=None, active_only=True):
        sql = """
            SELECT p.*, c.name as category_name, s.name as supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN suppliers s ON p.supplier_id = s.id
            WHERE 1=1
        """
        params = []
        if active_only:
            sql += " AND p.is_active = 1"
        if category_id:
            sql += " AND p.category_id = ?"
            params.append(category_id)
        sql += " ORDER BY p.name"
        return self._db.fetch_all(sql, params)

    def get_product_by_id(self, product_id: int):
        return self._db.fetch_one(
            """SELECT p.*, c.name as category_name, s.name as supplier_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               WHERE p.id = ?""",
            (product_id,),
        )

    def get_product_by_barcode(self, barcode: str):
        return self._db.fetch_one(
            """SELECT p.*, c.name as category_name, s.name as supplier_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               WHERE p.barcode = ?""",
            (barcode,),
        )

    def search_products(self, query: str, category_id=None):
        sql = """
            SELECT p.*, c.name as category_name, s.name as supplier_name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN suppliers s ON p.supplier_id = s.id
            WHERE (p.name LIKE ? OR p.barcode = ?) AND p.is_active = 1
        """
        params = [f"%{query}%", query]
        if category_id:
            sql += " AND p.category_id = ?"
            params.append(category_id)
        sql += " ORDER BY p.name"
        return self._db.fetch_all(sql, params)

    def add_product(self, name, category_id, selling_price, purchase_price=0,
                    quantity=0, min_stock=5, unit="pcs", barcode=None,
                    sku=None, supplier_id=None, description=None):
        if not name or not name.strip():
            raise ValueError("Product name is required")
        if selling_price <= 0:
            raise ValueError("Selling price must be greater than 0")
        if purchase_price < 0:
            raise ValueError("Purchase price cannot be negative")
        if quantity < 0:
            raise ValueError("Quantity cannot be negative")
        if barcode:
            existing = self._db.fetch_one(
                "SELECT id FROM products WHERE barcode = ?", (barcode,)
            )
            if existing:
                raise ValueError(f"Barcode '{barcode}' already exists")
        if sku:
            existing = self._db.fetch_one(
                "SELECT id FROM products WHERE sku = ?", (sku,)
            )
            if existing:
                raise ValueError(f"SKU '{sku}' already exists")

        product_id = self._db.insert(
            """INSERT INTO products (name, category_id, supplier_id, barcode, sku,
               purchase_price, selling_price, quantity, min_stock, unit, description)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name.strip(), category_id, supplier_id, barcode, sku,
             purchase_price, selling_price, quantity, min_stock, unit, description),
        )

        self._db.execute_query(
            """INSERT INTO stock_log (product_id, product_name, change_type,
               quantity_before, quantity_change, quantity_after, note)
               VALUES (?, ?, 'restock', 0, ?, ?, 'Initial stock')""",
            (product_id, name, quantity, quantity),
        )
        return product_id

    def update_product(self, product_id: int, **fields):
        allowed = {"name", "category_id", "supplier_id", "barcode", "sku",
                    "purchase_price", "selling_price", "quantity", "min_stock",
                    "unit", "description", "is_active"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        if "name" in updates and not updates["name"].strip():
            raise ValueError("Product name cannot be empty")
        if "selling_price" in updates and updates["selling_price"] <= 0:
            raise ValueError("Selling price must be greater than 0")

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [product_id]
        self._db.execute_query(
            f"UPDATE products SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            values,
        )
        return True

    def delete_product(self, product_id: int):
        self._db.execute_query(
            "UPDATE products SET is_active = 0, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (product_id,),
        )
        return True

    def update_stock(self, product_id: int, quantity_change: float,
                     change_type: str, note: str = "", user_id: int = None):
        product = self._db.fetch_one(
            "SELECT id, name, quantity FROM products WHERE id = ?",
            (product_id,),
        )
        if not product:
            raise ValueError("Product not found")

        current_qty = product["quantity"]
        new_qty = current_qty + quantity_change
        if new_qty < 0:
            raise ValueError(
                f"Insufficient stock. Available: {current_qty}, Requested change: {quantity_change}"
            )

        self._db.execute_query(
            "UPDATE products SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_qty, product_id),
        )
        self._db.execute_query(
            """INSERT INTO stock_log (product_id, product_name, change_type,
               quantity_before, quantity_change, quantity_after, note, user_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (product_id, product["name"], change_type,
             current_qty, quantity_change, new_qty, note, user_id),
        )
        return True

    def get_low_stock_products(self):
        return self._db.fetch_all(
            "SELECT * FROM products WHERE quantity <= min_stock AND is_active = 1 ORDER BY (quantity - min_stock) ASC"
        )

    def get_products_count(self):
        row = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM products WHERE is_active = 1"
        )
        return row["count"] if row else 0

    def get_products_count_by_category(self):
        return self._db.fetch_all(
            """SELECT c.name as category_name, COUNT(p.id) as count,
                      COALESCE(SUM(p.selling_price * p.quantity), 0) as total_value
               FROM categories c
               LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
               GROUP BY c.id
               ORDER BY c.name"""
        )
