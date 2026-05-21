import csv
from datetime import datetime, timedelta


class ReportManager:
    def __init__(self, db):
        self._db = db

    def get_daily_sales(self, date: str = None):
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        row = self._db.fetch_one(
            """SELECT COUNT(*) as total_sales_count,
                      COALESCE(SUM(total_amount), 0) as total_revenue,
                      COALESCE(SUM(discount), 0) as total_discount,
                      COALESCE(SUM(tax_amount), 0) as total_tax,
                      COALESCE(SUM(total_amount - tax_amount), 0) as net_revenue,
                      COALESCE(SUM((SELECT SUM(quantity) FROM sale_items WHERE sale_id = sales.id)), 0) as items_sold
               FROM sales WHERE date(created_at) = ?""",
            (date,),
        )
        if row:
            row["date"] = date
        return row or {"date": date, "total_sales_count": 0, "total_revenue": 0,
                       "total_discount": 0, "total_tax": 0, "net_revenue": 0, "items_sold": 0}

    def get_sales_by_range(self, start_date: str, end_date: str):
        return self._db.fetch_all(
            """SELECT date(created_at) as date,
                      COUNT(*) as sales_count,
                      COALESCE(SUM(total_amount), 0) as revenue,
                      COALESCE(SUM(discount), 0) as discount,
                      COALESCE(SUM(tax_amount), 0) as tax
               FROM sales
               WHERE date(created_at) BETWEEN ? AND ?
               GROUP BY date(created_at)
               ORDER BY date""",
            (start_date, end_date),
        )

    def get_top_products(self, limit: int = 10, start_date: str = None, end_date: str = None):
        where = ""
        params = [limit]
        if start_date and end_date:
            where = " AND date(s.created_at) BETWEEN ? AND ?"
            params.append(start_date)
            params.append(end_date)
        return self._db.fetch_all(
            f"""SELECT p.name as product_name, c.name as category,
                       SUM(si.quantity) as total_quantity,
                       SUM(si.subtotal) as total_revenue
                FROM sale_items si
                JOIN products p ON si.product_id = p.id
                LEFT JOIN categories c ON p.category_id = c.id
                JOIN sales s ON si.sale_id = s.id
                WHERE 1=1 {where}
                GROUP BY si.product_id
                ORDER BY total_revenue DESC
                LIMIT ?""",
            params,
        )

    def get_sales_by_category(self, start_date: str = None, end_date: str = None):
        where = ""
        params = []
        if start_date and end_date:
            where = " AND date(s.created_at) BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        return self._db.fetch_all(
            f"""SELECT c.name as category_name,
                       COALESCE(SUM(si.subtotal), 0) as total_revenue,
                       COALESCE(SUM(si.quantity), 0) as quantity_sold,
                       COUNT(DISTINCT s.id) as sale_count
                FROM categories c
                JOIN products p ON p.category_id = c.id
                JOIN sale_items si ON si.product_id = p.id
                JOIN sales s ON s.id = si.sale_id
                WHERE 1=1 {where}
                GROUP BY c.id
                ORDER BY total_revenue DESC""",
            params,
        )

    def get_revenue_summary(self, start_date: str = None, end_date: str = None):
        where = ""
        params = []
        if start_date and end_date:
            where = " AND date(s.created_at) BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        row = self._db.fetch_one(
            f"""SELECT COALESCE(SUM(s.total_amount), 0) as total_revenue,
                       COALESCE(SUM((SELECT COALESCE(SUM(si.quantity * p.purchase_price), 0)
                                      FROM sale_items si
                                      JOIN products p ON si.product_id = p.id
                                      WHERE si.sale_id = s.id)), 0) as total_cost,
                       COALESCE(SUM(s.tax_amount), 0) as total_tax,
                       COALESCE(SUM(s.discount), 0) as total_discount
                FROM sales s WHERE 1=1 {where}""",
            params,
        )
        if row:
            row["gross_profit"] = row["total_revenue"] - row["total_cost"]
        return row or {"total_revenue": 0, "total_cost": 0, "gross_profit": 0, "total_tax": 0, "total_discount": 0}

    def get_hourly_sales(self, date: str = None):
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        return self._db.fetch_all(
            """SELECT CAST(strftime('%H', created_at) AS INTEGER) as hour,
                      COUNT(*) as sale_count,
                      COALESCE(SUM(total_amount), 0) as revenue
               FROM sales
               WHERE date(created_at) = ?
               GROUP BY hour
               ORDER BY hour""",
            (date,),
        )

    def get_cashier_performance(self, start_date: str, end_date: str):
        return self._db.fetch_all(
            """SELECT u.full_name as cashier_name,
                      COUNT(s.id) as sale_count,
                      COALESCE(SUM(s.total_amount), 0) as total_revenue
               FROM sales s
               JOIN users u ON s.cashier_id = u.id
               WHERE date(s.created_at) BETWEEN ? AND ?
               GROUP BY s.cashier_id
               ORDER BY total_revenue DESC""",
            (start_date, end_date),
        )

    def get_payment_methods_summary(self, start_date: str = None, end_date: str = None):
        where = ""
        params = []
        if start_date and end_date:
            where = " AND date(created_at) BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        return self._db.fetch_all(
            f"""SELECT payment_method,
                       COUNT(*) as count,
                       COALESCE(SUM(total_amount), 0) as total_amount
                FROM sales
                WHERE 1=1 {where}
                GROUP BY payment_method""",
            params,
        )

    def export_to_csv(self, data: list[dict], filepath: str) -> bool:
        try:
            if not data:
                return False
            with open(filepath, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
            return True
        except Exception:
            return False
