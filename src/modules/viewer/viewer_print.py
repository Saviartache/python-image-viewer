"""
Функция открытия файла для печати.
"""

import os
import subprocess
import sys

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices


class ViewerPrint:
    @staticmethod
    def print_current_image(viewer):
        try:
            file_path = ViewerPrint._get_current_file(viewer)
            if file_path:
                ViewerPrint._open_in_default_app(file_path)
        except Exception:
            pass

    @staticmethod
    def _get_current_file(viewer):
        if not viewer or not viewer.images or viewer.current_index < 0:
            return None
        return viewer.images[viewer.current_index]

    @staticmethod
    def _open_in_default_app(file_path):
        if not file_path or not os.path.exists(file_path):
            return False
        url = QUrl.fromLocalFile(file_path)
        if QDesktopServices.openUrl(url):
            return True
        try:
            if sys.platform.startswith("darwin"):
                subprocess.run(["open", file_path], check=False)
                return True
            if os.name == "nt":
                os.startfile(file_path)
                return True
            subprocess.run(["xdg-open", file_path], check=False)
            return True
        except Exception:
            pass
        return False
