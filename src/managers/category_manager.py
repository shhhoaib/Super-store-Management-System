class CategoryManager:
    def __init__(self, db):
        self._db = db

    def get_all_categories(self):
        return self._db.fetch_all(
            """SELECT c.*, (SELECT COUNT(*) FROM products p WHERE p.category_id = c.id AND p.is_active = 1) as product_count
               FROM categories c ORDER BY c.name"""
        )

    def get_category_by_id(self, category_id: int):
        return self._db.fetch_one(
            """SELECT c.*, (SELECT COUNT(*) FROM products p WHERE p.category_id = c.id AND p.is_active = 1) as product_count
               FROM categories c WHERE c.id = ?""",
            (category_id,),
        )

    def add_category(self, name: str, description: str = "", icon: str = "package"):
        if not name or not name.strip():
            raise ValueError("Category name is required")
        existing = self._db.fetch_one(
            "SELECT id FROM categories WHERE name = ?", (name.strip(),)
        )
        if existing:
            raise ValueError(f"Category '{name}' already exists")
        return self._db.insert(
            "INSERT INTO categories (name, description, icon) VALUES (?, ?, ?)",
            (name.strip(), description, icon),
        )

    def update_category(self, category_id: int, name: str = None,
                        description: str = None, icon: str = None):
        updates = {}
        if name is not None:
            if not name.strip():
                raise ValueError("Category name cannot be empty")
            updates["name"] = name.strip()
        if description is not None:
            updates["description"] = description
        if icon is not None:
            updates["icon"] = icon
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [category_id]
        self._db.execute_query(
            f"UPDATE categories SET {set_clause} WHERE id = ?", values
        )
        return True

    def delete_category(self, category_id: int):
        products = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM products WHERE category_id = ? AND is_active = 1",
            (category_id,),
        )
        if products and products["count"] > 0:
            raise ValueError(
                f"Cannot delete category: {products['count']} active products are using it"
            )
        self._db.execute_query(
            "DELETE FROM categories WHERE id = ?", (category_id,)
        )
        return True

    def get_products_in_category(self, category_id: int):
        return self._db.fetch_all(
            """SELECT p.*, c.name as category_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               WHERE p.category_id = ? AND p.is_active = 1
               ORDER BY p.name""",
            (category_id,),
        )

    def get_category_sales_summary(self, days: int = 30):
        return self._db.fetch_all(
            """SELECT c.name as category_name,
                      SUM(si.quantity) as total_quantity_sold,
                      SUM(si.subtotal) as total_revenue
               FROM categories c
               JOIN products p ON p.category_id = c.id
               JOIN sale_items si ON si.product_id = p.id
               JOIN sales s ON s.id = si.sale_id
               WHERE s.created_at >= datetime('now','localtime', '-' || ? || ' days')
               GROUP BY c.id
               ORDER BY total_revenue DESC""",
            (days,),
        )
