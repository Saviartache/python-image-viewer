import copy

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)


class FieldDialog(QDialog):
    def __init__(self, parent=None, field_name=""):
        super().__init__(parent)
        self.setWindowTitle("Добавить поле")
        self.setMinimumWidth(300)

        layout = QVBoxLayout(self)

        name_label = QLabel("Название поля:")
        layout.addWidget(name_label)

        self.name_input = QLineEdit(field_name)
        layout.addWidget(self.name_input)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        buttons_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)

    def get_field_name(self) -> str:
        return self.name_input.text().strip()


class FieldPropertiesDialog(QDialog):
    def __init__(self, parent=None, field=None, update_callback=None):
        super().__init__(parent)
        self.setWindowTitle("Свойства поля")
        self.setMinimumWidth(400)
        self.field = field or {}
        self.update_callback = update_callback
        self._updating = False
        self._original_field = copy.deepcopy(self.field) if self.field else {}

        layout = QVBoxLayout(self)

        name_label = QLabel("Название поля:")
        layout.addWidget(name_label)

        self.name_input = QLineEdit(self.field.get("name", ""))
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("Настройки текста:"))

        font_family_layout = QHBoxLayout()
        font_family_layout.addWidget(QLabel("Шрифт:"))
        self.font_family_combo = QComboBox()
        self.font_family_combo.setEditable(True)
        common_fonts = [
            "Times New Roman",
            "Arial",
            "Calibri",
            "Courier New",
            "Verdana",
            "Helvetica",
        ]
        self.font_family_combo.addItems(common_fonts)
        current_font = self.field.get("font_family", "Times New Roman")
        index = self.font_family_combo.findText(current_font)
        if index >= 0:
            self.font_family_combo.setCurrentIndex(index)
        else:
            self.font_family_combo.setCurrentText(current_font)
        font_family_layout.addWidget(self.font_family_combo)
        font_family_layout.addStretch()
        layout.addLayout(font_family_layout)

        font_size_layout = QHBoxLayout()
        font_size_layout.addWidget(QLabel("Размер шрифта:"))
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setMinimum(1)
        self.font_size_spin.setMaximum(100)
        self.font_size_spin.setValue(self.field.get("font_size", 12))
        font_size_layout.addWidget(self.font_size_spin)
        font_size_layout.addStretch()
        layout.addLayout(font_size_layout)

        letter_spacing_layout = QHBoxLayout()
        letter_spacing_layout.addWidget(QLabel("Межбуквенное расстояние:"))
        self.letter_spacing_spin = QDoubleSpinBox()
        self.letter_spacing_spin.setMinimum(-5.0)
        self.letter_spacing_spin.setMaximum(20.0)
        self.letter_spacing_spin.setSingleStep(0.1)
        self.letter_spacing_spin.setValue(self.field.get("letter_spacing", 1.9))
        letter_spacing_layout.addWidget(self.letter_spacing_spin)
        letter_spacing_layout.addStretch()
        layout.addLayout(letter_spacing_layout)

        line_height_layout = QHBoxLayout()
        line_height_layout.addWidget(QLabel("Межстрочное расстояние:"))
        self.line_height_spin = QDoubleSpinBox()
        self.line_height_spin.setMinimum(0.5)
        self.line_height_spin.setMaximum(5.0)
        self.line_height_spin.setSingleStep(0.1)
        self.line_height_spin.setValue(self.field.get("line_height", 1.0))
        line_height_layout.addWidget(self.line_height_spin)
        line_height_layout.addStretch()
        layout.addLayout(line_height_layout)

        text_indent_layout = QHBoxLayout()
        text_indent_layout.addWidget(QLabel("Отступ слева:"))
        self.text_indent_spin = QDoubleSpinBox()
        self.text_indent_spin.setMinimum(0.0)
        self.text_indent_spin.setMaximum(100.0)
        self.text_indent_spin.setSingleStep(0.5)
        self.text_indent_spin.setValue(self.field.get("text_indent", 0.0))
        text_indent_layout.addWidget(self.text_indent_spin)
        text_indent_layout.addStretch()
        layout.addLayout(text_indent_layout)

        layout.addWidget(QLabel("Позиционирование:"))

        horizontal_align_layout = QHBoxLayout()
        horizontal_align_layout.addWidget(QLabel("По горизонтали:"))
        self.horizontal_align_combo = QComboBox()
        self.horizontal_align_combo.addItems(["Слева", "Центр", "Справа"])
        horizontal_align = self.field.get("horizontal_align", "Слева")
        index = self.horizontal_align_combo.findText(horizontal_align)
        if index >= 0:
            self.horizontal_align_combo.setCurrentIndex(index)
        horizontal_align_layout.addWidget(self.horizontal_align_combo)
        horizontal_align_layout.addStretch()
        layout.addLayout(horizontal_align_layout)

        vertical_align_layout = QHBoxLayout()
        vertical_align_layout.addWidget(QLabel("По вертикали:"))
        self.vertical_align_combo = QComboBox()
        self.vertical_align_combo.addItems(["Сверху", "Центр", "Снизу"])
        vertical_align = self.field.get("vertical_align", "Центр")
        index = self.vertical_align_combo.findText(vertical_align)
        if index >= 0:
            self.vertical_align_combo.setCurrentIndex(index)
        vertical_align_layout.addWidget(self.vertical_align_combo)
        vertical_align_layout.addStretch()
        layout.addLayout(vertical_align_layout)

        xpath_layout = QHBoxLayout()
        xpath_layout.addWidget(QLabel("XPath или статичное значение:"))
        self.xpath_input = QLineEdit(self.field.get("xpath", ""))
        self.xpath_input.setPlaceholderText(
            "Введите XPath (начинается с . или /) или статичное значение"
        )
        xpath_layout.addWidget(self.xpath_input)
        layout.addLayout(xpath_layout)

        self.preview_checkbox = QCheckBox("Предпросмотр текста")
        self.preview_checkbox.setChecked(self.field.get("preview", False))
        layout.addWidget(self.preview_checkbox)

        if self.update_callback:
            self.font_family_combo.currentTextChanged.connect(self._on_property_changed)
            self.font_size_spin.valueChanged.connect(self._on_property_changed)
            self.letter_spacing_spin.valueChanged.connect(self._on_property_changed)
            self.line_height_spin.valueChanged.connect(self._on_property_changed)
            self.text_indent_spin.valueChanged.connect(self._on_property_changed)
            self.horizontal_align_combo.currentTextChanged.connect(self._on_property_changed)
            self.vertical_align_combo.currentTextChanged.connect(self._on_property_changed)
            self.name_input.textChanged.connect(self._on_property_changed)
            self.xpath_input.textChanged.connect(self._on_property_changed)
            self.preview_checkbox.stateChanged.connect(self._on_property_changed)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        buttons_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)

        layout.addLayout(buttons_layout)
    
    def _on_property_changed(self):
        if self._updating or not self.update_callback:
            return
        try:
            from PyQt6.QtCore import QTimer
            if not hasattr(self, '_update_timer'):
                self._update_timer = QTimer()
                self._update_timer.setSingleShot(True)
                self._update_timer.timeout.connect(self._apply_property_changes)
            self._update_timer.stop()
            self._update_timer.start(50)
        except Exception:
            self._apply_property_changes()
    
    def _apply_property_changes(self):
        if self._updating or not self.update_callback:
            return
        try:
            properties = self.get_properties()
            field_name = self.get_field_name()
            if field_name:
                properties["name"] = field_name
            self.update_callback(properties)
        except Exception:
            pass

    def get_field_name(self) -> str:
        return self.name_input.text().strip()

    def get_properties(self) -> dict:
        return {
            "font_family": self.font_family_combo.currentText(),
            "font_size": self.font_size_spin.value(),
            "letter_spacing": self.letter_spacing_spin.value(),
            "line_height": self.line_height_spin.value(),
            "text_indent": self.text_indent_spin.value(),
            "horizontal_align": self.horizontal_align_combo.currentText(),
            "vertical_align": self.vertical_align_combo.currentText(),
            "preview": self.preview_checkbox.isChecked(),
            "xpath": self.xpath_input.text().strip(),
        }


class DateSplitDialog(QDialog):
    def __init__(self, parent=None, field=None, update_callback=None):
        super().__init__(parent)
        self.setWindowTitle("Разделить дату")
        self.setMinimumWidth(400)
        self.field = field or {}
        self.update_callback = update_callback
        self._updating = False
        self._original_date_split = copy.deepcopy(self.field.get("date_split", {})) if self.field else {}
        
        layout = QVBoxLayout(self)
        
        info_label = QLabel("Дата будет разделена на три части (день, месяц, год) с настраиваемыми отступами между ними.")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        layout.addWidget(QLabel("Отступы между частями даты:"))
        
        spacing1_layout = QHBoxLayout()
        spacing1_layout.addWidget(QLabel("Отступ между днем и месяцем:"))
        self.spacing1_spin = QDoubleSpinBox()
        self.spacing1_spin.setMinimum(0.0)
        self.spacing1_spin.setMaximum(100.0)
        self.spacing1_spin.setSingleStep(0.5)
        date_split = self.field.get("date_split", {})
        self.spacing1_spin.setValue(date_split.get("spacing1", 5.0))
        spacing1_layout.addWidget(self.spacing1_spin)
        spacing1_layout.addStretch()
        layout.addLayout(spacing1_layout)
        
        spacing2_layout = QHBoxLayout()
        spacing2_layout.addWidget(QLabel("Отступ между месяцем и годом:"))
        self.spacing2_spin = QDoubleSpinBox()
        self.spacing2_spin.setMinimum(0.0)
        self.spacing2_spin.setMaximum(100.0)
        self.spacing2_spin.setSingleStep(0.5)
        self.spacing2_spin.setValue(date_split.get("spacing2", 5.0))
        spacing2_layout.addWidget(self.spacing2_spin)
        spacing2_layout.addStretch()
        layout.addLayout(spacing2_layout)
        
        if self.update_callback:
            self.spacing1_spin.valueChanged.connect(self._on_spacing_changed)
            self.spacing2_spin.valueChanged.connect(self._on_spacing_changed)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        buttons_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self._on_cancel)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
    
    def _on_cancel(self):
        if self.update_callback:
            self._updating = True
            try:
                self.update_callback(self._original_date_split)
            finally:
                self._updating = False
        self.reject()
    
    def _on_spacing_changed(self):
        if self._updating or not self.update_callback:
            return
        try:
            from PyQt6.QtCore import QTimer
            if not hasattr(self, '_update_timer'):
                self._update_timer = QTimer()
                self._update_timer.setSingleShot(True)
                self._update_timer.timeout.connect(self._apply_spacing_changes)
            self._update_timer.stop()
            self._update_timer.start(50)
        except Exception:
            self._apply_spacing_changes()
    
    def _apply_spacing_changes(self):
        if self._updating or not self.update_callback:
            return
        try:
            date_split = self.get_date_split()
            self.update_callback(date_split)
        except Exception:
            pass
    
    def get_date_split(self) -> dict:
        return {
            "spacing1": self.spacing1_spin.value(),
            "spacing2": self.spacing2_spin.value(),
        }
