from datetime import datetime, timedelta


class BillingHistoryManager:
    def __init__(self, db):
        self._db = db

    def get_recent_sales(self, days: int = 3):
        sql = """
            SELECT s.*, u.full_name as cashier_name
            FROM sales s
            LEFT JOIN users u ON s.cashier_id = u.id
            WHERE s.created_at >= datetime('now','localtime', '-' || ? || ' days')
            ORDER BY s.created_at DESC
        """
        sales = self._db.fetch_all(sql, (days,))
        for sale in sales:
            items = self._db.fetch_all(
                "SELECT * FROM sale_items WHERE sale_id = ?",
                (sale["id"],),
            )
            sale["items"] = items
        return sales

    def get_sale_by_id(self, sale_id: int):
        sale = self._db.fetch_one(
            """SELECT s.*, u.full_name as cashier_name
               FROM sales s
               LEFT JOIN users u ON s.cashier_id = u.id
               WHERE s.id = ?""",
            (sale_id,),
        )
        if sale:
            items = self._db.fetch_all(
                "SELECT * FROM sale_items WHERE sale_id = ?",
                (sale["id"],),
            )
            sale["items"] = items
        return sale

    def get_sale_by_invoice(self, invoice_number: str):
        sale = self._db.fetch_one(
            """SELECT s.*, u.full_name as cashier_name
               FROM sales s
               LEFT JOIN users u ON s.cashier_id = u.id
               WHERE s.invoice_number = ?""",
            (invoice_number,),
        )
        if sale:
            items = self._db.fetch_all(
                "SELECT * FROM sale_items WHERE sale_id = ?",
                (sale["id"],),
            )
            sale["items"] = items
        return sale

    def cleanup_old_sales(self, days: int = 3):
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        old = self._db.fetch_all(
            "SELECT id FROM sales WHERE created_at < ?", (cutoff,)
        )
        if old:
            ids = [str(r["id"]) for r in old]
            placeholders = ",".join("?" * len(ids))
            self._db.execute_query(
                f"DELETE FROM sale_items WHERE sale_id IN ({placeholders})",
                ids,
            )
            self._db.execute_query(
                f"DELETE FROM sales WHERE id IN ({placeholders})",
                ids,
            )
        return len(old)

    def get_recent_sales_count(self, days: int = 3):
        row = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM sales WHERE created_at >= datetime('now', '-' || ? || ' days')",
            (days,),
        )
        return row["count"] if row else 0

    def get_sales_by_customer(self, customer_id: int, limit: int = 50):
        sql = """
            SELECT s.*, u.full_name as cashier_name
            FROM sales s
            LEFT JOIN users u ON s.cashier_id = u.id
            WHERE s.customer_id = ?
            ORDER BY s.created_at DESC
            LIMIT ?
        """
        sales = self._db.fetch_all(sql, (customer_id, limit))
        for sale in sales:
            items = self._db.fetch_all(
                "SELECT * FROM sale_items WHERE sale_id = ?",
                (sale["id"],),
            )
            sale["items"] = items
        return sales
