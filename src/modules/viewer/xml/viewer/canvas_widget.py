from typing import Any, Dict, List, Optional

import fitz
from PyQt6.QtCore import QPoint, QRectF, Qt
from PyQt6.QtGui import QColor, QCursor, QFont, QPainter, QPixmap, QWheelEvent
from PyQt6.QtWidgets import QPushButton, QWidget

from ..data_extractor import XMLDataExtractor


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


class CanvasWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pdf_pixmap = None
        self.message_title = None
        self.message_text = None
        self.fields = []
        self.xml_file_path = None
        self.xml_data = {}
        self.original_pdf_size = None
        self.display_scale = 1.0
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        self.zoom_factor = 1.15
        self.field_values_cache = {}
        self.is_panning = False
        self.pan_start_pos = None
        self.last_pan_pos = None
        self.pdf_document = None
        self.current_page = 0
        self.total_pages = 0
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        
        self.prev_button = NavigationButton("⟨", self)
        self.next_button = NavigationButton("⟩", self)
        self.prev_button.setVisible(True)
        self.next_button.setVisible(True)
        self.prev_button.raise_()
        self.next_button.raise_()
        self.prev_button.clicked.connect(self._on_prev_clicked)
        self.next_button.clicked.connect(self._on_next_clicked)
        self.update_button_positions()

    def load_pdf(
        self,
        pdf_path: str,
        fields: List[Dict[str, Any]] = None,
        xml_file_path: str = None,
        xml_data: Dict[str, Any] = None,
    ):
        self.fields = fields or []
        self.xml_file_path = xml_file_path
        self.xml_data = xml_data or {}
        self.zoom_level = 1.0

        self._cache_field_values()

        try:
            if pdf_path.lower().endswith((".tif", ".tiff")):
                self.pdf_pixmap = QPixmap(pdf_path)
                if self.pdf_pixmap.isNull():
                    return
                self.original_pdf_size = self.pdf_pixmap.size()
                self.display_scale = 1.0
                self.setMinimumSize(self.pdf_pixmap.size())
                self.message_title = None
                self.message_text = None
                self.pdf_document = None
                self.current_page = 0
                self.total_pages = 1
                self.update()

            else:
                if self.pdf_document:
                    self.pdf_document.close()
                self.pdf_document = fitz.open(pdf_path)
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
            rect = page.rect
            self.original_pdf_size = (int(rect.width), int(rect.height))

            matrix = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=matrix)
            img_data = pix.tobytes("ppm")
            self.pdf_pixmap = QPixmap()
            self.pdf_pixmap.loadFromData(img_data)
            self.display_scale = self.pdf_pixmap.width() / rect.width
            self.setMinimumSize(self.pdf_pixmap.size())
            self.message_title = None
            self.message_text = None
            self.update_button_positions()
            self.update()
        except Exception as e:
            import traceback
            traceback.print_exc()
    
    def next_page(self):
        if self.pdf_document and self.current_page < len(self.pdf_document) - 1:
            self._load_page(self.current_page + 1)
            self._notify_page_changed()
            return True
        return False
    
    def prev_page(self):
        if self.pdf_document and self.current_page > 0:
            self._load_page(self.current_page - 1)
            self._notify_page_changed()
            return True
        return False
    
    def go_to_page(self, page_num: int):
        if self.pdf_document and 0 <= page_num < len(self.pdf_document):
            self._load_page(page_num)
            self._notify_page_changed()
    
    def _notify_page_changed(self):
        self.update_button_positions()
        parent = self.parent()
        while parent:
            if hasattr(parent, '_update_page_controls'):
                parent._update_page_controls()
                break
            parent = parent.parent()
    
    def _on_prev_clicked(self):
        if self.prev_page():
            self._save_pdf_state()
            self._notify_navigation()
        else:
            parent = self.parent()
            while parent:
                if hasattr(parent, 'show_previous_document'):
                    parent.show_previous_document()
                    return
                parent = parent.parent()
    
    def _on_next_clicked(self):
        if self.next_page():
            self._save_pdf_state()
            self._notify_navigation()
        else:
            parent = self.parent()
            while parent:
                if hasattr(parent, 'show_next_document'):
                    parent.show_next_document()
                    return
                parent = parent.parent()
    
    def _save_pdf_state(self):
        parent = self.parent()
        while parent:
            if hasattr(parent, 'current_xml_file') and hasattr(parent, 'parent'):
                xml_viewer = parent
                main_viewer = xml_viewer.parent()
                while main_viewer:
                    if hasattr(main_viewer, 'pdf_states') and hasattr(main_viewer, 'current_index') and hasattr(main_viewer, 'images'):
                        if xml_viewer.current_xml_file and main_viewer.current_index >= 0 and main_viewer.current_index < len(main_viewer.images):
                            current_file = main_viewer.images[main_viewer.current_index]
                            if current_file == xml_viewer.current_xml_file:
                                main_viewer.pdf_states[current_file] = self.current_page
                        break
                    main_viewer = main_viewer.parent()
                break
            parent = parent.parent()
    
    def _notify_navigation(self):
        parent = self.parent()
        while parent:
            if hasattr(parent, 'parent'):
                xml_viewer = parent
                main_viewer = xml_viewer.parent()
                while main_viewer:
                    if hasattr(main_viewer, 'update_counter') and hasattr(main_viewer, 'update_navigation_buttons'):
                        main_viewer.update_counter()
                        main_viewer.update_navigation_buttons()
                        break
                    main_viewer = main_viewer.parent()
                break
            parent = parent.parent()
    
    def update_button_positions(self):
        if self.width() > 0 and self.height() > 0:
            button_height = self.height()
            self.prev_button.setFixedHeight(button_height)
            self.next_button.setFixedHeight(button_height)
            
            scrollbar_width = 0
            parent_scroll = self.parent()
            while parent_scroll:
                if hasattr(parent_scroll, 'verticalScrollBar'):
                    scrollbar = parent_scroll.verticalScrollBar()
                    if scrollbar and scrollbar.isVisible():
                        scrollbar_width = scrollbar.width()
                    break
                parent_scroll = parent_scroll.parent()
            
            self.prev_button.move(0, 0)
            self.next_button.move(
                self.width() - self.next_button.width() - scrollbar_width, 0
            )
            
            can_go_prev = False
            can_go_next = False
            
            if self.pdf_document:
                can_go_prev = self.current_page > 0
                can_go_next = self.current_page < len(self.pdf_document) - 1
            
            if not can_go_prev:
                parent = self.parent()
                while parent:
                    if hasattr(parent, 'has_previous_document'):
                        can_go_prev = parent.has_previous_document()
                        break
                    parent = parent.parent()
            
            if not can_go_next:
                parent = self.parent()
                while parent:
                    if hasattr(parent, 'has_next_document'):
                        can_go_next = parent.has_next_document()
                        break
                    parent = parent.parent()
            
            if not can_go_prev:
                parent = self.parent()
                while parent:
                    if hasattr(parent, 'show_previous_document'):
                        can_go_prev = True
                        break
                    parent = parent.parent()
            
            if not can_go_next:
                parent = self.parent()
                while parent:
                    if hasattr(parent, 'show_next_document'):
                        can_go_next = True
                        break
                    parent = parent.parent()
            
            self.prev_button.setEnabled(can_go_prev)
            self.next_button.setEnabled(can_go_next)
            
            self.prev_button.raise_()
            self.next_button.raise_()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_button_positions()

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

    def _get_field_value(self, field: Dict[str, Any]) -> Optional[str]:
        cache_key = id(field)
        return self.field_values_cache.get(cache_key)

    def show_message(self, title: str, message: str):
        self.message_title = title
        self.message_text = message
        self.pdf_pixmap = None
        self.setMinimumSize(0, 0)
        self.update()

    def clear(self):
        if self.pdf_document:
            self.pdf_document.close()
            self.pdf_document = None
        self.pdf_pixmap = None
        self.message_title = None
        self.message_text = None
        self.current_page = 0
        self.total_pages = 0
        self.update()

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
            from PyQt6.QtWidgets import QScrollArea

            parent_scroll = self.parent()
            while parent_scroll:
                if isinstance(parent_scroll, QScrollArea):
                    break
                parent_scroll = parent_scroll.parent()

            if parent_scroll and isinstance(parent_scroll, QScrollArea):
                viewport_size = parent_scroll.viewport().size()
                pixmap_size = self.pdf_pixmap.size()
                scaled_size = pixmap_size * self.zoom_level

                new_width = max(int(scaled_size.width()), viewport_size.width())
                new_height = max(int(scaled_size.height()), viewport_size.height())

                self.setMinimumSize(new_width, new_height)
                self.resize(new_width, new_height)
                parent_scroll.updateGeometry()
            else:
                new_width = int(self.pdf_pixmap.width() * self.zoom_level)
                new_height = int(self.pdf_pixmap.height() * self.zoom_level)
                self.setMinimumSize(new_width, new_height)
                self.resize(new_width, new_height)

    def mousePressEvent(self, event):
        if (
            event.modifiers() & Qt.KeyboardModifier.ControlModifier
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self.is_panning = True
            self.pan_start_pos = event.globalPosition()
            self.last_pan_pos = event.globalPosition()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        super().mousePressEvent(event)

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

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.is_panning:
            self.is_panning = False
            self.pan_start_pos = None
            self.last_pan_pos = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return
        super().mouseReleaseEvent(event)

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

            widget_rect = self.rect()
            pixmap_x = max(0, (widget_rect.width() - scaled_pixmap.width()) // 2)
            pixmap_y = max(0, (widget_rect.height() - scaled_pixmap.height()) // 2)

            painter.drawPixmap(pixmap_x, pixmap_y, scaled_pixmap)

            for field in self.fields:
                field_page = field.get("page", 0)
                if field_page != self.current_page:
                    continue
                    
                value = self._get_field_value(field)
                if not value:
                    continue

                pdf_x = field.get("x", 0)
                pdf_y = field.get("y", 0)
                pdf_width = field.get("width", 100)
                pdf_height = field.get("height", 20)

                scaled_pixmap = self.pdf_pixmap.scaled(
                    int(self.pdf_pixmap.width() * self.zoom_level),
                    int(self.pdf_pixmap.height() * self.zoom_level),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                widget_rect = self.rect()
                pixmap_x = max(0, (widget_rect.width() - scaled_pixmap.width()) // 2)
                pixmap_y = max(0, (widget_rect.height() - scaled_pixmap.height()) // 2)

                display_x = pdf_x * self.display_scale * self.zoom_level + pixmap_x
                display_y = pdf_y * self.display_scale * self.zoom_level + pixmap_y
                display_width = pdf_width * self.display_scale * self.zoom_level
                display_height = pdf_height * self.display_scale * self.zoom_level

                font = QFont()
                font_family = field.get("font_family", "Times New Roman")
                font_size = field.get("font_size", 14)
                font.setFamily(font_family)
                font.setPointSize(int(font_size * self.display_scale * self.zoom_level))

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
                
                if date_split and isinstance(value, str):
                    parts = value.split(".")
                    if len(parts) == 3:
                        spacing1 = date_split.get("spacing1", 0.0)
                        spacing2 = date_split.get("spacing2", 0.0)
                        value_parts = [parts[0], parts[1], parts[2]]
                    else:
                        value_parts = [value]
                else:
                    value_parts = [value]
                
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
                        text_y = int(display_y + display_height - metrics.descent() - 2)
                    else:
                        text_y = int(display_y + text_height - metrics.descent() + 2)
                    
                    for i, part in enumerate(value_parts):
                        if letter_spacing != 0.0:
                            part_x = current_x
                            for char in part:
                                char_width = metrics.horizontalAdvance(char)
                                char_rect = QRectF(
                                    int(part_x),
                                    display_y,
                                    char_width
                                    + (letter_spacing * self.display_scale * self.zoom_level),
                                    display_height,
                                )
                                align_flags = Qt.AlignmentFlag.AlignLeft
                                if vertical_align == "Центр":
                                    align_flags |= Qt.AlignmentFlag.AlignVCenter
                                elif vertical_align == "Снизу":
                                    align_flags |= Qt.AlignmentFlag.AlignBottom
                                else:
                                    align_flags |= Qt.AlignmentFlag.AlignTop
                                painter.drawText(char_rect, align_flags, char)
                                part_x += char_width + (
                                    letter_spacing * self.display_scale * self.zoom_level
                                )
                            part_width = part_x - current_x
                        else:
                            part_width = metrics.horizontalAdvance(part)
                            part_rect = QRectF(current_x, display_y, part_width, display_height)
                            align_flags = Qt.AlignmentFlag.AlignLeft
                            if vertical_align == "Центр":
                                align_flags |= Qt.AlignmentFlag.AlignVCenter
                            elif vertical_align == "Снизу":
                                align_flags |= Qt.AlignmentFlag.AlignBottom
                            else:
                                align_flags |= Qt.AlignmentFlag.AlignTop
                            painter.drawText(part_rect, align_flags, part)
                        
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
                    
                    text_lines = wrap_text(value, available_width)
                    
                    if not text_lines:
                        text_lines = [value]
                    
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
                                char_width = metrics.horizontalAdvance(char)
                                char_rect = QRectF(
                                    int(current_x),
                                    display_y,
                                    char_width
                                    + (letter_spacing * self.display_scale * self.zoom_level),
                                    display_height,
                                )
                                align_flags = Qt.AlignmentFlag.AlignLeft
                                if vertical_align == "Центр":
                                    align_flags |= Qt.AlignmentFlag.AlignVCenter
                                elif vertical_align == "Снизу":
                                    align_flags |= Qt.AlignmentFlag.AlignBottom
                                else:
                                    align_flags |= Qt.AlignmentFlag.AlignTop
                                painter.drawText(char_rect, align_flags, char)
                                current_x += char_width + (
                                    letter_spacing * self.display_scale * self.zoom_level
                                )
                        else:
                            text_rect = QRectF(text_x, start_y + line_idx * line_height_scaled, available_width, line_height_scaled)
                            align_flags = Qt.AlignmentFlag.AlignLeft
                            if horizontal_align == "Центр":
                                align_flags = Qt.AlignmentFlag.AlignHCenter
                            elif horizontal_align == "Справа":
                                align_flags = Qt.AlignmentFlag.AlignRight

                            if vertical_align == "Центр":
                                align_flags |= Qt.AlignmentFlag.AlignVCenter
                            elif vertical_align == "Снизу":
                                align_flags |= Qt.AlignmentFlag.AlignBottom
                            else:
                                align_flags |= Qt.AlignmentFlag.AlignTop

                            painter.drawText(text_rect, align_flags, line)

        elif self.message_title or self.message_text:
            rect = self.rect()

            title_font = QFont()
            title_font.setPointSize(18)
            title_font.setBold(True)
            painter.setFont(title_font)

            title_text = self.message_title if self.message_title else ""
            message_text = self.message_text if self.message_text else ""

            title_metrics = painter.fontMetrics()
            max_title_width = min(rect.width() - 200, 500)
            title_rect = title_metrics.boundingRect(
                0, 0, max_title_width, 0,
                Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap,
                title_text,
            )

            message_font = QFont()
            message_font.setPointSize(13)
            painter.setFont(message_font)

            message_metrics = painter.fontMetrics()
            max_message_width = min(rect.width() - 200, 500)
            message_rect = message_metrics.boundingRect(
                0, 0, max_message_width, 0,
                Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap,
                message_text,
            )

            spacing = 12
            total_height = title_rect.height() + message_rect.height()
            if title_text and message_text:
                total_height += spacing

            max_content_width = max(title_rect.width(), message_rect.width(), 350)
            padding = 40
            bg_width = min(max_content_width + padding * 2, rect.width() - 100)
            bg_height = total_height + padding * 2

            center_x = rect.width() / 2
            center_y = rect.height() / 2
            bg_rect = QRectF(
                center_x - bg_width / 2,
                center_y - bg_height / 2,
                bg_width,
                bg_height,
            )

            painter.fillRect(bg_rect, QColor(255, 255, 255))
            painter.setPen(QColor(220, 220, 220))
            painter.setBrush(QColor(255, 255, 255))
            painter.drawRoundedRect(bg_rect, 12, 12)

            content_y = bg_rect.center().y() - total_height / 2

            if title_text:
                painter.setFont(title_font)
                painter.setPen(QColor(40, 40, 40))
                title_draw_rect = QRectF(
                    bg_rect.left() + padding,
                    content_y,
                    bg_rect.width() - padding * 2,
                    title_rect.height(),
                )
                painter.drawText(
                    title_draw_rect,
                    Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                    title_text,
                )
                content_y += title_rect.height() + spacing

            if message_text:
                painter.setFont(message_font)
                painter.setPen(QColor(100, 100, 100))
                message_draw_rect = QRectF(
                    bg_rect.left() + padding,
                    content_y,
                    bg_rect.width() - padding * 2,
                    message_rect.height(),
                )
                painter.drawText(
                    message_draw_rect,
                    Qt.AlignmentFlag.AlignHCenter
                    | Qt.AlignmentFlag.AlignVCenter
                    | Qt.TextFlag.TextWordWrap,
                    message_text,
                )
