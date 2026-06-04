from datetime import datetime


class SupplierManager:
    def __init__(self, db):
        self._db = db

    # ── Supplier CRUD ──

    def _generate_supplier_code(self):
        row = self._db.fetch_one("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM suppliers")
        return f"SPL-{row['next_id']:05d}"

    def get_all_suppliers(self):
        sql = """SELECT s.*,
                        (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.is_active = 1) as product_count
                 FROM suppliers s ORDER BY s.name"""
        return self._db.fetch_all(sql)

    def get_supplier_by_id(self, supplier_id):
        return self._db.fetch_one(
            """SELECT s.*,
                      (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.is_active = 1) as product_count
               FROM suppliers s WHERE s.id = ?""",
            (supplier_id,),
        )

    def search_suppliers(self, query):
        return self._db.fetch_all(
            """SELECT s.*,
                      (SELECT COUNT(*) FROM products p WHERE p.supplier_id = s.id AND p.is_active = 1) as product_count
               FROM suppliers s
               WHERE s.name LIKE ? OR s.contact_person LIKE ? OR s.phone LIKE ? OR s.supplier_code LIKE ?
               ORDER BY s.name""",
            (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%"),
        )

    def add_supplier(self, name, contact_person="", phone="", email="", address="",
                     business_type="", gst_number="", notes="", opening_balance=0):
        if not name or not name.strip():
            raise ValueError("Supplier name is required")
        code = self._generate_supplier_code()
        sid = self._db.insert(
            """INSERT INTO suppliers (supplier_code, name, contact_person, phone, email, address,
               business_type, gst_number, notes, opening_balance)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (code, name.strip(), contact_person, phone, email, address,
             business_type, gst_number, notes, opening_balance),
        )
        if opening_balance != 0:
            bal = opening_balance
            self._db.insert(
                """INSERT INTO supplier_ledger (supplier_id, transaction_date, transaction_type,
                   description, debit, credit, running_balance, created_by)
                   VALUES (?, datetime('now','localtime'), 'opening_balance',
                   ?, ?, ?, ?, ?)""",
                (sid, "Opening balance", opening_balance if opening_balance > 0 else 0,
                 abs(opening_balance) if opening_balance < 0 else 0, bal, 1),
            )
            self._sync_supplier_summary(sid)
        return sid

    def update_supplier(self, supplier_id, **fields):
        allowed = {"name", "contact_person", "phone", "email", "address",
                   "business_type", "gst_number", "notes", "is_active"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        if "name" in updates and not updates["name"].strip():
            raise ValueError("Supplier name cannot be empty")
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [supplier_id]
        self._db.execute_query(
            f"UPDATE suppliers SET {set_clause}, updated_at = datetime('now','localtime') WHERE id = ?",
            values,
        )
        return True

    def delete_supplier(self, supplier_id):
        self._db.execute_query("DELETE FROM supplier_ledger WHERE supplier_id = ?", (supplier_id,))
        self._db.execute_query("DELETE FROM supplier_payment_recipients WHERE supplier_id = ?", (supplier_id,))
        self._db.execute_query("UPDATE products SET supplier_id = NULL WHERE supplier_id = ?", (supplier_id,))
        self._db.execute_query("DELETE FROM suppliers WHERE id = ?", (supplier_id,))

    def get_supplier_products(self, supplier_id):
        return self._db.fetch_all(
            "SELECT * FROM products WHERE supplier_id = ? AND is_active = 1 ORDER BY name",
            (supplier_id,),
        )

    def get_supplier_purchase_summary(self, supplier_id):
        row = self._db.fetch_one(
            """SELECT COUNT(*) as product_count,
                      COALESCE(SUM(purchase_price * quantity), 0) as total_stock_value
               FROM products WHERE supplier_id = ? AND is_active = 1""",
            (supplier_id,),
        )
        return row or {"product_count": 0, "total_stock_value": 0}

    def get_supplier_count(self):
        row = self._db.fetch_one("SELECT COUNT(*) as count FROM suppliers WHERE is_active = 1")
        return row["count"] if row else 0

    # ── Ledger Transactions ──

    def _sync_supplier_summary(self, supplier_id):
        rows = self._db.fetch_all(
            "SELECT debit, credit, transaction_type FROM supplier_ledger WHERE supplier_id = ?",
            (supplier_id,),
        )
        total_debit = sum(r["debit"] for r in rows)
        total_credit = sum(r["credit"] for r in rows)
        total_purchases = sum(r["debit"] for r in rows if r["transaction_type"] == "purchase_invoice")
        total_pay_recv = sum(r["credit"] for r in rows if r["transaction_type"] == "payment_received")
        total_pay_given = sum(r["credit"] for r in rows if r["transaction_type"] == "payment_given")
        balance = total_debit - total_credit
        outstanding = balance if balance > 0 else 0
        advance = abs(balance) if balance < 0 else 0
        last_txn = self._db.fetch_one(
            "SELECT MAX(transaction_date) as ld FROM supplier_ledger WHERE supplier_id = ? "
            "AND transaction_type != 'opening_balance'",
            (supplier_id,),
        )
        last_pay = self._db.fetch_one(
            "SELECT MAX(transaction_date) as ld FROM supplier_ledger WHERE supplier_id = ? "
            "AND transaction_type IN ('payment_received','payment_given')",
            (supplier_id,),
        )
        self._db.execute_query(
            """UPDATE suppliers SET total_purchases=?, total_payments_received=?,
               total_payments_given=?, outstanding_balance=?, advance_balance=?,
               last_transaction_date=?, last_payment_date=?, updated_at=datetime('now','localtime')
               WHERE id=?""",
            (total_purchases, total_pay_recv, total_pay_given,
             outstanding, advance,
             last_txn["ld"] if last_txn else None,
             last_pay["ld"] if last_pay else None,
             supplier_id),
        )

    def add_transaction(self, supplier_id, transaction_type, amount, reference_number="",
                        description="", recipient_id=None, transaction_date=None, user_id=1):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        supplier = self.get_supplier_by_id(supplier_id)
        if not supplier:
            raise ValueError("Supplier not found")

        last = self._db.fetch_one(
            "SELECT running_balance FROM supplier_ledger WHERE supplier_id = ? ORDER BY id DESC LIMIT 1",
            (supplier_id,),
        )
        current_balance = last["running_balance"] if last else supplier.get("opening_balance", 0)

        debit, credit = 0, 0
        if transaction_type in ("purchase_invoice", "debit_adjustment"):
            debit = amount
            new_balance = current_balance + amount
        else:
            credit = amount
            new_balance = current_balance - amount

        txn_date = transaction_date or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if transaction_date and len(transaction_date) <= 10:
            txn_date = transaction_date + " " + datetime.now().strftime("%H:%M:%S")

        tid = self._db.insert(
            """INSERT INTO supplier_ledger (supplier_id, transaction_date, transaction_type,
               reference_number, description, debit, credit, running_balance,
               recipient_id, created_by)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (supplier_id, txn_date, transaction_type, reference_number,
             description, debit, credit, new_balance, recipient_id, user_id),
        )
        self._sync_supplier_summary(supplier_id)
        return tid

    def get_ledger(self, supplier_id, days=None, transaction_type=None, date_from=None, date_to=None):
        sql = """SELECT tl.*, pr.name as recipient_name, pr.phone as recipient_phone,
                        pr.designation as recipient_designation
                 FROM supplier_ledger tl
                 LEFT JOIN supplier_payment_recipients pr ON tl.recipient_id = pr.id
                 WHERE tl.supplier_id = ?"""
        params = [supplier_id]

        if days:
            sql += f" AND tl.transaction_date >= datetime('now','localtime', '-{days} days')"
        if transaction_type:
            placeholders = ",".join("?" for _ in transaction_type)
            sql += f" AND tl.transaction_type IN ({placeholders})"
            params.extend(transaction_type)
        if date_from:
            sql += " AND tl.transaction_date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND tl.transaction_date <= ?"
            params.append(date_to + " 23:59:59")

        sql += " ORDER BY tl.transaction_date ASC, tl.id ASC"
        return self._db.fetch_all(sql, params)

    def get_ledger_by_id(self, txn_id):
        return self._db.fetch_one(
            """SELECT tl.*, s.name as supplier_name, s.supplier_code, s.address as supplier_address,
                      s.phone as supplier_phone, s.contact_person
               FROM supplier_ledger tl JOIN suppliers s ON tl.supplier_id = s.id
               WHERE tl.id = ?""",
            (txn_id,),
        )

    def get_ledger_by_invoice(self, reference_number):
        return self._db.fetch_all(
            """SELECT tl.*, s.name as supplier_name, s.supplier_code
               FROM supplier_ledger tl JOIN suppliers s ON tl.supplier_id = s.id
               WHERE tl.reference_number = ? ORDER BY tl.id DESC""",
            (reference_number,),
        )

    def delete_transaction(self, transaction_id):
        txn = self._db.fetch_one("SELECT * FROM supplier_ledger WHERE id = ?", (transaction_id,))
        if not txn:
            return False
        self._db.execute_query("DELETE FROM supplier_ledger WHERE id = ?", (transaction_id,))
        if txn["supplier_id"]:
            self._rebuild_running_balance(txn["supplier_id"])
            self._sync_supplier_summary(txn["supplier_id"])
        return True

    def _rebuild_running_balance(self, supplier_id):
        rows = self._db.fetch_all(
            "SELECT id, debit, credit FROM supplier_ledger WHERE supplier_id = ? ORDER BY id ASC",
            (supplier_id,),
        )
        bal = 0
        for r in rows:
            bal += r["debit"] - r["credit"]
            self._db.execute_query(
                "UPDATE supplier_ledger SET running_balance = ? WHERE id = ?",
                (bal, r["id"]),
            )

    # ── Payment Recipients ──

    def add_recipient(self, supplier_id, name, phone="", designation="",
                      cnic="", relationship="", remarks=""):
        if not name or not name.strip():
            raise ValueError("Recipient name is required")
        return self._db.insert(
            """INSERT INTO supplier_payment_recipients (supplier_id, name, phone, designation,
               cnic, relationship, remarks) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (supplier_id, name.strip(), phone, designation, cnic, relationship, remarks),
        )

    def update_recipient(self, recipient_id, **fields):
        allowed = {"name", "phone", "designation", "cnic", "relationship", "remarks"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [recipient_id]
        self._db.execute_query(f"UPDATE supplier_payment_recipients SET {set_clause} WHERE id = ?", values)
        return True

    def delete_recipient(self, recipient_id):
        self._db.execute_query("DELETE FROM supplier_payment_recipients WHERE id = ?", (recipient_id,))

    def get_recipient(self, recipient_id):
        return self._db.fetch_one("SELECT * FROM supplier_payment_recipients WHERE id = ?", (recipient_id,))

    def get_recipients(self, supplier_id):
        return self._db.fetch_all(
            "SELECT * FROM supplier_payment_recipients WHERE supplier_id = ? ORDER BY name",
            (supplier_id,),
        )

    def search_recipients(self, query):
        return self._db.fetch_all(
            """SELECT pr.*, s.name as supplier_name FROM supplier_payment_recipients pr
               JOIN suppliers s ON pr.supplier_id = s.id
               WHERE pr.name LIKE ? OR pr.phone LIKE ? OR pr.cnic LIKE ?
               ORDER BY pr.name""",
            (f"%{query}%", f"%{query}%", f"%{query}%"),
        )

    # ── Reports ──

    def get_account_statement(self, supplier_id, date_from=None, date_to=None):
        supplier = self.get_supplier_by_id(supplier_id)
        if not supplier:
            return None
        entries = self.get_ledger(supplier_id, date_from=date_from, date_to=date_to)
        total_debit = sum(e["debit"] for e in entries)
        total_credit = sum(e["credit"] for e in entries)
        closing_balance = entries[-1]["running_balance"] if entries else 0
        return {
            "supplier": supplier,
            "entries": entries,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "opening_balance": supplier["opening_balance"],
            "closing_balance": closing_balance,
        }

    def get_outstanding_report(self, min_amount=0):
        return self._db.fetch_all(
            "SELECT * FROM suppliers WHERE outstanding_balance > ? AND is_active = 1 ORDER BY outstanding_balance DESC",
            (min_amount,),
        )

    def get_advance_report(self, min_amount=0):
        return self._db.fetch_all(
            "SELECT * FROM suppliers WHERE advance_balance > ? AND is_active = 1 ORDER BY advance_balance DESC",
            (min_amount,),
        )

    def get_payment_history(self, date_from=None, date_to=None, supplier_id=None, recipient_id=None):
        sql = """SELECT tl.*, s.name as supplier_name, s.supplier_code,
                        pr.name as recipient_name, pr.phone as recipient_phone
                 FROM supplier_ledger tl
                 JOIN suppliers s ON tl.supplier_id = s.id
                 LEFT JOIN supplier_payment_recipients pr ON tl.recipient_id = pr.id
                 WHERE tl.transaction_type IN ('payment_received','payment_given')"""
        params = []
        if date_from:
            sql += " AND tl.transaction_date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND tl.transaction_date <= ?"
            params.append(date_to + " 23:59:59")
        if supplier_id:
            sql += " AND tl.supplier_id = ?"
            params.append(supplier_id)
        if recipient_id:
            sql += " AND tl.recipient_id = ?"
            params.append(recipient_id)
        sql += " ORDER BY tl.transaction_date DESC"
        return self._db.fetch_all(sql, params)

    def get_recipient_wise_report(self, date_from=None, date_to=None):
        sql = """SELECT pr.id, pr.name, pr.phone, pr.designation, pr.cnic,
                        s.name as supplier_name, COUNT(tl.id) as txn_count,
                        SUM(tl.credit) as total_received, SUM(tl.debit) as total_given
                 FROM supplier_payment_recipients pr
                 JOIN suppliers s ON pr.supplier_id = s.id
                 LEFT JOIN supplier_ledger tl ON tl.recipient_id = pr.id
                    AND tl.transaction_type IN ('payment_received','payment_given')"""
        params = []
        if date_from:
            sql += " AND tl.transaction_date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND tl.transaction_date <= ?"
            params.append(date_to + " 23:59:59")
        sql += " GROUP BY pr.id ORDER BY pr.name"
        return self._db.fetch_all(sql, params)

    def get_dashboard_stats(self, supplier_id):
        supplier = self.get_supplier_by_id(supplier_id)
        if not supplier:
            return None
        recent = self._db.fetch_all(
            "SELECT * FROM supplier_ledger WHERE supplier_id = ? ORDER BY id DESC LIMIT 5",
            (supplier_id,),
        )
        return {"supplier": supplier, "recent": recent}
