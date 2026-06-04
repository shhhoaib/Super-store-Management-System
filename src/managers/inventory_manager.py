class InventoryManager:
    def __init__(self, db, product_manager):
        self._db = db
        self._product_manager = product_manager

    def get_stock_status(self):
        products = self._db.fetch_all(
            """SELECT p.id, p.name, p.barcode, p.quantity, p.min_stock,
                      p.unit, p.selling_price, p.purchase_price,
                      c.name as category_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               WHERE p.is_active = 1
               ORDER BY p.name"""
        )
        for p in products:
            if p["quantity"] == 0:
                p["status"] = "OUT"
            elif p["quantity"] <= p["min_stock"]:
                p["status"] = "LOW"
            else:
                p["status"] = "OK"
        return products

    def get_stock_summary(self):
        products = self._db.fetch_all(
            "SELECT quantity, min_stock, purchase_price, selling_price FROM products WHERE is_active = 1"
        )
        total = len(products)
        out = sum(1 for p in products if p["quantity"] == 0)
        low = sum(1 for p in products if 0 < p["quantity"] <= p["min_stock"])
        ok = total - out - low
        purchase_value = sum(p["quantity"] * p["purchase_price"] for p in products)
        retail_value = sum(p["quantity"] * p["selling_price"] for p in products)
        return {
            "total_products": total,
            "out_of_stock": out,
            "low_stock": low,
            "ok_stock": ok,
            "total_inventory_value": purchase_value,
            "total_retail_value": retail_value,
        }

    def add_stock(self, product_id: int, quantity: float, note: str = "", user_id: int = None):
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        return self._product_manager.update_stock(
            product_id, quantity, "restock", note, user_id
        )

    def adjust_stock(self, product_id: int, new_quantity: float, reason: str, user_id: int = None):
        product = self._product_manager.get_product_by_id(product_id)
        if not product:
            raise ValueError("Product not found")
        diff = new_quantity - product["quantity"]
        return self._product_manager.update_stock(
            product_id, diff, "adjustment", reason, user_id
        )

    def get_stock_log(self, product_id: int = None, days: int = 30, change_type: str = None):
        sql = """
            SELECT sl.*, p.name as product_name, u.full_name as user_name
            FROM stock_log sl
            LEFT JOIN products p ON sl.product_id = p.id
            LEFT JOIN users u ON sl.user_id = u.id
            WHERE sl.created_at >= datetime('now','localtime', '-' || ? || ' days')
        """
        params = [days]
        if product_id:
            sql += " AND sl.product_id = ?"
            params.append(product_id)
        if change_type:
            sql += " AND sl.change_type = ?"
            params.append(change_type)
        sql += " ORDER BY sl.created_at DESC"
        return self._db.fetch_all(sql, params)

    def bulk_price_update(self, category_id: int, percent_change: float, price_type: str = "selling"):
        if price_type not in ("selling", "purchase", "both"):
            raise ValueError("price_type must be 'selling', 'purchase', or 'both'")
        affected = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM products WHERE category_id = ? AND is_active = 1",
            (category_id,),
        )
        count = affected["count"] if affected else 0
        factor = 1 + percent_change / 100
        if price_type in ("selling", "both"):
            self._db.execute_query(
                "UPDATE products SET selling_price = ROUND(selling_price * ?, 2), updated_at = CURRENT_TIMESTAMP WHERE category_id = ? AND is_active = 1",
                (factor, category_id),
            )
        if price_type in ("purchase", "both"):
            self._db.execute_query(
                "UPDATE products SET purchase_price = ROUND(purchase_price * ?, 2), updated_at = CURRENT_TIMESTAMP WHERE category_id = ? AND is_active = 1",
                (factor, category_id),
            )
        return count

    def get_inventory_value_by_category(self):
        return self._db.fetch_all(
            """SELECT c.name as category_name,
                      COUNT(p.id) as product_count,
                      COALESCE(SUM(p.purchase_price * p.quantity), 0) as total_purchase_value,
                      COALESCE(SUM(p.selling_price * p.quantity), 0) as total_selling_value,
                      COALESCE(SUM((p.selling_price - p.purchase_price) * p.quantity), 0) as potential_profit
               FROM categories c
               LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
               GROUP BY c.id
               ORDER BY c.name"""
        )
