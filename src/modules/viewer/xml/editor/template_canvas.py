import copy
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QKeyEvent,
    QPainter,
    QPen,
    QPixmap,
    QWheelEvent,
)
from PyQt6.QtWidgets import QWidget

from ..data_extractor import XMLDataExtractor


class TemplateCanvas(QWidget):
    field_selected = Signal(int)
    field_moved = Signal(int, float, float)
    fields_changed = Signal(list)
    field_resized = Signal(int, float, float, float, float)
    field_deleted = Signal(int)
    field_context_menu_requested = Signal(int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pdf_pixmap = None
        self.original_pdf_size = None
        self.display_scale = 1.0
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        self.zoom_factor = 1.15
        self.fields = []
        self.selected_field_index = -1
        self.drag_start_pos = None
        self.current_field_drag = None
        self.is_panning = False
        self.pan_start_pos = None
        self.last_pan_pos = None
        self.is_resizing = False
        self.resize_handle = None
        self.resize_start_size = None
        self.resize_start_pos = None

        self.history = []
        self.history_index = -1
        self.max_history = 50

        self.copied_fields = []

        self.xml_file_path = None
        self.xml_data = {}
        self.field_values_cache = {}
        
        self.current_page = 0

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

    def set_xml_data(self, xml_file_path: str, xml_data: Dict[str, Any]):
        self.xml_file_path = xml_file_path
        self.xml_data = xml_data
        self._cache_field_values()

    def _cache_field_values(self):
        self.field_values_cache = {}
        if not self.xml_file_path or not self.fields:
            return

        for field in self.fields:
            xpath = field.get("xpath", "")
            cache_key = id(field)

            if not xpath:
                continue

            if not xpath.startswith(".") and not xpath.startswith("/"):
                self.field_values_cache[cache_key] = xpath
                continue

            try:
                context = field.get("context")
                value = XMLDataExtractor.get_value_by_path(
                    self.xml_file_path, xpath, context
                )
                if value:
                    self.field_values_cache[cache_key] = str(value)
            except Exception as e:
                pass

    def _get_preview_text(self, field: Dict[str, Any]) -> Optional[str]:
        cache_key = id(field)
        return self.field_values_cache.get(cache_key)

    def set_pdf_pixmap(self, pixmap, original_pdf_size=None, display_scale=1.0):
        if isinstance(pixmap, QPixmap):
            self.pdf_pixmap = pixmap
            self.original_pdf_size = original_pdf_size or pixmap.size()
            self.display_scale = display_scale
            self.zoom_level = 1.0
            self.setMinimumSize(pixmap.size())
            self.resize(pixmap.size())

            self._save_state()
            self.update()

    def set_fields(self, fields: List[Dict[str, Any]]):
        self.fields = fields

        if len(fields) > 0:
            first_field = fields[0]
            print(
                f"  Пример поля: {first_field.get('name', 'N/A')} - PDF(x={first_field.get('x', 0)}, y={first_field.get('y', 0)})"
            )
        self._cache_field_values()
        self.update()

    def _pdf_to_display_coords(self, pdf_x: float, pdf_y: float) -> tuple:
        display_x = pdf_x * self.display_scale
        display_y = pdf_y * self.display_scale
        return (display_x, display_y)

    def _display_to_pdf_coords(self, display_x: float, display_y: float) -> tuple:
        if self.display_scale == 0 or self.zoom_level == 0:
            return (display_x, display_y)
        display_x = display_x / self.zoom_level
        display_y = display_y / self.zoom_level
        pdf_x = display_x / self.display_scale
        pdf_y = display_y / self.display_scale
        return (pdf_x, pdf_y)

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
        else:
            super().wheelEvent(event)

    def zoom_in(self):
        if self.zoom_level < self.max_zoom:
            old_zoom = self.zoom_level
            self.zoom_level = min(self.max_zoom, self.zoom_level * self.zoom_factor)
            self._update_size()

            self.update()

    def zoom_out(self):
        if self.zoom_level > self.min_zoom:
            old_zoom = self.zoom_level
            self.zoom_level = max(self.min_zoom, self.zoom_level / self.zoom_factor)
            self._update_size()

            self.update()

    def _update_size(self):
        if self.pdf_pixmap:
            new_width = int(self.pdf_pixmap.width() * self.zoom_level)
            new_height = int(self.pdf_pixmap.height() * self.zoom_level)
            self.setMinimumSize(new_width, new_height)
            self.resize(new_width, new_height)

            from PyQt6.QtWidgets import QScrollArea

            parent_scroll = self.parent()
            while parent_scroll:
                if isinstance(parent_scroll, QScrollArea):
                    break
                parent_scroll = parent_scroll.parent()

            if parent_scroll and isinstance(parent_scroll, QScrollArea):
                parent_scroll.updateGeometry()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.pdf_pixmap:
            scaled_pixmap = self.pdf_pixmap.scaled(
                int(self.pdf_pixmap.width() * self.zoom_level),
                int(self.pdf_pixmap.height() * self.zoom_level),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(0, 0, scaled_pixmap)

            visible_rect = event.rect()

            for i, field in enumerate(self.fields):
                field_page = field.get("page", 0)
                if field_page != self.current_page:
                    continue
                    
                pdf_x = field.get("x", 0)
                pdf_y = field.get("y", 0)
                pdf_width = field.get("width", 100)
                pdf_height = field.get("height", 20)

                display_x, display_y = self._pdf_to_display_coords(pdf_x, pdf_y)
                display_x = display_x * self.zoom_level
                display_y = display_y * self.zoom_level
                display_width = pdf_width * self.display_scale * self.zoom_level
                display_height = pdf_height * self.display_scale * self.zoom_level

                field_rect = QRect(
                    int(display_x),
                    int(display_y),
                    int(display_width),
                    int(display_height),
                )

                if not visible_rect.intersects(field_rect):
                    continue

                if i == self.selected_field_index:
                    pen = QPen(QColor(255, 0, 0), 2)
                else:
                    pen = QPen(QColor(0, 0, 255), 1)

                painter.setPen(pen)
                painter.setBrush(QColor(0, 0, 255, 30))
                painter.drawRect(field_rect)

                if i == self.selected_field_index:
                    handle_size = 8
                    handles = [
                        (int(display_x), int(display_y), "nw"),
                        (int(display_x + display_width), int(display_y), "ne"),
                        (int(display_x), int(display_y + display_height), "sw"),
                        (
                            int(display_x + display_width),
                            int(display_y + display_height),
                            "se",
                        ),
                        (int(display_x + display_width / 2), int(display_y), "n"),
                        (
                            int(display_x + display_width / 2),
                            int(display_y + display_height),
                            "s",
                        ),
                        (int(display_x), int(display_y + display_height / 2), "w"),
                        (
                            int(display_x + display_width),
                            int(display_y + display_height / 2),
                            "e",
                        ),
                    ]
                    painter.setBrush(QColor(255, 255, 255))
                    painter.setPen(QPen(QColor(0, 0, 255), 2))
                    for hx, hy, _ in handles:
                        painter.drawRect(
                            hx - handle_size // 2,
                            hy - handle_size // 2,
                            handle_size,
                            handle_size,
                        )

                if field.get("preview", False):
                    preview_text = self._get_preview_text(field)
                    if preview_text:
                        font = QFont()
                        font_family = field.get("font_family", "Times New Roman")
                        base_font_size = field.get("font_size", 14)
                        font.setFamily(font_family)
                        font_size_px = max(
                            6,
                            int(base_font_size * self.display_scale * self.zoom_level),
                        )
                        font.setPointSize(font_size_px)

                        letter_spacing = field.get("letter_spacing", 0.0)
                        if letter_spacing != 0.0:
                            font.setLetterSpacing(
                                QFont.SpacingType.AbsoluteSpacing,
                                letter_spacing * self.display_scale * self.zoom_level,
                            )

                        painter.setFont(font)
                        painter.setPen(QColor(0, 0, 0))

                        metrics = painter.fontMetrics()
                        horizontal_align = field.get("horizontal_align", "Слева")
                        vertical_align = field.get("vertical_align", "Сверху")
                        text_indent = field.get("text_indent", 0.0)
                        date_split = field.get("date_split", None)
                        
                        if date_split and isinstance(preview_text, str):
                            parts = preview_text.split(".")
                            if len(parts) == 3:
                                spacing1 = date_split.get("spacing1", 0.0)
                                spacing2 = date_split.get("spacing2", 0.0)
                                value_parts = [parts[0], parts[1], parts[2]]
                            else:
                                value_parts = [preview_text]
                        else:
                            value_parts = [preview_text]
                        
                        text_height = metrics.height()
                        
                        if len(value_parts) == 3:
                            base_x = display_x + 2 + text_indent * self.display_scale * self.zoom_level
                            
                            if horizontal_align == "Центр":
                                total_width = 0
                                for idx, part in enumerate(value_parts):
                                    if letter_spacing != 0.0:
                                        part_width = 0
                                        for char in part:
                                            char_width = metrics.horizontalAdvance(char)
                                            part_width += char_width + (
                                                letter_spacing
                                                * self.display_scale
                                                * self.zoom_level
                                            )
                                        part_width -= letter_spacing * self.display_scale * self.zoom_level
                                    else:
                                        part_width = metrics.horizontalAdvance(part)
                                    total_width += part_width
                                    if idx < 2:
                                        spacing = spacing1 if idx == 0 else spacing2
                                        total_width += spacing * self.display_scale * self.zoom_level
                                current_x = base_x + (display_width - total_width) / 2
                            elif horizontal_align == "Справа":
                                total_width = 0
                                for idx, part in enumerate(value_parts):
                                    if letter_spacing != 0.0:
                                        part_width = 0
                                        for char in part:
                                            char_width = metrics.horizontalAdvance(char)
                                            part_width += char_width + (
                                                letter_spacing
                                                * self.display_scale
                                                * self.zoom_level
                                            )
                                        part_width -= letter_spacing * self.display_scale * self.zoom_level
                                    else:
                                        part_width = metrics.horizontalAdvance(part)
                                    total_width += part_width
                                    if idx < 2:
                                        spacing = spacing1 if idx == 0 else spacing2
                                        total_width += spacing * self.display_scale * self.zoom_level
                                current_x = base_x + display_width - total_width
                            else:
                                current_x = base_x
                            
                            if vertical_align == "Центр":
                                text_y = int(
                                    display_y
                                    + (display_height + text_height) / 2
                                    - metrics.descent()
                                )
                            elif vertical_align == "Снизу":
                                text_y = int(
                                    display_y + display_height - metrics.descent() - 2
                                )
                            else:
                                text_y = int(display_y + text_height + 2)
                            
                            for i, part in enumerate(value_parts):
                                if letter_spacing != 0.0:
                                    part_x = current_x
                                    for char in part:
                                        painter.drawText(int(part_x), text_y, char)
                                        char_width = metrics.horizontalAdvance(char)
                                        part_x += char_width + (
                                            letter_spacing
                                            * self.display_scale
                                            * self.zoom_level
                                        )
                                    part_width = part_x - current_x
                                else:
                                    painter.drawText(int(current_x), text_y, part)
                                    part_width = metrics.horizontalAdvance(part)
                                
                                if i < 2:
                                    spacing = spacing1 if i == 0 else spacing2
                                    current_x += part_width + spacing * self.display_scale * self.zoom_level
                        else:
                            available_width = display_width - 4 - text_indent * self.display_scale * self.zoom_level
                            line_height_scaled = text_height * field.get("line_height", 1.0)
                            
                            def calculate_text_width(text):
                                if letter_spacing != 0.0:
                                    width = 0
                                    for char in text:
                                        width += metrics.horizontalAdvance(char) + (
                                            letter_spacing * self.display_scale * self.zoom_level
                                        )
                                    return width - (letter_spacing * self.display_scale * self.zoom_level)
                                else:
                                    return metrics.horizontalAdvance(text)
                            
                            def wrap_text(text, max_width):
                                words = text.split()
                                if not words:
                                    return []
                                
                                lines = []
                                current_line = []
                                current_width = 0
                                
                                for word in words:
                                    word_width = calculate_text_width(word)
                                    space_width = calculate_text_width(" ") if current_line else 0
                                    
                                    if current_line and current_width + space_width + word_width > max_width:
                                        lines.append(" ".join(current_line))
                                        current_line = [word]
                                        current_width = word_width
                                    else:
                                        if current_line:
                                            current_width += space_width
                                        current_line.append(word)
                                        current_width += word_width
                                
                                if current_line:
                                    lines.append(" ".join(current_line))
                                
                                return lines
                            
                            text_lines = wrap_text(preview_text, available_width)
                            
                            if not text_lines:
                                text_lines = [preview_text]
                            
                            total_text_height = len(text_lines) * line_height_scaled
                            
                            if vertical_align == "Центр":
                                start_y = display_y + (display_height - total_text_height) / 2
                            elif vertical_align == "Снизу":
                                start_y = display_y + display_height - total_text_height - 2
                            else:
                                start_y = display_y + 2
                            
                            base_text_x = display_x + 2 + text_indent * self.display_scale * self.zoom_level
                            
                            for line_idx, line in enumerate(text_lines):
                                line_width = calculate_text_width(line)
                                
                                if horizontal_align == "Центр":
                                    text_x = int(base_text_x + (available_width - line_width) / 2)
                                elif horizontal_align == "Справа":
                                    text_x = int(base_text_x + available_width - line_width)
                                else:
                                    text_x = int(base_text_x)
                                
                                text_y = int(start_y + line_idx * line_height_scaled + text_height - metrics.descent())
                                
                                if letter_spacing != 0.0:
                                    current_x = text_x
                                    for char in line:
                                        painter.drawText(int(current_x), text_y, char)
                                        char_width = metrics.horizontalAdvance(char)
                                        current_x += char_width + (
                                            letter_spacing
                                            * self.display_scale
                                            * self.zoom_level
                                        )
                                else:
                                    painter.drawText(text_x, text_y, line)
                else:
                    font = QFont()
                    font.setPointSize(
                        max(6, int(8 * self.display_scale * self.zoom_level))
                    )
                    painter.setFont(font)
                    painter.setPen(QColor(0, 0, 0))
                    painter.drawText(
                        int(display_x + 2),
                        int(display_y + display_height - 2),
                        field.get("name", "Поле"),
                    )

    def _get_resize_handle(
        self, field_index: int, pdf_x: float, pdf_y: float
    ) -> Optional[str]:
        if field_index < 0 or field_index >= len(self.fields):
            return None

        field = self.fields[field_index]
        x = field.get("x", 0)
        y = field.get("y", 0)
        width = field.get("width", 100)
        height = field.get("height", 20)

        handle_size = 8 / (self.display_scale * self.zoom_level)

        handles = {
            "nw": (x, y),
            "ne": (x + width, y),
            "sw": (x, y + height),
            "se": (x + width, y + height),
            "n": (x + width / 2, y),
            "s": (x + width / 2, y + height),
            "w": (x, y + height / 2),
            "e": (x + width, y + height / 2),
        }

        for handle_name, (hx, hy) in handles.items():
            if abs(pdf_x - hx) <= handle_size and abs(pdf_y - hy) <= handle_size:
                return handle_name

        return None

    def _get_cursor_for_handle(self, handle: str) -> Qt.CursorShape:
        cursors = {
            "nw": Qt.CursorShape.SizeFDiagCursor,
            "ne": Qt.CursorShape.SizeBDiagCursor,
            "sw": Qt.CursorShape.SizeBDiagCursor,
            "se": Qt.CursorShape.SizeFDiagCursor,
            "n": Qt.CursorShape.SizeVerCursor,
            "s": Qt.CursorShape.SizeVerCursor,
            "w": Qt.CursorShape.SizeHorCursor,
            "e": Qt.CursorShape.SizeHorCursor,
        }
        return cursors.get(handle, Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event):
        modifiers = event.modifiers()

        if (
            modifiers & Qt.KeyboardModifier.ControlModifier
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self.is_panning = True
            self.pan_start_pos = event.globalPosition()
            self.last_pan_pos = event.globalPosition()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return

        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            pdf_x, pdf_y = self._display_to_pdf_coords(pos.x(), pos.y())

            if self.selected_field_index >= 0:
                handle = self._get_resize_handle(
                    self.selected_field_index, pdf_x, pdf_y
                )
                if handle:
                    self.is_resizing = True
                    self.resize_handle = handle
                    field = self.fields[self.selected_field_index]
                    self.resize_start_size = (
                        field.get("width", 100),
                        field.get("height", 20),
                    )
                    self.resize_start_pos = (field.get("x", 0), field.get("y", 0))
                    self.drag_start_pos = pos
                    self.setCursor(self._get_cursor_for_handle(handle))
                    return

            for i, field in enumerate(self.fields):
                x = field.get("x", 0)
                y = field.get("y", 0)
                width = field.get("width", 100)
                height = field.get("height", 20)

                if x <= pdf_x <= x + width and y <= pdf_y <= y + height:
                    self.selected_field_index = i
                    self.field_selected.emit(i)
                    self.drag_start_pos = pos
                    self.current_field_drag = i
                    self.update()
                    return

            self.selected_field_index = -1
            self.update()

        elif event.button() == Qt.MouseButton.RightButton:
            pos = event.position()
            pdf_x, pdf_y = self._display_to_pdf_coords(pos.x(), pos.y())

            for i, field in enumerate(self.fields):
                x = field.get("x", 0)
                y = field.get("y", 0)
                width = field.get("width", 100)
                height = field.get("height", 20)

                if x <= pdf_x <= x + width and y <= pdf_y <= y + height:
                    self.selected_field_index = i
                    self.field_selected.emit(i)
                    global_pos = event.globalPosition()
                    self.field_context_menu_requested.emit(
                        i, int(global_pos.x()), int(global_pos.y())
                    )
                    self.update()
                    return

    def mouseMoveEvent(self, event):
        if self.is_panning:
            current_global_pos = event.globalPosition()

            if self.last_pan_pos is not None:
                dx = current_global_pos.x() - self.last_pan_pos.x()
                dy = current_global_pos.y() - self.last_pan_pos.y()

                from PyQt6.QtWidgets import QScrollArea

                scroll_area = self.parent()
                while scroll_area:
                    if isinstance(scroll_area, QScrollArea):
                        break
                    scroll_area = scroll_area.parent()

                if scroll_area and isinstance(scroll_area, QScrollArea):
                    h_scroll = scroll_area.horizontalScrollBar()
                    v_scroll = scroll_area.verticalScrollBar()
                    h_scroll.setValue(h_scroll.value() - int(dx))
                    v_scroll.setValue(v_scroll.value() - int(dy))

            self.last_pan_pos = current_global_pos
            return

        if self.is_resizing and self.resize_handle and self.drag_start_pos is not None:
            pos = event.position()
            start_pdf_x, start_pdf_y = self._display_to_pdf_coords(
                self.drag_start_pos.x(), self.drag_start_pos.y()
            )
            current_pdf_x, current_pdf_y = self._display_to_pdf_coords(pos.x(), pos.y())

            dx = current_pdf_x - start_pdf_x
            dy = current_pdf_y - start_pdf_y

            if 0 <= self.selected_field_index < len(self.fields):
                field = self.fields[self.selected_field_index]
                start_width, start_height = self.resize_start_size
                start_x, start_y = self.resize_start_pos

                new_x = start_x
                new_y = start_y
                new_width = start_width
                new_height = start_height

                if "w" in self.resize_handle:
                    new_x = start_x + dx
                    new_width = start_width - dx
                if "e" in self.resize_handle:
                    new_width = start_width + dx
                if "n" in self.resize_handle:
                    new_y = start_y + dy
                    new_height = start_height - dy
                if "s" in self.resize_handle:
                    new_height = start_height + dy

                if new_width > 10 and new_height > 10:
                    field["x"] = max(0, new_x)
                    field["y"] = max(0, new_y)
                    field["width"] = new_width
                    field["height"] = new_height
                    self.update()
            return

        if self.current_field_drag is not None and self.drag_start_pos is not None:
            pos = event.position()
            start_pdf_x, start_pdf_y = self._display_to_pdf_coords(
                self.drag_start_pos.x(), self.drag_start_pos.y()
            )
            current_pdf_x, current_pdf_y = self._display_to_pdf_coords(pos.x(), pos.y())

            dx = current_pdf_x - start_pdf_x
            dy = current_pdf_y - start_pdf_y

            if 0 <= self.current_field_drag < len(self.fields):
                field = self.fields[self.current_field_drag]
                field["x"] = max(0, field.get("x", 0) + dx)
                field["y"] = max(0, field.get("y", 0) + dy)
                self.drag_start_pos = pos
                self.update()
            return

        if self.selected_field_index >= 0:
            pos = event.position()
            pdf_x, pdf_y = self._display_to_pdf_coords(pos.x(), pos.y())
            handle = self._get_resize_handle(self.selected_field_index, pdf_x, pdf_y)
            if handle:
                self.setCursor(self._get_cursor_for_handle(handle))
            else:
                field = self.fields[self.selected_field_index]
                x = field.get("x", 0)
                y = field.get("y", 0)
                width = field.get("width", 100)
                height = field.get("height", 20)
                if x <= pdf_x <= x + width and y <= pdf_y <= y + height:
                    self.setCursor(Qt.CursorShape.SizeAllCursor)
                else:
                    self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if self.is_panning:
            self.is_panning = False
            self.pan_start_pos = None
            self.last_pan_pos = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return

        if self.is_resizing:
            if 0 <= self.selected_field_index < len(self.fields):
                field = self.fields[self.selected_field_index]
                self._save_state()
                self.field_resized.emit(
                    self.selected_field_index,
                    field["x"],
                    field["y"],
                    field["width"],
                    field["height"],
                )
            self.is_resizing = False
            self.resize_handle = None
            self.resize_start_size = None
            self.resize_start_pos = None
            self.drag_start_pos = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return

        if self.current_field_drag is not None:
            if 0 <= self.current_field_drag < len(self.fields):
                field = self.fields[self.current_field_drag]
                self._save_state()
                self.field_moved.emit(self.current_field_drag, field["x"], field["y"])
            self.current_field_drag = None
            self.drag_start_pos = None

    def keyPressEvent(self, event: QKeyEvent):
        modifiers = event.modifiers()
        key = event.key()

        if key == Qt.Key.Key_Delete or key == Qt.Key.Key_Backspace:
            if self.selected_field_index >= 0 and self.selected_field_index < len(
                self.fields
            ):
                self._save_state()
                deleted_index = self.selected_field_index
                self.fields.pop(deleted_index)
                self.selected_field_index = -1
                self.update()
                self.fields_changed.emit(self.fields)
                self.field_deleted.emit(deleted_index)
                event.accept()
                return

        if modifiers & Qt.KeyboardModifier.ControlModifier:
            if key == Qt.Key.Key_Z:
                self._undo()
                event.accept()
                return
            elif key == Qt.Key.Key_C:
                self._copy_fields()
                event.accept()
                return
            elif key == Qt.Key.Key_V:
                self._paste_fields()
                event.accept()
                return

        super().keyPressEvent(event)

    def _save_state(self):
        state = copy.deepcopy(self.fields)

        if self.history_index < len(self.history) - 1:
            self.history = self.history[: self.history_index + 1]

        self.history.append(state)
        if len(self.history) > self.max_history:
            self.history.pop(0)
        else:
            self.history_index += 1

    def _undo(self):
        if self.history_index > 0:
            self.history_index -= 1
            self.fields = copy.deepcopy(self.history[self.history_index])
            self.update()
            self.fields_changed.emit(self.fields)

    def _copy_fields(self):
        if self.selected_field_index >= 0 and self.selected_field_index < len(
            self.fields
        ):
            self.copied_fields = [copy.deepcopy(self.fields[self.selected_field_index])]
        elif len(self.fields) > 0:
            self.copied_fields = copy.deepcopy(self.fields)

    def _paste_fields(self):
        if not self.copied_fields:
            return

        self._save_state()

        for copied_field in self.copied_fields:
            new_field = copy.deepcopy(copied_field)
            new_field["x"] = new_field.get("x", 0) + 10
            new_field["y"] = new_field.get("y", 0) + 10
            if "name" in new_field:
                new_field["name"] = f"{new_field['name']}_copy"
            self.fields.append(new_field)

        self.update()
        self.fields_changed.emit(self.fields)
