import sys
import os
from typing import Optional

from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import (
    QBrush, QColor, QIcon, QLinearGradient,
    QPainter, QPainterPath, QPen, QPixmap,
)


def get_resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and for PyInstaller"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, "assets", relative_path)
    
    # In dev, we are in src/infrastructure/resources.py
    # We need to go up to project root: src/infrastructure -> src -> root
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_dir, "assets", relative_path)



def _create_default_icon_pixmap(size: int = 64) -> QPixmap:
    """Создать программную иконку приложения."""
    from config.constants import GradientColors

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Круглый фон с градиентом приложения
    gradient = QLinearGradient(0, 0, size, size)
    gradient.setColorAt(0, QColor(*GradientColors.SPLASH_START))
    gradient.setColorAt(1, QColor(*GradientColors.SPLASH_END))

    circle = QPainterPath()
    circle.addEllipse(1, 1, size - 2, size - 2)
    painter.fillPath(circle, QBrush(gradient))

    painter.end()
    return pixmap


def get_app_icon() -> QIcon:
    """Получить иконку приложения (файл из assets или программная)."""
    icon_path = get_resource_path("icon.png")
    if os.path.exists(icon_path):
        return QIcon(icon_path)
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64):
        icon.addPixmap(_create_default_icon_pixmap(sz))
    return icon


def get_pixmap(filename: str) -> Optional[QPixmap]:
    pixmap_path = get_resource_path(filename)
    if os.path.exists(pixmap_path):
        return QPixmap(pixmap_path)
    return None
