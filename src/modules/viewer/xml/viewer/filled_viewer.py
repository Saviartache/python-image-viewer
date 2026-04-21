from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QScrollArea, QWidget

from .canvas_widget import CanvasWidget


class FilledViewer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        from PyQt6.QtWidgets import QVBoxLayout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.canvas = CanvasWidget()
        self.scroll_area.setWidget(self.canvas)
        layout.addWidget(self.scroll_area, 1)
        
        self.canvas.pdf_document = None

    def load_pdf(self, pdf_path: str, fields=None, xml_file_path=None, xml_data=None):
        self.canvas.load_pdf(pdf_path, fields, xml_file_path, xml_data)
        self._update_canvas_size()
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def _update_canvas_size(self):
        if self.canvas.pdf_pixmap:
            viewport_size = self.scroll_area.viewport().size()
            pixmap_size = self.canvas.pdf_pixmap.size()
            scaled_size = pixmap_size * self.canvas.zoom_level

            new_width = max(int(scaled_size.width()), viewport_size.width())
            new_height = max(int(scaled_size.height()), viewport_size.height())

            self.canvas.setMinimumSize(new_width, new_height)
            self.canvas.resize(new_width, new_height)
            self.scroll_area.updateGeometry()
            self.canvas.update_button_positions()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_canvas_size()
        if hasattr(self.canvas, 'update_button_positions'):
            self.canvas.update_button_positions()

    def show_message(self, title: str, message: str):
        self.canvas.show_message(title, message)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        if self.scroll_area.widget():
            self.scroll_area.widget().resize(self.scroll_area.viewport().size())

    def clear(self):
        self.canvas.clear()
