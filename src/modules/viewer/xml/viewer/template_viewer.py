import os
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QMessageBox,
    QFileDialog,
    QStackedWidget,
)

from ..data_extractor import XMLDataExtractor
from ..template_manager import TemplateManager
from ..editor.editor_dialog import PDFTemplateEditor
from .filled_viewer import FilledViewer
from .template_filler import TemplateFiller
from .no_template_widget import NoTemplateWidget


class XMLTemplateViewer(QWidget):
    _current_xml_file = None

    def __init__(self, parent=None):
        super().__init__(parent)
        self.template_manager = TemplateManager()
        self.current_xml_file = None
        self.current_knd = None
        self.current_template = None
        self.filled_pdf_path = None

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        header_layout = QHBoxLayout()
        self.knd_label = QLabel("КНД: -")
        self.knd_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(self.knd_label)
        header_layout.addStretch()

        self.create_template_btn = QPushButton("Создать шаблон")
        self.create_template_btn.clicked.connect(self._create_template)
        self.create_template_btn.setVisible(False)
        header_layout.addWidget(self.create_template_btn)

        self.templates_btn = QPushButton("Шаблоны")
        self.templates_btn.clicked.connect(self._open_templates_folder)
        self.templates_btn.setVisible(False)
        header_layout.addWidget(self.templates_btn)

        self.edit_template_btn = QPushButton("Редактировать шаблон")
        self.edit_template_btn.clicked.connect(self._edit_template)
        self.edit_template_btn.setVisible(False)
        header_layout.addWidget(self.edit_template_btn)

        self.delete_btn = QPushButton("Удалить шаблон")
        self.delete_btn.clicked.connect(self._delete_template)
        self.delete_btn.setVisible(False)
        header_layout.addWidget(self.delete_btn)

        layout.addLayout(header_layout)

        self.stacked_widget = QStackedWidget()
        
        self.filled_viewer = FilledViewer()
        self.stacked_widget.addWidget(self.filled_viewer)  # Index 0
        
        self.no_template_widget = NoTemplateWidget()
        self.no_template_widget.create_template_requested.connect(self._on_create_template_requested)
        self.no_template_widget.xml_file_changed.connect(self.load_xml_file)
        self.stacked_widget.addWidget(self.no_template_widget)  # Index 1
        
        layout.addWidget(self.stacked_widget, 1)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        self.save_pdf_btn = QPushButton("Сохранить PDF")
        self.save_pdf_btn.clicked.connect(self._save_filled_pdf)
        self.save_pdf_btn.setVisible(False)
        buttons_layout.addWidget(self.save_pdf_btn)

        layout.addLayout(buttons_layout)

    def load_xml_file(self, xml_file_path: str):
        if not xml_file_path or not os.path.exists(xml_file_path):
            return

        abs_path = os.path.abspath(xml_file_path)

        self.current_xml_file = abs_path
        XMLTemplateViewer._current_xml_file = abs_path

        try:
            xml_data = XMLDataExtractor.extract_all_data(xml_file_path)
            self.current_knd = xml_data.get("knd", "")
        except Exception:
            self.current_knd = ""

        if self.current_knd:
            self.knd_label.setText(f"КНД: {self.current_knd}")

            if self.template_manager.has_template(self.current_knd):
                self.current_template = self.template_manager.get_template(
                    self.current_knd
                )
                self._fill_template()
                self.stacked_widget.setCurrentIndex(0)
                self._update_buttons_visibility(has_template=True)
            else:
                self._update_buttons_visibility(has_template=False)
                self.filled_viewer.clear()
                self.no_template_widget.clear()
                self.no_template_widget.set_xml_file(self.current_xml_file)
                self.no_template_widget._refresh_templates_list()
                self.stacked_widget.setCurrentIndex(1)
        else:
            self.knd_label.setText("КНД: не определен")
            self._update_buttons_visibility(has_template=False, knd_defined=False)
            self.stacked_widget.setCurrentIndex(1)
            self.no_template_widget.set_xml_file(self.current_xml_file)

    def _update_buttons_visibility(self, has_template: bool, knd_defined: bool = True):
        if not knd_defined:
            self.create_template_btn.setVisible(False)
            self.templates_btn.setVisible(False)
            self.edit_template_btn.setVisible(False)
            self.delete_btn.setVisible(False)
            self.save_pdf_btn.setVisible(False)
        elif has_template:
            self.create_template_btn.setVisible(False)
            self.templates_btn.setVisible(True)
            self.edit_template_btn.setVisible(True)
            self.delete_btn.setVisible(True)
            self.save_pdf_btn.setVisible(True)
        else:
            self.create_template_btn.setVisible(False)  # Hidden because NoTemplateWidget handles it
            self.templates_btn.setVisible(True)
            self.edit_template_btn.setVisible(False)
            self.delete_btn.setVisible(False)
            self.save_pdf_btn.setVisible(False)

    def _on_create_template_requested(self, xml_path, pdf_path):
        if not xml_path or not os.path.exists(xml_path):
             return

        # Reload XML data to ensure we have the correct KND
        self.load_xml_file(xml_path)
        
        if not self.current_knd:
             QMessageBox.warning(self, "Ошибка", "Не удалось определить КНД из XML файла")
             return
             
        # Check if template already exists (race condition or user loaded existing XML)
        if self.template_manager.has_template(self.current_knd):
             self.load_xml_file(xml_path)
             return

        editor = PDFTemplateEditor(self.current_knd, self.current_xml_file, self)
        
        # Load the PDF into the editor manually
        if pdf_path and os.path.exists(pdf_path):
            editor.pdf_path = pdf_path
            try:
                editor.template_viewer.load_template(pdf_path)
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить PDF: {e}")
                return

        if editor.exec():
            self.current_template = self.template_manager.get_template(self.current_knd)
            if self.current_template:
                self._fill_template()
                self.stacked_widget.setCurrentIndex(0)
                self._update_buttons_visibility(has_template=True)

    def _create_template(self):
        # Fallback or legacy method
        if not self.current_xml_file or not self.current_knd:
            return

        if not os.path.exists(self.current_xml_file):
            QMessageBox.warning(
                self, "Ошибка", f"XML файл не найден: {self.current_xml_file}"
            )
            return

        editor = PDFTemplateEditor(self.current_knd, self.current_xml_file, self)
        if editor.exec():
            self.current_template = self.template_manager.get_template(self.current_knd)
            if self.current_template:
                self._fill_template()
                self.stacked_widget.setCurrentIndex(0)
                self._update_buttons_visibility(has_template=True)

    def _fill_template(self):
        if not self.current_template or not self.current_xml_file:
            return

        template_path = self.template_manager.get_template_viewer_pdf_path(
            self.current_knd
        )
        if not template_path or not os.path.exists(template_path):
            return

        try:
            xml_data = XMLDataExtractor.extract_all_data(self.current_xml_file)
            fields = self.current_template.get("fields", [])

            self.filled_pdf_path = TemplateFiller.fill_template(
                template_path, self.current_xml_file, fields, xml_data
            )

            if self.filled_pdf_path:
                self.filled_viewer.load_pdf(
                    self.filled_pdf_path, fields, self.current_xml_file, xml_data
                )
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось заполнить шаблон")

        except Exception as e:
            import traceback

            traceback.print_exc()
            QMessageBox.warning(
                self, "Ошибка", f"Не удалось заполнить шаблон: {str(e)}"
            )

    def _open_templates_folder(self):
        import subprocess
        import platform

        templates_dir = self.template_manager.templates_dir
        if not os.path.exists(templates_dir):
            os.makedirs(templates_dir, exist_ok=True)

        try:
            if platform.system() == "Windows":
                os.startfile(templates_dir)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", templates_dir])
            else:
                subprocess.Popen(["xdg-open", templates_dir])
        except Exception as e:
            QMessageBox.warning(
                self, "Ошибка", f"Не удалось открыть папку шаблонов: {str(e)}"
            )

    def _edit_template(self):
        if not self.current_xml_file or not self.current_knd:
            return

        if not os.path.exists(self.current_xml_file):
            QMessageBox.warning(
                self, "Ошибка", f"XML файл не найден: {self.current_xml_file}"
            )
            return

        editor = PDFTemplateEditor(self.current_knd, self.current_xml_file, self)

        if self.current_template:
            template_path = self.template_manager.get_template_pdf_path(
                self.current_knd
            )
            if template_path and os.path.exists(template_path):
                editor.pdf_path = template_path
                editor.template_viewer.load_template(template_path)
                editor.fields = self.current_template.get("fields", [])
                for field in editor.fields:
                    editor.template_viewer.add_field(field)
                editor._update_fields_list()

        if editor.exec():
            self.current_template = self.template_manager.get_template(self.current_knd)
            if self.current_template:
                self._fill_template()
                self.stacked_widget.setCurrentIndex(0)
                self._update_buttons_visibility(has_template=True)

    def _delete_template(self):
        if not self.current_knd:
            return

        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Вы уверены, что хотите удалить шаблон для КНД {self.current_knd}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.template_manager.delete_template(self.current_knd):
                self.current_template = None
                self._update_buttons_visibility(has_template=False)
                self.filled_viewer.clear()
                self.no_template_widget.clear()
                self.no_template_widget.set_xml_file(self.current_xml_file)
                self.no_template_widget._refresh_templates_list()
                self.stacked_widget.setCurrentIndex(1)
                QMessageBox.information(self, "Успех", "Шаблон удален")
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось удалить шаблон")

    def _save_filled_pdf(self):
        if not self.filled_pdf_path or not os.path.exists(self.filled_pdf_path):
            QMessageBox.warning(
                self, "Ошибка", "Нет заполненного документа для сохранения"
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить заполненный PDF",
            "",
            "PDF Files (*.pdf);;All Files (*.*)",
        )

        if not file_path:
            return

        try:
            import fitz
            from PIL import Image
            import io
            from PyQt6.QtCore import QBuffer, QIODevice

            original_pdf = fitz.open(self.filled_pdf_path)
            original_page = original_pdf[0]
            original_rect = original_page.rect
            pdf_width = original_rect.width
            pdf_height = original_rect.height
            original_pdf.close()

            canvas = self.filled_viewer.canvas
            if canvas.original_pdf_size:
                if isinstance(canvas.original_pdf_size, tuple):
                    original_width, original_height = canvas.original_pdf_size
                else:
                    original_width = canvas.original_pdf_size.width()
                    original_height = canvas.original_pdf_size.height()
            else:
                original_width = pdf_width
                original_height = pdf_height

            canvas_pixmap = canvas.grab()
            canvas_img = canvas_pixmap.toImage()

            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            canvas_img.save(buffer, "PNG")
            img_bytes = io.BytesIO(buffer.data().data())
            buffer.close()

            img = Image.open(img_bytes)
            img_rgb = img.convert("RGB")

            img_width, img_height = img_rgb.size

            if canvas.pdf_pixmap:
                pixmap_width = canvas.pdf_pixmap.width()
                pixmap_height = canvas.pdf_pixmap.height()
                scaled_pixmap_width = int(pixmap_width * canvas.zoom_level)
                scaled_pixmap_height = int(pixmap_height * canvas.zoom_level)

                widget_rect = canvas.rect()
                pixmap_x = max(0, (widget_rect.width() - scaled_pixmap_width) // 2)
                pixmap_y = max(0, (widget_rect.height() - scaled_pixmap_height) // 2)

                crop_left = pixmap_x
                crop_top = pixmap_y
                crop_right = pixmap_x + scaled_pixmap_width
                crop_bottom = pixmap_y + scaled_pixmap_height

                if (
                    crop_left > 0
                    or crop_top > 0
                    or crop_right < img_width
                    or crop_bottom < img_height
                ):
                    img_rgb = img_rgb.crop(
                        (crop_left, crop_top, crop_right, crop_bottom)
                    )
                    img_width, img_height = img_rgb.size

            scale_x = pdf_width / img_width
            scale_y = pdf_height / img_height

            if abs(scale_x - scale_y) > 0.01:
                scale = min(scale_x, scale_y)
            else:
                scale = scale_x

            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            img_rgb = img_rgb.resize((new_width, new_height), Image.Resampling.LANCZOS)

            new_pdf = fitz.open()
            new_page = new_pdf.new_page(width=pdf_width, height=pdf_height)

            output_bytes = io.BytesIO()
            img_rgb.save(output_bytes, format="PNG")
            output_bytes.seek(0)

            new_page.insert_image(new_page.rect, stream=output_bytes.getvalue())
            new_pdf.save(file_path)
            new_pdf.close()

            QMessageBox.information(
                self, "Успех", f"Заполненный PDF сохранен: {file_path}"
            )
        except Exception as e:
            import traceback

            traceback.print_exc()
            QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить PDF: {str(e)}")

    def clear(self):
        self.current_xml_file = None
        self.current_knd = None
        self.current_template = None
        self.filled_pdf_path = None
        self.filled_viewer.clear()
        self.knd_label.setText("КНД: -")
        self._update_buttons_visibility(has_template=False, knd_defined=False)
        self.stacked_widget.setCurrentIndex(1)
        self.no_template_widget.clear()
