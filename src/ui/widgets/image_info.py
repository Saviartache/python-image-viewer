"""
Диалог информации о файле изображения.
"""

import os

from PIL import Image
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
)


class ImageInfoDialog(QDialog):
    """Диалог для отображения информации о файле."""

    def __init__(self, parent=None, file_path=None):
        super().__init__(parent)
        self.setWindowTitle("Информация о файле")
        self.file_path = file_path
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        form_layout.setSpacing(8)

        try:
            file_size = os.path.getsize(self.file_path)
        except (FileNotFoundError, IOError, OSError):
            file_size = 0

        filename = os.path.basename(self.file_path)
        width = height = 0
        img_format = "Неизвестно"
        img_mode = "Неизвестно"

        try:
            if os.path.exists(self.file_path):
                with Image.open(self.file_path) as img:
                    try:
                        width, height = img.size
                        img_format = img.format if img.format else "Неизвестно"
                        img_mode = img.mode if img.mode else "Неизвестно"
                    except (AttributeError, Exception):
                        pass
        except Exception:
            pass

        fields = {
            "Имя файла": filename,
            "Размер": self._format_size(file_size),
            "Формат": img_format,
            "Разрешение": f"{width}x{height}",
            "Цветовой режим": img_mode,
            "Путь": self.file_path,
        }

        for label, value in fields.items():
            label_widget = QLabel(f"{label}:")
            value_widget = QLineEdit(str(value))
            value_widget.setReadOnly(True)
            value_widget.setStyleSheet("QLineEdit { background: #3c3f41; }")
            form_layout.addRow(label_widget, value_widget)

        layout.addLayout(form_layout)

        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)

        self.setLayout(layout)

    @staticmethod
    def _format_size(size):
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
