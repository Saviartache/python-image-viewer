import os
import webbrowser
from typing import Any, Dict

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..data_extractor import XMLDataExtractor
from ..markup_extractor import MarkupExtractor
from ..template_manager import TemplateManager
from .field_dialog import FieldDialog, FieldPropertiesDialog, DateSplitDialog
from .template_viewer import TemplateViewerWidget


class PDFTemplateEditor(QDialog):
    def __init__(self, knd: str, xml_file_path: str, parent=None):
        super().__init__(parent)
        self.knd = knd
        self.xml_file_path = os.path.abspath(xml_file_path) if xml_file_path else None

        self.template_manager = TemplateManager()
        self.fields = []
        self.pdf_path = None
        self.pdf_document = None
        self.current_page = 0

        self.setWindowTitle(f"Редактор шаблона для КНД {knd}")
        self.setMinimumSize(1600, 900)
        self.resize(1800, 1000)

        self._init_ui()
        self._load_xml_data()
        self._load_all_xml_elements()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        header_layout = QHBoxLayout()
        header_label = QLabel(f"КНД: {self.knd}")
        header_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(header_label)
        header_layout.addStretch()

        load_template_btn = QPushButton("Загрузить шаблон (PDF/TIF)")
        load_template_btn.clicked.connect(self._load_template)
        header_layout.addWidget(load_template_btn)

        layout.addLayout(header_layout)

        main_layout = QHBoxLayout()

        left_panel = self._create_left_panel()
        main_layout.addWidget(left_panel)

        self.template_viewer = TemplateViewerWidget()
        self.template_viewer.field_added.connect(self._on_field_added)
        self.template_viewer.canvas.fields_changed.connect(self._on_fields_changed)
        self.template_viewer.canvas.field_deleted.connect(self._on_field_deleted)
        self.template_viewer.canvas.field_context_menu_requested.connect(
            self._on_field_context_menu
        )
        main_layout.addWidget(self.template_viewer, 1)

        self.selected_field_index = -1

        layout.addLayout(main_layout)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        save_btn = QPushButton("Сохранить шаблон")
        save_btn.clicked.connect(self._save_template)
        buttons_layout.addWidget(save_btn)

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)

    def _create_left_panel(self) -> QWidget:
        left_panel = QVBoxLayout()
        left_panel.setSpacing(10)
        left_panel.setContentsMargins(0, 0, 0, 0)

        search_label = QLabel("Поиск текста в XML:")
        left_panel.addWidget(search_label)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите текст для поиска в XML...")
        self.search_input.textChanged.connect(self._on_search_changed)
        left_panel.addWidget(self.search_input)

        results_label = QLabel("Результаты поиска:")
        left_panel.addWidget(results_label)

        self.search_results = QListWidget()
        self.search_results.itemClicked.connect(self._on_result_clicked)
        self.search_results.itemDoubleClicked.connect(self._on_result_selected)
        left_panel.addWidget(self.search_results, 1)

        fields_label = QLabel("Поля шаблона:")
        left_panel.addWidget(fields_label)

        self.fields_list = QListWidget()
        self.fields_list.itemClicked.connect(self._on_field_clicked)
        self.fields_list.itemDoubleClicked.connect(self._on_field_navigate)
        left_panel.addWidget(self.fields_list, 1)

        field_buttons_layout = QHBoxLayout()
        add_field_btn = QPushButton("Добавить поле")
        add_field_btn.clicked.connect(self._add_field)
        field_buttons_layout.addWidget(add_field_btn)

        remove_field_btn = QPushButton("Удалить поле")
        remove_field_btn.clicked.connect(self._remove_field)
        field_buttons_layout.addWidget(remove_field_btn)

        left_panel.addLayout(field_buttons_layout)

        preview_all_btn = QPushButton("Показать предпросмотр для всех полей")
        preview_all_btn.clicked.connect(self._toggle_preview_all)
        left_panel.addWidget(preview_all_btn)

        left_widget = QWidget()
        left_widget.setLayout(left_panel)
        left_widget.setMaximumWidth(350)
        left_widget.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding
        )

        return left_widget

    def _load_xml_data(self):
        if not self.xml_file_path:
            self.xml_data = {}
            return

        if not os.path.exists(self.xml_file_path):
            self.xml_data = {}
            return

        self.xml_data = XMLDataExtractor.extract_all_data(self.xml_file_path)

        if self.template_viewer and self.template_viewer.canvas:
            self.template_viewer.canvas.set_xml_data(self.xml_file_path, self.xml_data)

    @staticmethod
    def _get_parent_hint(result: Dict[str, Any]) -> str:
        """Extract short parent context for display, e.g. 'Подписант' or 'Пациент'."""
        context = result.get("context", {})
        parent_tag = context.get("parent_tag", "")
        if parent_tag:
            sibling_index = context.get("sibling_index", 0)
            siblings_exist = sibling_index > 0
            if siblings_exist:
                return f"{parent_tag}[{sibling_index + 1}]"
            return parent_tag
        return ""

    @staticmethod
    def _format_result_display(result: Dict[str, Any]) -> str:
        """Build display string for a search result item with parent context."""
        tag = result.get("tag", "Unknown")
        parent_hint = PDFTemplateEditor._get_parent_hint(result)

        if result.get("attribute"):
            attr_name = result.get("attribute", "")
            attr_value = result.get("value", "")
            display_text = f"{attr_name}={attr_value[:40]}"
        elif result.get("attributes"):
            attrs = result.get("attributes", {})
            if attrs:
                attr_list = []
                for k, v in list(attrs.items())[:3]:
                    attr_list.append(f"{k}={v[:20]}")
                display_text = ", ".join(attr_list)
                if len(attrs) > 3:
                    display_text += f" (+{len(attrs) - 3})"
            else:
                display_text = result.get("text", "нет текста")[:40] or "нет текста"
        else:
            display_text = result.get("text", "нет текста")[:40] or "нет текста"

        if parent_hint:
            return f"{parent_hint}/{tag}: {display_text}"
        return f"{tag}: {display_text}"

    def _load_all_xml_elements(self):
        if not self.xml_file_path or not os.path.exists(self.xml_file_path):
            return

        results = XMLDataExtractor.find_xml_tags_by_text(self.xml_file_path, "")
        self.search_results.clear()

        for result in results[:100]:
            item_text = self._format_result_display(result)
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, result)
            self.search_results.addItem(item)

    def _load_template(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите шаблон (PDF или TIF)",
            "",
            "PDF Files (*.pdf);;TIF Files (*.tif *.tiff);;All Files (*.*)",
        )
        if file_path:
            self.pdf_path = file_path
            self.template_viewer.load_template(file_path)
            if hasattr(self.template_viewer, 'update_button_positions'):
                self.template_viewer.update_button_positions()

            if MarkupExtractor.has_markup(file_path):
                reply = QMessageBox.question(
                    self,
                    "Найдена разметка",
                    "В файле обнаружена разметка (поля форм или аннотации).\nХотите предзаполнить шаблон этой разметкой?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes,
                )

                if reply == QMessageBox.StandardButton.Yes:
                    self._load_markup_from_file(file_path)

    def _on_search_changed(self, text: str):


        if not self.xml_file_path:
            self.search_results.clear()

            return

        if not os.path.exists(self.xml_file_path):
            self.search_results.clear()

            return

        search_text = text.strip() if text else ""

        results = XMLDataExtractor.find_xml_tags_by_text(
            self.xml_file_path, search_text
        )
        self.search_results.clear()

        if len(results) == 0:
            pass

        for result in results[:100]:
            item_text = self._format_result_display(result)
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, result)
            self.search_results.addItem(item)

    def _on_result_clicked(self, item: QListWidgetItem):
        result = item.data(Qt.ItemDataRole.UserRole)
        if result and self.selected_field_index >= 0:
            self._link_field_to_xpath(
                self.selected_field_index, result["path"], result.get("context")
            )
            self.selected_field_index = -1
            self.fields_list.clearSelection()

    def _on_result_selected(self, item: QListWidgetItem):
        result = item.data(Qt.ItemDataRole.UserRole)
        if result:
            if self.selected_field_index >= 0:
                self._link_field_to_xpath(
                    self.selected_field_index, result["path"], result.get("context")
                )
                self.selected_field_index = -1
                self.fields_list.clearSelection()
            else:
                self._add_field_from_xpath(result)

    def _on_field_clicked(self, item: QListWidgetItem):
        index = self.fields_list.row(item)
        if 0 <= index < len(self.fields):
            self.selected_field_index = index

    def _on_field_navigate(self, item: QListWidgetItem):
        index = self.fields_list.row(item)
        if 0 <= index < len(self.fields):
            self.template_viewer.scroll_to_field(index)

    def _link_field_to_xpath(
        self, field_index: int, xpath: str, context: Dict[str, Any] = None
    ):
        if 0 <= field_index < len(self.fields):
            field = self.fields[field_index]
            field["xpath"] = xpath
            if context:
                field["context"] = context

            self._update_fields_list()
            self.template_viewer.canvas.set_fields(self.fields)
            self.template_viewer.canvas.update()

    def _add_field_from_xpath(self, result: Dict[str, Any]):
        xpath = result.get("path", "")
        tag = result.get("tag", "Field")
        attr_name = result.get("attribute", "")
        parent_hint = self._get_parent_hint(result)

        if attr_name:
            base_name = f"{tag}_{attr_name}"
        else:
            base_name = tag

        # Include parent context to disambiguate duplicate tags
        if parent_hint:
            field_name = f"{parent_hint}_{base_name}"
        else:
            field_name = base_name

        # Ensure unique name if same name already exists
        existing_names = {f.get("name", "") for f in self.fields}
        if field_name in existing_names:
            counter = 2
            while f"{field_name}_{counter}" in existing_names:
                counter += 1
            field_name = f"{field_name}_{counter}"

        field = {
            "name": field_name,
            "xpath": xpath,
            "context": result.get("context", {}),
            "x": 0,
            "y": 0,
            "width": 100,
            "height": 20,
            "font_family": "Times New Roman",
            "font_size": 12,
            "letter_spacing": 1.9,
            "line_height": 1.0,
            "text_indent": 0.0,
            "horizontal_align": "Слева",
            "vertical_align": "Центр",
            "preview": False,
            "page": self.template_viewer.current_page if hasattr(self.template_viewer, 'current_page') else 0,
        }
        self.fields.append(field)
        self._update_fields_list()
        self.template_viewer.add_field(field)

    def _add_field(self):
        dialog = FieldDialog(self)
        if dialog.exec():
            field_name = dialog.get_field_name()
            if field_name:
                field = {
                    "name": field_name,
                    "xpath": "",
                    "x": 0,
                    "y": 0,
                    "width": 100,
                    "height": 20,
                    "font_family": "Times New Roman",
                    "font_size": 12,
                    "letter_spacing": 1.9,
                    "line_height": 1.0,
                    "text_indent": 0.0,
                    "horizontal_align": "Слева",
                    "vertical_align": "Центр",
                    "preview": False,
                    "page": self.template_viewer.current_page if hasattr(self.template_viewer, 'current_page') else 0,
                }
                self.fields.append(field)
                self.template_viewer.add_field(field)
                self.template_viewer.canvas._save_state()
                self._update_fields_list()

    def _on_field_added(self, field: Dict[str, Any]):
        self.fields.append(field)
        self._update_fields_list()

    def _on_fields_changed(self, fields: list):
        self.fields = fields
        self._update_fields_list()

    def _on_field_deleted(self, index: int):
        # Fields are already removed by the canvas and synced via _on_fields_changed,
        # so just update the UI list without double-popping.
        self._update_fields_list()

    def _on_field_context_menu(self, field_index: int, x: int, y: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        field = self.fields[field_index]
        preview_text = None
        if field.get("preview", False) and self.template_viewer.canvas:
            preview_text = self.template_viewer.canvas._get_preview_text(field)
        else:
            xpath = field.get("xpath", "")
            if xpath and not xpath.startswith(".") and not xpath.startswith("/"):
                preview_text = xpath
            elif self.xml_file_path and xpath:
                try:
                    context = field.get("context")
                    value = XMLDataExtractor.get_value_by_path(
                        self.xml_file_path, xpath, context
                    )
                    if value:
                        preview_text = str(value)
                except:
                    pass
        
        is_date = False
        if preview_text:
            parts = preview_text.split(".")
            if len(parts) == 3:
                try:
                    int(parts[0])
                    int(parts[1])
                    int(parts[2])
                    is_date = True
                except:
                    pass

        menu = QMenu(self)

        replace_action = menu.addAction("Заменить")
        replace_action.triggered.connect(lambda: self._replace_field_xpath(field_index))

        menu.addSeparator()

        rename_action = menu.addAction("Переименовать")
        rename_action.triggered.connect(lambda: self._rename_field(field_index))

        copy_action = menu.addAction("Копировать")
        copy_action.triggered.connect(lambda: self._copy_field(field_index))

        properties_action = menu.addAction("Свойства текста")
        properties_action.triggered.connect(
            lambda: self._edit_field_properties(field_index)
        )

        if is_date:
            menu.addSeparator()
            if field.get("date_split"):
                split_action = menu.addAction("Изменить разделение даты")
            else:
                split_action = menu.addAction("Разделить дату")
            split_action.triggered.connect(lambda: self._split_date(field_index))

        menu.addSeparator()

        delete_action = menu.addAction("Удалить")
        delete_action.triggered.connect(
            lambda: self._delete_field_from_menu(field_index)
        )

        menu.exec(self.mapToGlobal(QPoint(x, y)))

    def _replace_field_xpath(self, field_index: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        field = self.fields[field_index]
        old_xpath = field.get("xpath", "")

        dialog = QDialog(self)
        dialog.setWindowTitle("Заменить XPath поля")
        dialog.setMinimumSize(500, 500)

        layout = QVBoxLayout(dialog)

        label = QLabel(f"Выберите новый XPath для поля '{field.get('name', 'Поле')}':")
        layout.addWidget(label)

        search_layout = QHBoxLayout()
        search_label = QLabel("Поиск:")
        search_layout.addWidget(search_label)

        search_input = QLineEdit()
        search_input.setPlaceholderText("Введите текст для поиска в XML...")
        search_layout.addWidget(search_input)
        layout.addLayout(search_layout)

        results_list = QListWidget()
        results_list.itemDoubleClicked.connect(dialog.accept)
        layout.addWidget(results_list)

        def update_results_list(search_text=""):
            results_list.clear()
            if not self.xml_file_path or not os.path.exists(self.xml_file_path):
                return

            try:
                results = XMLDataExtractor.find_xml_tags_by_text(
                    self.xml_file_path, search_text
                )
                for result in results:
                    item_text = self._format_result_display(result)
                    item = QListWidgetItem(item_text)
                    item.setData(Qt.ItemDataRole.UserRole, result)
                    results_list.addItem(item)
            except Exception as e:
                pass

        def on_search_changed(text):
            update_results_list(text)

        search_input.textChanged.connect(on_search_changed)
        update_results_list()

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        ok_btn = QPushButton("ОК")
        ok_btn.clicked.connect(dialog.accept)
        buttons_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(dialog.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)

        if dialog.exec():
            current_item = results_list.currentItem()
            if current_item:
                result = current_item.data(Qt.ItemDataRole.UserRole)
                if result:
                    new_xpath = result.get("path", "")
                    field["xpath"] = new_xpath
                    field["context"] = result.get("context", {})

                    tag = result.get("tag", "")
                    attr_name = result.get("attribute", "")
                    parent_hint = self._get_parent_hint(result)

                    if attr_name:
                        base_name = f"{tag}_{attr_name}"
                    else:
                        base_name = tag if tag else field.get("name", "Поле")

                    if parent_hint:
                        new_name = f"{parent_hint}_{base_name}"
                    else:
                        new_name = base_name

                    field["name"] = new_name

                    self.template_viewer.canvas.set_fields(self.fields)
                    self._update_fields_list()
                    self.template_viewer.canvas.update()

                    if field.get("preview", False):
                        pass

    def _rename_field(self, field_index: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        field = self.fields[field_index]
        dialog = FieldDialog(self, field["name"])
        if dialog.exec():
            new_name = dialog.get_field_name()
            if new_name:
                field["name"] = new_name
                self._update_fields_list()

    def _copy_field(self, field_index: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        field = self.fields[field_index]
        new_field = {
            "name": f"{field.get('name', 'Поле')}_copy",
            "xpath": field.get("xpath", ""),
            "x": field.get("x", 0) + 20,
            "y": field.get("y", 0) + 20,
            "width": field.get("width", 100),
            "height": field.get("height", 20),
            "font_family": field.get("font_family", "Times New Roman"),
            "font_size": field.get("font_size", 12),
            "letter_spacing": field.get("letter_spacing", 1.9),
            "line_height": field.get("line_height", 1.0),
            "text_indent": field.get("text_indent", 0.0),
            "horizontal_align": field.get("horizontal_align", "Слева"),
            "vertical_align": field.get("vertical_align", "Центр"),
            "preview": field.get("preview", False),
            "page": self.template_viewer.current_page if hasattr(self.template_viewer, 'current_page') else field.get("page", 0),
        }
        if field.get("context"):
            new_field["context"] = field.get("context")
        if field.get("from_markup"):
            new_field["from_markup"] = True
        if field.get("date_split"):
            new_field["date_split"] = field.get("date_split")

        self.fields.append(new_field)
        self.template_viewer.add_field(new_field)
        self._update_fields_list()

    def _edit_field_properties(self, field_index: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        field = self.fields[field_index]
        
        def update_field(properties):
            field["name"] = properties.get("name", field.get("name", ""))
            field.update(properties)
            self._update_fields_list()
            self.template_viewer.canvas.set_fields(self.fields)
            self.template_viewer.canvas.update()
        
        dialog = FieldPropertiesDialog(self, field, update_callback=update_field)
        if dialog.exec():
            field["name"] = dialog.get_field_name()
            properties = dialog.get_properties()
            field.update(properties)
            self._update_fields_list()
            self.template_viewer.canvas.set_fields(self.fields)
            self.template_viewer.canvas.update()

            if field.get("preview", False):
                pass

    def _toggle_preview_all(self):
        if not self.fields:
            return

        has_preview = any(field.get("preview", False) for field in self.fields)
        new_preview_state = not has_preview

        for field in self.fields:
            if field.get("xpath"):
                field["preview"] = new_preview_state

        self._update_fields_list()
        self.template_viewer.canvas.set_fields(self.fields)
        self.template_viewer.canvas.update()

        status = "включен" if new_preview_state else "выключен"

    def _split_date(self, field_index: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        field = self.fields[field_index]
        
        def update_date_split(date_split):
            field["date_split"] = date_split
            self._update_fields_list()
            self.template_viewer.canvas.set_fields(self.fields)
            self.template_viewer.canvas.update()
        
        dialog = DateSplitDialog(self, field, update_callback=update_date_split)
        if dialog.exec():
            date_split = dialog.get_date_split()
            field["date_split"] = date_split
            self._update_fields_list()
            self.template_viewer.canvas.set_fields(self.fields)
            self.template_viewer.canvas.update()

    def _delete_field_from_menu(self, field_index: int):
        if field_index < 0 or field_index >= len(self.fields):
            return

        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить поле '{self.fields[field_index].get('name', 'Поле')}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.fields.pop(field_index)
            self.template_viewer.remove_field(field_index)
            self._update_fields_list()

    def _remove_field(self):
        current_item = self.fields_list.currentItem()
        if current_item:
            index = self.fields_list.row(current_item)
            if 0 <= index < len(self.fields):
                self.fields.pop(index)
                self.template_viewer.remove_field(index)
                self.template_viewer.canvas._save_state()
                self._update_fields_list()

    def _on_field_edit(self, item: QListWidgetItem):
        index = self.fields_list.row(item)
        if 0 <= index < len(self.fields):
            field = self.fields[index]
            dialog = FieldDialog(self, field["name"])
            if dialog.exec():
                new_name = dialog.get_field_name()
                if new_name:
                    field["name"] = new_name
                    self._update_fields_list()

    def _update_fields_list(self):
        self.fields_list.clear()
        for field in self.fields:
            field_name = field["name"]
            if field.get("from_markup"):
                field_name = f"[Разметка] {field_name}"
            if field.get("xpath"):
                field_name = f"{field_name} [XML]"
            self.fields_list.addItem(field_name)

    def _load_markup_from_file(self, file_path: str):
        extracted_fields = MarkupExtractor.extract_markup(file_path)

        if not extracted_fields:
            QMessageBox.information(
                self, "Информация", "Не удалось извлечь разметку из файла."
            )
            return

        existing_count = len(self.fields)
        for i, field in enumerate(extracted_fields):
            field["from_markup"] = True
            if not field.get("name") or not field["name"].strip():
                field["name"] = f"Поле_{existing_count + i + 1}"
            if "font_family" not in field:
                field["font_family"] = "Times New Roman"
            if "font_size" not in field:
                field["font_size"] = 12
            if "horizontal_align" not in field:
                field["horizontal_align"] = "Слева"
            if "vertical_align" not in field:
                field["vertical_align"] = "Центр"
            if "letter_spacing" not in field:
                field["letter_spacing"] = 1.9
            if "line_height" not in field:
                field["line_height"] = 1.0
            if "text_indent" not in field:
                field["text_indent"] = 0.0
            if "preview" not in field:
                field["preview"] = False
            self.fields.append(field)
            self.template_viewer.add_field(field)

        self.template_viewer.canvas._save_state()
        self._update_fields_list()

        QMessageBox.information(
            self,
            "Разметка загружена",
            f"Загружено {len(extracted_fields)} полей из разметки файла.\nВы можете редактировать их при необходимости.",
        )

    def _show_save_success(self, message: str = "Шаблон успешно сохранен"):
        """Show success dialog with OK and Share buttons after template save."""
        FORUM_URL = "https://forum.tax.nalog.ru/index.php?/topic/5133-programma-dlia-prosmotra-i-konvertirovaniia-faj/"

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Успех")
        msg_box.setText(
            f"{message}\n\n"
            "Поделитесь им на форуме forum.tax.nalog.ru/index.php?/topic/5133-programma-dlia-prosmotra-i-konvertirovaniia-faj/"
        )
        msg_box.setIcon(QMessageBox.Icon.Information)

        ok_button = msg_box.addButton("OK", QMessageBox.ButtonRole.AcceptRole)
        share_button = msg_box.addButton(
            "Поделиться", QMessageBox.ButtonRole.ActionRole
        )

        msg_box.exec()

        if msg_box.clickedButton() == share_button:
            webbrowser.open(FORUM_URL)

    def _save_template(self):
        if not self.pdf_path or not os.path.exists(self.pdf_path):
            QMessageBox.warning(self, "Ошибка", "Необходимо загрузить шаблон (PDF/TIF)")
            return

        fields_to_save = (
            self.template_viewer.fields
            if hasattr(self.template_viewer, "fields")
            else self.fields
        )

        template_data = {
            "knd": self.knd,
            "template_path": self.pdf_path,
            "template_type": "pdf" if self.pdf_path.lower().endswith(".pdf") else "tif",
            "fields": fields_to_save,
        }

        if self.template_manager.save_template(self.knd, template_data):
            template_file_path = self.template_manager.paths.get_template_pdf_path(
                self.knd
            )
            if template_data["template_type"] == "tif":
                template_file_path = template_file_path.replace(".pdf", ".tif")

            import shutil

            os.makedirs(os.path.dirname(template_file_path), exist_ok=True)

            if os.path.exists(template_file_path):
                try:
                    if os.path.samefile(self.pdf_path, template_file_path):
                        pass
                    else:
                        os.remove(template_file_path)

                except (OSError, PermissionError):
                    QMessageBox.information(
                        self,
                        "Информация",
                        "Файл шаблона уже существует и открыт.\n"
                        "JSON данные сохранены, но файл шаблона не обновлен.\n"
                        "Закройте файл и сохраните шаблон снова для обновления файла.",
                    )
                    self._show_save_success("Шаблон сохранен (JSON данные обновлены)")
                    self.accept()
                    return

            try:
                shutil.copy2(self.pdf_path, template_file_path)

            except PermissionError as e:
                QMessageBox.information(
                    self,
                    "Информация",
                    "JSON данные шаблона сохранены.\n"
                    "Файл шаблона не обновлен, так как он открыт в программе.\n"
                    "Закройте файл и сохраните шаблон снова для обновления файла.",
                )
            except Exception as e:
                QMessageBox.warning(
                    self, "Ошибка", f"Не удалось скопировать файл шаблона: {str(e)}"
                )
                return

            self._show_save_success()
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось сохранить шаблон")
