"""
Модуль загрузки переменных окружения из .env файла.
Использует python-dotenv для безопасного хранения конфиденциальных данных.
"""

import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


class Environment:
    """Централизованный доступ к переменным окружения."""

    @staticmethod
    def get(key: str, default: Optional[str] = None) -> Optional[str]:
        return os.getenv(key, default)

    @staticmethod
    def get_bool(key: str, default: bool = False) -> bool:
        val = os.getenv(key)
        if val is None:
            return default
        value = val.lower()
        return value in ("1", "true", "yes", "on")

    @staticmethod
    def get_int(key: str, default: int = 0) -> int:
        try:
            return int(os.getenv(key, str(default)))
        except (ValueError, TypeError):
            return default

    @property
    def app_name(self) -> str:
        return self.get("APP_NAME", "Singularity")

    @property
    def debug_mode(self) -> bool:
        return self.get_bool("DEBUG_MODE")

    @property
    def log_level(self) -> str:
        return self.get("LOG_LEVEL", "WARNING")

    @property
    def api_key(self) -> Optional[str]:
        return self.get("API_KEY")

    @property
    def api_secret(self) -> Optional[str]:
        return self.get("API_SECRET")

    @property
    def db_connection_string(self) -> Optional[str]:
        return self.get("DB_CONNECTION_STRING")

    @property
    def auth_token(self) -> Optional[str]:
        return self.get("AUTH_TOKEN")

    @property
    def max_workers(self) -> int:
        return self.get_int("MAX_WORKERS", 4)

    @property
    def start_with_main_window(self) -> bool:
        return self.get_bool("START_WITH_MAIN_WINDOW", True)

    @property
    def temp_dir_override(self) -> Optional[str]:
        return self.get("TEMP_DIR")


env = Environment()
