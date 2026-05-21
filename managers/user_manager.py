from utils.hash_utils import hash_password


class UserManager:
    def __init__(self, db):
        self._db = db

    def get_all_users(self):
        return self._db.fetch_all(
            "SELECT id, username, role, full_name, phone, is_active, last_login, created_at FROM users ORDER BY username"
        )

    def get_user_by_id(self, user_id: int):
        return self._db.fetch_one(
            "SELECT id, username, role, full_name, phone, is_active, last_login, created_at FROM users WHERE id = ?",
            (user_id,),
        )

    def get_user_by_username(self, username: str):
        return self._db.fetch_one(
            "SELECT id, username, role, full_name, phone, is_active, last_login, created_at FROM users WHERE username = ?",
            (username,),
        )

    def add_user(self, username, password, role, full_name="", phone=""):
        if not username or not username.strip():
            raise ValueError("Username is required")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters")
        if role not in ("admin", "manager", "cashier"):
            raise ValueError("Role must be admin, manager, or cashier")
        existing = self._db.fetch_one(
            "SELECT id FROM users WHERE username = ?", (username.strip(),)
        )
        if existing:
            raise ValueError(f"Username '{username}' already exists")
        password_hash = hash_password(password)
        return self._db.insert(
            "INSERT INTO users (username, password_hash, role, full_name, phone) VALUES (?, ?, ?, ?, ?)",
            (username.strip(), password_hash, role, full_name, phone),
        )

    def update_user(self, user_id: int, full_name=None, phone=None, role=None, is_active=None):
        updates = {}
        if full_name is not None:
            updates["full_name"] = full_name
        if phone is not None:
            updates["phone"] = phone
        if role is not None:
            if role not in ("admin", "manager", "cashier"):
                raise ValueError("Role must be admin, manager, or cashier")
            updates["role"] = role
        if is_active is not None:
            updates["is_active"] = 1 if is_active else 0
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [user_id]
        self._db.execute_query(
            f"UPDATE users SET {set_clause} WHERE id = ?", values
        )
        return True

    def change_password(self, user_id: int, new_password: str):
        if len(new_password) < 6:
            raise ValueError("Password must be at least 6 characters")
        password_hash = hash_password(new_password)
        self._db.execute_query(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (password_hash, user_id),
        )
        return True

    def deactivate_user(self, user_id: int):
        self._db.execute_query(
            "UPDATE users SET is_active = 0 WHERE id = ?", (user_id,)
        )
        return True

    def activate_user(self, user_id: int):
        self._db.execute_query(
            "UPDATE users SET is_active = 1 WHERE id = ?", (user_id,)
        )
        return True

    def delete_user(self, user_id: int):
        user = self._db.fetch_one("SELECT role FROM users WHERE id = ?", (user_id,))
        if not user:
            raise ValueError("User not found")
        admin_count = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM users WHERE role = 'admin' AND is_active = 1"
        )
        if user["role"] == "admin" and admin_count and admin_count["count"] <= 1:
            raise ValueError("Cannot delete the last admin account")
        sales_count = self._db.fetch_one(
            "SELECT COUNT(*) as count FROM sales WHERE cashier_id = ?", (user_id,)
        )
        if sales_count and sales_count["count"] > 0:
            self.deactivate_user(user_id)
            return True
        self._db.execute_query("DELETE FROM users WHERE id = ?", (user_id,))
        return True

    def get_user_sales_stats(self, user_id: int):
        return self._db.fetch_one(
            """SELECT COUNT(*) as total_sales,
                      COALESCE(SUM(total_amount), 0) as total_revenue,
                      MAX(created_at) as last_sale_date
               FROM sales WHERE cashier_id = ?""",
            (user_id,),
        ) or {"total_sales": 0, "total_revenue": 0, "last_sale_date": None}
