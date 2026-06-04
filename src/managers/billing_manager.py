from datetime import datetime


class BillingManager:
    def __init__(self, db, product_manager):
        self._db = db
        self._product_manager = product_manager
        self._cart = []
        self._discount = 0.0
        self._discount_percent = 0.0
        self._tax_rate = 0.0
        self._customer_id = None
        self._customer_name = ""
        self._customer_discount = 0.0
        self._special_message = ""
        self._editing_invoice = None

    def add_to_cart(self, product_id: int, quantity: float = 1.0):
        product = self._product_manager.get_product_by_id(product_id)
        if not product:
            raise ValueError("Product not found")
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if product["quantity"] < quantity:
            raise ValueError(
                f"Insufficient stock. Available: {product['quantity']}, Requested: {quantity}"
            )
        for item in self._cart:
            if item["product_id"] == product_id:
                new_qty = item["quantity"] + quantity
                if new_qty > product["quantity"]:
                    raise ValueError(
                        f"Insufficient stock. Available: {product['quantity']}, In cart: {item['quantity']}"
                    )
                item["quantity"] = new_qty
                item["subtotal"] = new_qty * item["unit_price"]
                return
        self._cart.append({
            "product_id": product_id,
            "name": product["name"],
            "barcode": product.get("barcode", ""),
            "quantity": quantity,
            "unit_price": product["selling_price"],
            "subtotal": quantity * product["selling_price"],
            "max_stock": product.get("quantity", 0),
            "unit": product.get("unit", "pcs"),
        })

    def remove_from_cart(self, product_id: int):
        self._cart = [item for item in self._cart if item["product_id"] != product_id]

    def update_cart_quantity(self, product_id: int, quantity: float):
        if quantity <= 0:
            self.remove_from_cart(product_id)
            return
        product = self._product_manager.get_product_by_id(product_id)
        if not product:
            raise ValueError("Product not found")
        if product["quantity"] < quantity:
            raise ValueError(
                f"Insufficient stock. Available: {product['quantity']}"
            )
        for item in self._cart:
            if item["product_id"] == product_id:
                item["quantity"] = quantity
                item["subtotal"] = quantity * item["unit_price"]
                return

    def get_cart(self):
        return list(self._cart)

    def get_cart_count(self):
        return len(self._cart)

    def get_subtotal(self):
        return sum(item["subtotal"] for item in self._cart)

    def get_discount_amount(self):
        if self._discount_percent > 0:
            return self.get_subtotal() * (self._discount_percent / 100)
        return self._discount

    def get_tax_amount(self):
        taxable = self.get_subtotal() - self.get_discount_amount()
        return taxable * self._tax_rate

    def get_total(self):
        return self.get_subtotal() - self.get_discount_amount() + self.get_tax_amount()

    def clear_cart(self):
        self._cart.clear()
        self._discount = 0.0
        self._discount_percent = 0.0
        self._tax_rate = 0.0
        self._customer_id = None
        self._customer_name = ""
        self._customer_discount = 0.0
        self._special_message = ""
        self._editing_invoice = None

    def set_editing_invoice(self, invoice_data: dict):
        self._editing_invoice = invoice_data
        self._cart.clear()
        for item in invoice_data.get("items", []):
            product = self._product_manager.get_product_by_id(item["product_id"])
            max_qty = product["quantity"] if product else item["quantity"]
            self._cart.append({
                "product_id": item["product_id"],
                "name": item["product_name"],
                "barcode": product.get("barcode", "") if product else "",
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
                "subtotal": item["subtotal"],
                "max_stock": max_qty + abs(item["quantity"]),
                "unit": product.get("unit", "pcs") if product else "pcs",
            })
        self._discount = invoice_data.get("discount", 0.0)
        self._discount_percent = invoice_data.get("discount_percent", 0.0)
        self._tax_rate = invoice_data.get("tax_rate", 0.0)
        self._customer_id = invoice_data.get("customer_id")
        self._customer_name = invoice_data.get("customer_name", "")
        self._customer_discount = invoice_data.get("customer_discount", 0.0)
        self._special_message = invoice_data.get("special_message", "")

    def get_editing_invoice(self):
        return self._editing_invoice

    def is_editing(self):
        return self._editing_invoice is not None

    def set_discount(self, amount: float):
        if amount < 0:
            raise ValueError("Discount cannot be negative")
        if amount > self.get_subtotal():
            raise ValueError("Discount cannot exceed subtotal")
        self._discount = amount
        self._discount_percent = 0.0

    def set_discount_percent(self, percent: float):
        if percent < 0 or percent > 100:
            raise ValueError("Discount percent must be between 0 and 100")
        self._discount_percent = percent
        self._discount = 0.0

    def set_tax_rate(self, rate: float):
        if rate < 0 or rate > 1:
            raise ValueError("Tax rate must be between 0 and 1")
        self._tax_rate = rate

    def set_customer(self, customer_id, customer_name, discount_rate=0):
        self._customer_id = customer_id
        self._customer_name = customer_name
        self._customer_discount = discount_rate
        if discount_rate > 0 and self._discount_percent == 0 and self._discount == 0:
            self._discount_percent = discount_rate
            self._discount = 0.0

    def set_special_message(self, message: str):
        self._special_message = message

    def _generate_invoice_number(self):
        today = datetime.now().strftime("%Y%m%d")
        count = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM sales WHERE date(created_at) = date('now','localtime')"
        )
        seq = (count["count"] if count else 0) + 1
        return f"INV-{today}-{seq:04d}"

    def process_sale(self, cashier_id: int, payment_method: str, paid_amount: float):
        if not self._cart:
            raise ValueError("Cart is empty")
        total = self.get_total()
        if paid_amount < total:
            raise ValueError(
                f"Insufficient payment. Total: {total:.2f}, Paid: {paid_amount:.2f}"
            )
        invoice_number = self._generate_invoice_number()
        subtotal = self.get_subtotal()
        discount_amt = self.get_discount_amount()
        tax_amount = self.get_tax_amount()
        change = paid_amount - total
        self._db.begin()
        try:
            sale_id = self._db.insert(
                """INSERT INTO sales (invoice_number, cashier_id, customer_id, customer_name,
                   subtotal, discount, tax_rate, tax_amount, total_amount,
                   paid_amount, change_amount, payment_method, special_message)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (invoice_number, cashier_id, self._customer_id, self._customer_name,
                 subtotal, discount_amt,
                 self._tax_rate, tax_amount, total, paid_amount, change, payment_method,
                 self._special_message),
            )
            for item in self._cart:
                self._db.conn.execute(
                    """INSERT INTO sale_items (sale_id, product_id, product_name, quantity, unit_price, subtotal)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (sale_id, item["product_id"], item["name"],
                     item["quantity"], item["unit_price"], item["subtotal"]),
                )
                before_qty = self._db.fetch_one(
                    "SELECT quantity FROM products WHERE id = ?",
                    (item["product_id"],),
                )
                before_qty = before_qty["quantity"] if before_qty else 0
                after_qty = before_qty - item["quantity"]
                self._db.conn.execute(
                    """UPDATE products SET quantity = quantity + ?, updated_at = ? WHERE id = ?""",
                    (-item["quantity"], datetime.now().isoformat(), item["product_id"]),
                )
                self._db.conn.execute(
                    """INSERT INTO stock_log (product_id, product_name, change_type,
                       quantity_before, quantity_change, quantity_after, note, user_id)
                       VALUES (?, ?, 'sale', ?, ?, ?, ?, ?)""",
                    (item["product_id"], item["name"], before_qty,
                     -item["quantity"], after_qty,
                     f"Invoice: {invoice_number}", cashier_id),
                )
            invoice = {
                "id": sale_id,
                "invoice_number": invoice_number,
                "cashier_id": cashier_id,
                "subtotal": subtotal,
                "discount": discount_amt,
                "discount_percent": self._discount_percent,
                "tax_rate": self._tax_rate,
                "tax_amount": tax_amount,
                "total_amount": total,
                "paid_amount": paid_amount,
                "change_amount": change,
                "payment_method": payment_method,
                "customer_id": self._customer_id,
                "customer_name": self._customer_name,
                "customer_discount": self._customer_discount,
                "special_message": self._special_message,
                "items": list(self._cart),
                "created_at": datetime.now().isoformat(),
            }
            if self._customer_id:
                self._db.conn.execute(
                    "UPDATE customers SET total_spent = total_spent + ?, total_visits = total_visits + 1 WHERE id = ?",
                    (total, self._customer_id),
                )
            self._db.commit()
            self.clear_cart()
            return invoice
        except Exception as e:
            self._db.rollback()
            raise e

    def update_sale(self, cashier_id: int, payment_method: str, paid_amount: float):
        if not self._cart:
            raise ValueError("Cart is empty")
        if not self._editing_invoice:
            raise ValueError("No invoice being edited")
        total = self.get_total()
        if paid_amount < total:
            raise ValueError(
                f"Insufficient payment. Total: {total:.2f}, Paid: {paid_amount:.2f}"
            )
        invoice = self._editing_invoice
        sale_id = invoice["id"]
        invoice_number = invoice["invoice_number"]
        subtotal = self.get_subtotal()
        discount_amt = self.get_discount_amount()
        tax_amount = self.get_tax_amount()
        change = paid_amount - total
        self._db.begin()
        try:
            self._db.conn.execute(
                """UPDATE sales SET subtotal=?, discount=?, tax_rate=?, tax_amount=?,
                   total_amount=?, paid_amount=?, change_amount=?, payment_method=?,
                   special_message=?, customer_id=?, customer_name=?
                   WHERE id=?""",
                (subtotal, discount_amt, self._tax_rate, tax_amount, total,
                 paid_amount, change, payment_method, self._special_message,
                 self._customer_id, self._customer_name, sale_id),
            )
            old_items = self._db.fetch_all(
                "SELECT * FROM sale_items WHERE sale_id=?", (sale_id,)
            )
            for oi in old_items:
                restore_qty = abs(oi["quantity"])
                self._db.conn.execute(
                    "UPDATE products SET quantity = quantity + ?, updated_at = ? WHERE id = ?",
                    (restore_qty, datetime.now().isoformat(), oi["product_id"]),
                )
            self._db.conn.execute(
                "DELETE FROM sale_items WHERE sale_id=?", (sale_id,)
            )
            for item in self._cart:
                self._db.conn.execute(
                    """INSERT INTO sale_items (sale_id, product_id, product_name, quantity, unit_price, subtotal)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (sale_id, item["product_id"], item["name"],
                     item["quantity"], item["unit_price"], item["subtotal"]),
                )
                before_qty = self._db.fetch_one(
                    "SELECT quantity FROM products WHERE id = ?",
                    (item["product_id"],),
                )
                before_qty = before_qty["quantity"] if before_qty else 0
                after_qty = before_qty - item["quantity"]
                self._db.conn.execute(
                    "UPDATE products SET quantity = quantity + ?, updated_at = ? WHERE id = ?",
                    (-item["quantity"], datetime.now().isoformat(), item["product_id"]),
                )
                self._db.conn.execute(
                    """INSERT INTO stock_log (product_id, product_name, change_type,
                       quantity_before, quantity_change, quantity_after, note, user_id)
                       VALUES (?, ?, 'adjustment', ?, ?, ?, ?, ?)""",
                    (item["product_id"], item["name"], before_qty,
                     -item["quantity"], after_qty,
                     f"Invoice {invoice_number} edited", cashier_id),
                )
            updated_invoice = {
                "id": sale_id,
                "invoice_number": invoice_number,
                "cashier_id": cashier_id,
                "subtotal": subtotal,
                "discount": discount_amt,
                "discount_percent": self._discount_percent,
                "tax_rate": self._tax_rate,
                "tax_amount": tax_amount,
                "total_amount": total,
                "paid_amount": paid_amount,
                "change_amount": change,
                "payment_method": payment_method,
                "customer_id": self._customer_id,
                "customer_name": self._customer_name,
                "customer_discount": self._customer_discount,
                "special_message": self._special_message,
                "items": list(self._cart),
                "created_at": datetime.now().isoformat(),
            }
            if self._customer_id:
                old_total = self._db.fetch_one(
                    "SELECT total_amount FROM sales WHERE id=?", (sale_id,)
                )
                old_total = old_total["total_amount"] if old_total else 0
                diff = total - old_total
                if diff != 0:
                    self._db.conn.execute(
                        "UPDATE customers SET total_spent = total_spent + ? WHERE id = ?",
                        (diff, self._customer_id),
                    )
            self._db.commit()
            self.clear_cart()
            return updated_invoice
        except Exception as e:
            self._db.rollback()
            raise e

    def get_invoice(self, invoice_number: str):
        sale = self._db.fetch_one(
            "SELECT * FROM sales WHERE invoice_number = ?", (invoice_number,)
        )
        if not sale:
            return None
        sale["items"] = self._db.fetch_all(
            "SELECT * FROM sale_items WHERE sale_id = ?", (sale["id"],)
        )
        return sale

    def process_return(self, sale_id: int, return_items: list[dict], cashier_id: int):
        self._db.begin()
        try:
            total_refund = 0
            returned_any = False
            for ri in return_items:
                qty = ri["return_qty"]
                if qty <= 0:
                    continue
                returned_any = True
                refund = ri["unit_price"] * qty
                total_refund += refund
                self._db.conn.execute(
                    """INSERT INTO sale_items (sale_id, product_id, product_name, quantity, unit_price, subtotal)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (sale_id, ri["product_id"], ri["name"], -qty, ri["unit_price"], -refund),
                )
                before_qty = self._db.fetch_one(
                    "SELECT quantity FROM products WHERE id = ?", (ri["product_id"],)
                )
                before_qty = before_qty["quantity"] if before_qty else 0
                after_qty = before_qty + qty
                self._db.conn.execute(
                    "UPDATE products SET quantity = ?, updated_at = ? WHERE id = ?",
                    (after_qty, datetime.now().isoformat(), ri["product_id"]),
                )
                self._db.conn.execute(
                    """INSERT INTO stock_log (product_id, product_name, change_type,
                       quantity_before, quantity_change, quantity_after, note, user_id)
                       VALUES (?, ?, 'return', ?, ?, ?, ?, ?)""",
                    (ri["product_id"], ri["name"], before_qty, qty, after_qty,
                     f"Return from sale #{sale_id}", cashier_id),
                )
            if not returned_any:
                raise ValueError("No items selected for return")
            self._db.conn.execute(
                "UPDATE sales SET total_amount = total_amount - ?, notes = COALESCE(notes || ' | ', '') || 'Return processed' WHERE id = ?",
                (total_refund, sale_id),
            )
            self._db.commit()
            return total_refund
        except Exception as e:
            self._db.rollback()
            raise e
