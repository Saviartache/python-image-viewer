from typing import Any, Dict

import fitz
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QPushButton, QScrollArea

from .template_canvas import TemplateCanvas


class NavigationButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedWidth(40)
        self.raise_()
        self.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(43, 43, 43, 0.6);
                color: #ffffff;
                border: none;
                font-size: 32px;
                font-family: "Segoe UI Symbol", "Arial Unicode MS";
                margin: 2px 0;
                min-height: calc(100% - 4px);
            }
            QPushButton:hover {
                background-color: rgba(76, 80, 82, 0.9);
            }
            QPushButton:pressed {
                background-color: rgba(45, 47, 48, 0.9);
            }
            QPushButton:disabled {
                background-color: rgba(43, 43, 43, 0.3);
                color: rgba(255, 255, 255, 0.3);
            }
        """
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setVisible(True)


class TemplateViewerWidget(QScrollArea):
    field_added = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pdf_path = None
        self.pdf_document = None
        self.fields = []
        self.selected_field_index = -1
        self.current_page = 0
        self.total_pages = 0

        self.setWidgetResizable(False)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.canvas = TemplateCanvas()
        self.canvas.field_selected.connect(self._on_field_selected)
        self.canvas.field_moved.connect(self._on_field_moved)
        self.canvas.fields_changed.connect(self._on_fields_changed)
        self.canvas.field_resized.connect(self._on_field_resized)
        self.canvas.field_deleted.connect(self._on_field_deleted)
        self.setWidget(self.canvas)
        
        self.prev_button = NavigationButton("⟨", self)
        self.next_button = NavigationButton("⟩", self)
        self.prev_button.setVisible(True)
        self.next_button.setVisible(True)
        self.prev_button.raise_()
        self.next_button.raise_()
        self.prev_button.clicked.connect(self.prev_page)
        self.next_button.clicked.connect(self.next_page)
        self.update_button_positions()

    def load_template(self, template_path: str):
        self.pdf_path = template_path
        try:
            if template_path.lower().endswith((".tif", ".tiff")):
                original_pixmap = QPixmap(template_path)
                if original_pixmap.isNull():
                    return

                original_size = original_pixmap.size()

                target_display_width = 1191
                target_display_height = 1684

                if (
                    original_size.width() > target_display_width
                    or original_size.height() > target_display_height
                ):
                    scale_factor = min(
                        target_display_width / original_size.width(),
                        target_display_height / original_size.height(),
                    )
                    scaled_width = int(original_size.width() * scale_factor)
                    scaled_height = int(original_size.height() * scale_factor)
                    pixmap = original_pixmap.scaled(
                        scaled_width,
                        scaled_height,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    display_scale = (
                        pixmap.width() / original_size.width()
                        if original_size.width() > 0
                        else 1.0
                    )

                else:
                    pixmap = original_pixmap
                    display_scale = 1.0

                self.canvas.set_pdf_pixmap(pixmap, original_size, display_scale)
                self.current_page = 0
                self.total_pages = 1

                parent_window = self.window()
                if parent_window and hasattr(parent_window, "resize"):
                    current_width = parent_window.width()
                    required_width = pixmap.width() + 400
                    if required_width > current_width:
                        parent_window.resize(required_width, parent_window.height())
            else:
                if self.pdf_document:
                    self.pdf_document.close()
                self.pdf_document = fitz.open(template_path)
                self.total_pages = len(self.pdf_document)
                self.current_page = 0
                self._load_page(0)
        except Exception as e:
            import traceback

            traceback.print_exc()
    
    def _load_page(self, page_num: int):
        if not self.pdf_document or page_num < 0 or page_num >= len(self.pdf_document):
            return
        
        try:
            self.current_page = page_num
            page = self.pdf_document[page_num]
            original_rect = page.rect
            original_size = QSize(
                int(original_rect.width), int(original_rect.height)
            )

            matrix = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=matrix)
            img_data = pix.tobytes("ppm")
            pixmap = QPixmap()
            pixmap.loadFromData(img_data)

            display_scale = (
                pixmap.width() / original_size.width()
                if original_size.width() > 0
                else 1.0
            )

            self.canvas.set_pdf_pixmap(pixmap, original_size, display_scale)
            self.canvas.current_page = page_num
            
            self.update_button_positions()

            parent_window = self.window()
            if parent_window and hasattr(parent_window, "resize"):
                current_width = parent_window.width()
                required_width = pixmap.width() + 400
                if required_width > current_width:
                    parent_window.resize(required_width, parent_window.height())
        except Exception as e:
            import traceback
            traceback.print_exc()
    
    def update_button_positions(self):
        if self.width() > 0 and self.height() > 0:
            viewport_rect = self.viewport().rect()
            button_height = viewport_rect.height()
            self.prev_button.setFixedHeight(button_height)
            self.next_button.setFixedHeight(button_height)
            
            scrollbar_width = 0
            if self.verticalScrollBar().isVisible():
                scrollbar_width = self.verticalScrollBar().width()
            
            viewport_pos = self.viewport().mapTo(self, self.viewport().rect().topLeft())
            
            self.prev_button.move(viewport_pos.x(), viewport_pos.y())
            self.next_button.move(
                viewport_pos.x() + viewport_rect.width() - self.next_button.width() - scrollbar_width,
                viewport_pos.y()
            )
            
            can_go_prev = False
            can_go_next = False
            
            if self.pdf_document:
                can_go_prev = self.current_page > 0
                can_go_next = self.current_page < len(self.pdf_document) - 1
            
            self.prev_button.setEnabled(can_go_prev)
            self.next_button.setEnabled(can_go_next)
            
            self.prev_button.raise_()
            self.next_button.raise_()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_button_positions()
    
    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        self.update_button_positions()
    
    def next_page(self):
        if self.pdf_document and self.current_page < len(self.pdf_document) - 1:
            self._load_page(self.current_page + 1)
            self.update_button_positions()
    
    def prev_page(self):
        if self.pdf_document and self.current_page > 0:
            self._load_page(self.current_page - 1)
            self.update_button_positions()
    
    def go_to_page(self, page_num: int):
        if self.pdf_document and 0 <= page_num < len(self.pdf_document):
            self._load_page(page_num)

    def add_field(self, field: Dict[str, Any]):
        self.fields.append(field)
        self.canvas.set_fields(self.fields)

    def remove_field(self, index: int):
        if 0 <= index < len(self.fields):
            self.fields.pop(index)
            self.canvas.set_fields(self.fields)

    def _on_field_selected(self, index: int):
        self.selected_field_index = index

    def _on_field_moved(self, index: int, x: float, y: float):
        if 0 <= index < len(self.fields):
            self.fields[index]["x"] = x
            self.fields[index]["y"] = y

    def _on_fields_changed(self, fields: list):
        self.fields = fields

    def _on_field_resized(
        self, index: int, x: float, y: float, width: float, height: float
    ):
        if 0 <= index < len(self.fields):
            self.fields[index]["x"] = x
            self.fields[index]["y"] = y
            self.fields[index]["width"] = width
            self.fields[index]["height"] = height

    def _on_field_deleted(self, index: int):
        # Fields are already removed by the canvas (same list reference),
        # so we just need to sync our state without double-popping.
        pass

    def scroll_to_field(self, field_index: int):
        if 0 <= field_index < len(self.fields):
            field = self.fields[field_index]
            pdf_x = field.get("x", 0)
            pdf_y = field.get("y", 0)

            display_x, display_y = self.canvas._pdf_to_display_coords(pdf_x, pdf_y)
            display_x = int(display_x * self.canvas.zoom_level)
            display_y = int(display_y * self.canvas.zoom_level)

            self.ensureVisible(display_x, display_y, 100, 100)
            self.canvas.selected_field_index = field_index
            self.canvas.update()
