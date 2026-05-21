from datetime import datetime, timedelta
from utils.hash_utils import hash_password, check_password

PERMISSIONS = {
    "admin": [
        "view_products", "add_product", "edit_product", "delete_product",
        "view_billing", "process_sale",
        "view_reports", "export_reports",
        "manage_users",
        "manage_suppliers",
        "manage_categories",
        "view_inventory", "adjust_stock",
        "view_settings", "edit_settings",
        "view_all",
    ],
    "manager": [
        "view_products", "add_product", "edit_product",
        "view_billing", "process_sale",
        "view_reports", "export_reports",
        "manage_suppliers",
        "manage_categories",
        "view_inventory", "adjust_stock",
        "view_settings",
    ],
    "cashier": [
        "view_products",
        "view_billing", "process_sale",
    ],
}

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


class AuthManager:
    def __init__(self, db):
        self._db = db
        self._current_user = None
        self._failed_attempts = 0
        self._last_failed_attempt = None

    def _hash_password(self, password: str) -> str:
        return hash_password(password)

    def login(self, username: str, password: str):
        if self._failed_attempts >= MAX_LOGIN_ATTEMPTS:
            if self._last_failed_attempt:
                elapsed = datetime.now() - self._last_failed_attempt
                if elapsed < timedelta(minutes=LOCKOUT_MINUTES):
                    remaining = int(
                        timedelta(minutes=LOCKOUT_MINUTES).total_seconds()
                        - elapsed.total_seconds()
                    )
                    raise PermissionError(
                        f"Account locked. Try again in {remaining} seconds."
                    )
                self._failed_attempts = 0
                self._last_failed_attempt = None
        user = self._db.fetch_one(
            "SELECT * FROM users WHERE username = ? AND is_active = 1",
            (username,),
        )
        if user:
            match = check_password(password, user["password_hash"])
            if match:
                self._failed_attempts = 0
                self._last_failed_attempt = None
                self._current_user = user
                if match == "old":
                    self._db.execute_query(
                        "UPDATE users SET password_hash = ? WHERE id = ?",
                        (hash_password(password), user["id"]),
                    )
                self._db.execute_query(
                    "UPDATE users SET last_login = ? WHERE id = ?",
                    (datetime.now().isoformat(), user["id"]),
                )
                return user
        self._failed_attempts += 1
        self._last_failed_attempt = datetime.now()
        return None

    def logout(self):
        self._current_user = None

    def get_current_user(self):
        return self._current_user

    def is_logged_in(self) -> bool:
        return self._current_user is not None

    def has_permission(self, action: str) -> bool:
        if not self._current_user:
            return False
        role = self._current_user.get("role", "")
        return action in PERMISSIONS.get(role, [])

    def require_permission(self, action: str):
        if not self.has_permission(action):
            raise PermissionError(f"Permission denied: {action}")
