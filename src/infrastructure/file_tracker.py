import os
import shutil
import threading
from typing import Set

from core.interfaces import IFileTracker


class FileTracker(IFileTracker):
    """Потокобезопасный трекер временных файлов (Singleton)."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._temp_files: Set[str] = set()
                    cls._instance._files_lock = threading.Lock()
        return cls._instance

    def add(self, filepath: str) -> None:
        if not filepath:
            return
        with self._files_lock:
            self._temp_files.add(filepath)

    def remove(self, filepath: str) -> None:
        if not filepath:
            return
        with self._files_lock:
            self._temp_files.discard(filepath)

    def clear_all(self) -> None:
        with self._files_lock:
            files_to_remove = list(self._temp_files)

        for filepath in files_to_remove:
            try:
                if filepath and os.path.exists(filepath):
                    if os.path.isfile(filepath):
                        os.remove(filepath)
                    elif os.path.isdir(filepath):
                        shutil.rmtree(filepath, ignore_errors=True)
                with self._files_lock:
                    self._temp_files.discard(filepath)
            except FileNotFoundError:
                with self._files_lock:
                    self._temp_files.discard(filepath)
            except Exception:
                pass


# Глобальный экземпляр для обратной совместимости
_file_tracker = FileTracker()


def get_file_tracker() -> FileTracker:
    return _file_tracker
