"""
Стили для компонентов пользовательского интерфейса.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QWidget

from config.constants import UIConstants


class ViewerStyles:
    """Константы и методы для стилизации компонентов."""

    PADDING = UIConstants.PADDING
    SPACING = UIConstants.SPACING
    BUTTON_HEIGHT = UIConstants.BUTTON_HEIGHT

    @staticmethod
    def create_button(text: str) -> QPushButton:
        button = QPushButton(text)
        button.setStyleSheet(
            f"""
            QPushButton {{
                padding: 5px 10px;
                min-height: {UIConstants.BUTTON_HEIGHT}px;
            }}
        """
        )
        return button


class StyledLabel(QLabel):
    """Стилизованная метка."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("QLabel { background-color: transparent; }")


class StyledWidget(QWidget):
    """Базовый класс для стилизованных виджетов."""

    def __init__(self, parent=None, title=""):
        super().__init__(parent)
        self.title = title
        self.setWindowTitle(title)

    def setContentLayout(self, layout):
        layout.setContentsMargins(
            UIConstants.PADDING, UIConstants.PADDING,
            UIConstants.PADDING, UIConstants.PADDING,
        )
        layout.setSpacing(UIConstants.SPACING)
        self.setLayout(layout)


class StyledDialog(QDialog):
    """Базовый класс для стилизованных диалогов."""

    def __init__(self, parent=None, title=""):
        super().__init__(parent)
        self.title = title
        self.setWindowTitle(title)

    def setContentLayout(self, layout):
        layout.setContentsMargins(
            UIConstants.PADDING, UIConstants.PADDING,
            UIConstants.PADDING, UIConstants.PADDING,
        )
        layout.setSpacing(UIConstants.SPACING)
        self.setLayout(layout)
