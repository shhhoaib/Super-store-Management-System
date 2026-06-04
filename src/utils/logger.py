import logging
import logging.handlers
import os
import traceback
from datetime import datetime

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "app.log")


class Logger:
    def __init__(self, db=None):
        self._db = db
        os.makedirs(LOG_DIR, exist_ok=True)
        self._logger = logging.getLogger("SuperStore")
        self._logger.setLevel(logging.DEBUG)
        if not self._logger.handlers:
            file_handler = logging.handlers.RotatingFileHandler(
                LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3
            )
            file_handler.setLevel(logging.DEBUG)
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.DEBUG)
            formatter = logging.Formatter(
                "[%(asctime)s] %(levelname)s | %(module)s | %(message)s"
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            self._logger.addHandler(file_handler)
            self._logger.addHandler(console_handler)

    def set_db(self, db):
        self._db = db

    def info(self, message: str, module: str = ""):
        self._logger.info(f"{module} | {message}" if module else message)

    def warning(self, message: str, module: str = ""):
        self._logger.warning(f"{module} | {message}" if module else message)

    def error(self, message: str, module: str = "", exc_info=False):
        self._logger.error(f"{module} | {message}" if module else message, exc_info=exc_info)

    def critical(self, message: str, module: str = "", exc_info=False):
        self._logger.critical(f"{module} | {message}" if module else message, exc_info=exc_info)

    def debug(self, message: str, module: str = ""):
        self._logger.debug(f"{module} | {message}" if module else message)

    def audit(self, user_id: int, action: str, entity_type: str = None, entity_id: int = None, details: str = None):
        msg = f"AUDIT: user={user_id} action={action}"
        if entity_type:
            msg += f" entity={entity_type}({entity_id})"
        if details:
            msg += f" details={details}"
        self._logger.info(msg)
        if self._db:
            try:
                self._db.execute_query(
                    "INSERT INTO audit_log (user_id, action, entity_type, entity_id, details) VALUES (?, ?, ?, ?, ?)",
                    (user_id, action, entity_type, entity_id, details),
                )
            except Exception as e:
                self._logger.error(f"Failed to write audit log: {e}")

    def get_audit_logs(self, limit: int = 200):
        if not self._db:
            return []
        try:
            return self._db.fetch_all(
                """SELECT a.*, u.username
                   FROM audit_log a
                   LEFT JOIN users u ON a.user_id = u.id
                   ORDER BY a.created_at DESC
                   LIMIT ?""",
                (limit,),
            )
        except Exception:
            return []

    def log_exception(self, exc: Exception, context: str = ""):
        self._logger.exception(f"{context} | {exc}" if context else str(exc))


logger = Logger()
