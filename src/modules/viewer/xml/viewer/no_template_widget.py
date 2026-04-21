from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QFrame,
    QFileDialog,
    QMessageBox,
    QSizePolicy,
    QSpacerItem
)
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData, QSize
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QIcon, QPixmap, QCursor, QFontMetrics
import os
from ..template_manager import TemplateManager


class DropArea(QFrame):
    file_dropped = pyqtSignal(str)
    clicked = pyqtSignal()

    def __init__(self, title, allowed_extensions, file_filter, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.allowed_extensions = allowed_extensions
        self.file_filter = file_filter
        self.file_path = None
        
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Sunken)
        self.setMinimumHeight(200)
        self.setMaximumHeight(350)
        
        # Base styling
        self._base_style = """
            QFrame {
                border: 2px dashed #aaa;
                border-radius: 10px;
                background-color: #f9f9f9;
            }
            QFrame:hover {
                border-color: #5c5c5c;
                background-color: #f0f0f0;
            }
        """
        self.setStyleSheet(self._base_style)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("font-size: 48px; color: #aaa; border: none; background: transparent;")
        self.icon_label.setText("📄") 
        layout.addWidget(self.icon_label)

        self.label = QLabel(title)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("font-size: 14px; color: #555; border: none; background: transparent;")
        layout.addWidget(self.label)
        
        self.file_label = QLabel()
        self.file_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Removed WordWrap to handle elision manually
        # self.file_label.setWordWrap(True)
        self.file_label.setStyleSheet("font-size: 12px; color: #333; font-weight: bold; margin-top: 10px; border: none; background: transparent;")
        self.file_label.setVisible(False)
        layout.addWidget(self.file_label)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            self._open_file_dialog()
        super().mousePressEvent(event)

    def _open_file_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл", "", self.file_filter
        )
        if file_path:
            self.set_file(file_path)
            self.file_dropped.emit(file_path)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile().lower().endswith(self.allowed_extensions):
                event.acceptProposedAction()
                self.setStyleSheet(
                    """
                    QFrame {
                        border: 2px dashed #4CAF50;
                        border-radius: 10px;
                        background-color: #e8f5e9;
                    }
                    """
                )
            else:
                event.ignore()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet(self._base_style)

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            if file_path.lower().endswith(self.allowed_extensions):
                self.set_file(file_path)
                self.file_dropped.emit(file_path)
                event.acceptProposedAction()
        
        self.setStyleSheet(self._base_style)

    def set_file(self, file_path):
        self.file_path = file_path
        self._update_file_label()
        
        self.file_label.setVisible(True)
        self.label.setVisible(False)
        self.icon_label.setText("✅")
        self.icon_label.setStyleSheet("font-size: 48px; color: #4CAF50; border: none; background: transparent;")

    def _update_file_label(self):
        if not self.file_path:
            return
            
        filename = os.path.basename(self.file_path)
        metrics = QFontMetrics(self.file_label.font())
        
        # Calculate available width (accounting for margins/padding roughly)
        available_width = self.width() - 40 
        if available_width <= 0:
            available_width = 100
            
        elided_text = metrics.elidedText(filename, Qt.TextElideMode.ElideMiddle, available_width)
        self.file_label.setText(elided_text)
        self.file_label.setToolTip(filename)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.file_label.isVisible():
            self._update_file_label()

    def clear(self):
        self.file_path = None
        self.file_label.setVisible(False)
        self.label.setVisible(True)
        self.icon_label.setText("📄")
        self.icon_label.setStyleSheet("font-size: 48px; color: #aaa; border: none; background: transparent;")


class NoTemplateWidget(QWidget):
    create_template_requested = pyqtSignal(str, str)  # xml_path, pdf_path
    xml_file_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.template_manager = TemplateManager()
        self._init_ui()

    def _init_ui(self):
        # Main layout is Horizontal
        main_layout = QHBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter) # Vertically center the row
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(40, 20, 40, 20)

        # 1. XML File Area
        self.xml_area = DropArea(
            "Добавьте XML файл", 
            (".xml",), 
            "XML Files (*.xml)"
        )
        self.xml_area.file_dropped.connect(self._on_xml_dropped)
        # Using stretch factor 1
        main_layout.addWidget(self.xml_area, 1)

        # 2. PDF/TIFF File Area
        self.pdf_area = DropArea(
            "Добавьте (PDF/TIFF)", 
            (".pdf", ".tif", ".tiff"),
            "PDF/TIFF Files (*.pdf *.tif *.tiff)"
        )
        self.pdf_area.file_dropped.connect(self._check_ready_to_create)
        # Using stretch factor 1
        main_layout.addWidget(self.pdf_area, 1)

        # 3. Templates List Area
        templates_frame = QFrame()
        templates_frame.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Sunken)
        templates_frame.setStyleSheet("background-color: #fff; border-radius: 10px;")
        templates_frame.setMinimumHeight(200)
        templates_frame.setMaximumHeight(350)
        
        templates_layout = QVBoxLayout(templates_frame)
        
        templates_label = QLabel("Доступные шаблоны")
        templates_label.setStyleSheet("font-weight: bold; font-size: 14px; border: none;")
        templates_layout.addWidget(templates_label)

        self.templates_list = QListWidget()
        self.templates_list.setStyleSheet("border: 1px solid #ddd; border-radius: 5px;")
        templates_layout.addWidget(self.templates_list)
        
        self._refresh_templates_list()

        self.create_btn = QPushButton("Создать шаблон")
        self.create_btn.setEnabled(False)
        self.create_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.create_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #4CAF50; 
                color: white; 
                padding: 10px; 
                border-radius: 5px; 
                font-weight: bold;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
            QPushButton:hover:!disabled {
                background-color: #45a049;
            }
            """
        )
        self.create_btn.clicked.connect(self._on_create_clicked)
        templates_layout.addWidget(self.create_btn)

        # Using stretch factor 1 (or slightly less if desired, but 1/3 each was requested primarily)
        # User said "even list can be smaller but drag&drop must be equal"
        # Let's keep them equal (1, 1, 1) for symmetry unless it looks bad
        main_layout.addWidget(templates_frame, 1)

    def set_xml_file(self, xml_path):
        if xml_path and os.path.exists(xml_path):
            self.xml_area.set_file(xml_path)
            self._check_ready_to_create()

    def _on_xml_dropped(self, xml_path):
        self._check_ready_to_create()
        self.xml_file_changed.emit(xml_path)

    def _refresh_templates_list(self):
        self.templates_list.clear()
        
        templates_dir = self.template_manager.templates_dir
        if os.path.exists(templates_dir):
            for item in os.listdir(templates_dir):
                full_path = os.path.join(templates_dir, item)
                if os.path.isdir(full_path):
                    if os.path.exists(os.path.join(full_path, "template.json")):
                        self.templates_list.addItem(item)
                elif item.endswith(".json"):
                     knd = item[:-5]
                     if self.template_manager.has_template(knd):
                         self.templates_list.addItem(knd)

    def _check_ready_to_create(self):
        is_ready = (self.xml_area.file_path is not None and 
                    os.path.exists(self.xml_area.file_path) and
                    self.pdf_area.file_path is not None and
                    os.path.exists(self.pdf_area.file_path))
        self.create_btn.setEnabled(is_ready)

    def _on_create_clicked(self):
        if self.xml_area.file_path and self.pdf_area.file_path:
            self.create_template_requested.emit(self.xml_area.file_path, self.pdf_area.file_path)

    def clear(self):
        self.xml_area.clear()
        self.pdf_area.clear()
        self.create_btn.setEnabled(False)
        self._refresh_templates_list()
