"""
Навигация по изображениям и файлам.
"""

import os
from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from config.constants import FileConstants
from services.file_detector import get_file_detector

_detector = get_file_detector()


class ViewerNavigation:
    @staticmethod
    def show_image(viewer, index):
        if 0 <= index < len(viewer.images):
            viewer.current_index = index
            file_path = viewer.images[index]

            if _detector.is_tax_xml(file_path):
                if viewer.current_tab == 2:
                    from .viewer_ui import ViewerUI
                    ViewerUI._update_xml_viewer(viewer)
            else:
                viewer.image_label.set_file(file_path, fit=True)
                if _detector.is_pdf(file_path) and file_path in viewer.pdf_states:
                    saved_page = viewer.pdf_states[file_path]
                    while viewer.image_label.current_page < saved_page:
                        viewer.image_label.next_page()

            from .viewer_ui import ViewerUI
            ViewerUI.update_navigation_buttons(viewer)
            ViewerUI.update_counter(viewer)

    @staticmethod
    def show_next_image(viewer):
        if viewer.images and _detector.is_tax_xml(viewer.images[viewer.current_index]):
            current_file = viewer.images[viewer.current_index]
            if hasattr(viewer, "tax_xml_viewer") and viewer.tax_xml_viewer:
                if viewer.tax_xml_viewer.next_page():
                    viewer.pdf_states[current_file] = viewer.tax_xml_viewer.get_current_page() - 1
                    from .viewer_ui import ViewerUI
                    ViewerUI.update_counter(viewer)
                    ViewerUI.update_navigation_buttons(viewer)
                    return
            if viewer.current_index < len(viewer.images) - 1:
                ViewerNavigation.show_image(viewer, viewer.current_index + 1)
            return

        if viewer.images and _detector.is_pdf(viewer.images[viewer.current_index]):
            current_file = viewer.images[viewer.current_index]
            if viewer.image_label.next_page():
                viewer.pdf_states[current_file] = viewer.image_label.current_page
                from .viewer_ui import ViewerUI
                ViewerUI.update_counter(viewer)
                ViewerUI.update_navigation_buttons(viewer)
                return

        if viewer.current_index < len(viewer.images) - 1:
            current_file = viewer.images[viewer.current_index]
            if _detector.is_pdf(current_file) and hasattr(viewer.image_label, "_save_current_page_rotation"):
                viewer.image_label._save_current_page_rotation()
            if _detector.is_pdf(current_file):
                viewer.pdf_states[current_file] = viewer.image_label.current_page
            if hasattr(viewer.image_label, "current_rotation") and viewer.image_label.current_rotation != 0:
                viewer.rotation_states[current_file] = viewer.image_label.current_rotation
            ViewerNavigation.show_image(viewer, viewer.current_index + 1)

    @staticmethod
    def show_previous_image(viewer):
        if viewer.images and _detector.is_tax_xml(viewer.images[viewer.current_index]):
            current_file = viewer.images[viewer.current_index]
            if hasattr(viewer, "tax_xml_viewer") and viewer.tax_xml_viewer:
                if viewer.tax_xml_viewer.prev_page():
                    viewer.pdf_states[current_file] = viewer.tax_xml_viewer.get_current_page() - 1
                    from .viewer_ui import ViewerUI
                    ViewerUI.update_counter(viewer)
                    ViewerUI.update_navigation_buttons(viewer)
                    return
                elif viewer.current_index > 0:
                    ViewerNavigation.show_image(viewer, viewer.current_index - 1)
            elif viewer.current_index > 0:
                ViewerNavigation.show_image(viewer, viewer.current_index - 1)
            return

        if viewer.images and _detector.is_pdf(viewer.images[viewer.current_index]):
            current_file = viewer.images[viewer.current_index]
            if viewer.image_label.prev_page():
                viewer.pdf_states[current_file] = viewer.image_label.current_page
                from .viewer_ui import ViewerUI
                ViewerUI.update_counter(viewer)
                ViewerUI.update_navigation_buttons(viewer)
                return
            elif viewer.current_index > 0:
                if hasattr(viewer.image_label, "_save_current_page_rotation"):
                    viewer.image_label._save_current_page_rotation()
                viewer.pdf_states[current_file] = viewer.image_label.current_page
                if hasattr(viewer.image_label, "current_rotation") and viewer.image_label.current_rotation != 0:
                    viewer.rotation_states[current_file] = viewer.image_label.current_rotation
                ViewerNavigation.show_image(viewer, viewer.current_index - 1)
        elif viewer.current_index > 0:
            current_file = viewer.images[viewer.current_index]
            if _detector.is_pdf(current_file) and hasattr(viewer.image_label, "_save_current_page_rotation"):
                viewer.image_label._save_current_page_rotation()
            if hasattr(viewer.image_label, "current_rotation") and viewer.image_label.current_rotation != 0:
                viewer.rotation_states[current_file] = viewer.image_label.current_rotation
            ViewerNavigation.show_image(viewer, viewer.current_index - 1)

    @staticmethod
    def show_files_menu(viewer, event):
        if not viewer.images:
            return

        dialog = QDialog(viewer)
        dialog.setWindowTitle("Список файлов")
        dialog.setMinimumWidth(800)
        dialog.setMinimumHeight(600)
        dialog.setModal(True)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)

        search_layout = QHBoxLayout()
        search_label = QLabel("Поиск:")
        search_input = QLineEdit()
        search_input.setPlaceholderText("Введите текст для поиска...")
        search_layout.addWidget(search_label)
        search_layout.addWidget(search_input)
        top_layout.addLayout(search_layout, 3)

        goto_layout = QHBoxLayout()
        goto_label = QLabel("Перейти к №:")
        goto_input = QLineEdit()
        goto_input.setPlaceholderText("Введите номер...")
        goto_input.setFixedWidth(100)
        goto_button = QPushButton("ПЕРЕЙТИ")
        goto_button.setFixedWidth(80)
        goto_button.setFixedHeight(30)
        goto_layout.addWidget(goto_label)
        goto_layout.addWidget(goto_input)
        goto_layout.addWidget(goto_button)
        top_layout.addLayout(goto_layout, 1)
        layout.addLayout(top_layout)

        file_extensions = {}
        for fp in viewer.images:
            ext = os.path.splitext(fp)[1].lower()
            if ext:
                file_extensions[ext] = file_extensions.get(ext, 0) + 1

        filter_sort_layout = QHBoxLayout()
        filter_sort_layout.setSpacing(10)
        filter_label = QLabel("Фильтр:")
        filter_sort_layout.addWidget(filter_label)

        filter_scroll_area = QScrollArea()
        filter_scroll_area.setWidgetResizable(True)
        filter_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        filter_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        filter_scroll_area.setMaximumHeight(40)

        filter_widget = QWidget()
        filter_layout = QHBoxLayout(filter_widget)
        filter_layout.setSpacing(5)
        filter_layout.setContentsMargins(5, 0, 5, 0)

        all_button = QPushButton("ВСЕ")
        all_button.setCheckable(True)
        all_button.setChecked(True)
        all_button.setFixedHeight(30)
        filter_layout.addWidget(all_button)
        filter_buttons = {"all": all_button}

        for ext, count in sorted(file_extensions.items(), key=lambda x: x[1], reverse=True):
            ext_button = QPushButton(f"{ext[1:].upper()} ({count})")
            ext_button.setCheckable(True)
            ext_button.setFixedHeight(30)
            filter_layout.addWidget(ext_button)
            filter_buttons[ext] = ext_button
        filter_layout.addStretch()

        filter_scroll_area.setWidget(filter_widget)
        filter_sort_layout.addWidget(filter_scroll_area, 3)

        sort_combo = QComboBox()
        for item in ("По номеру (возр.)", "По номеру (убыв.)", "По имени (А-Я)", "По имени (Я-А)",
                      "По типу файла", "По размеру (возр.)", "По размеру (убыв.)", "По дате (новые)", "По дате (старые)"):
            sort_combo.addItem(item)
        filter_sort_layout.addWidget(QLabel("Сортировка:"))
        filter_sort_layout.addWidget(sort_combo, 1)
        layout.addLayout(filter_sort_layout)

        info_label = QLabel(f"Всего файлов: {len(viewer.images)}")
        layout.addWidget(info_label)

        central_layout = QHBoxLayout()
        central_layout.setSpacing(10)
        file_list = QListWidget()
        file_list.setAlternatingRowColors(False)
        file_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

        preview_frame = QFrame()
        preview_frame.setFrameShape(QFrame.Shape.StyledPanel)
        preview_frame.setMinimumWidth(300)
        preview_layout = QVBoxLayout(preview_frame)
        preview_layout.setContentsMargins(10, 10, 10, 10)
        preview_layout.setSpacing(10)

        preview_header = QLabel("Предпросмотр")
        preview_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_header.setProperty("class", "h4")
        preview_layout.addWidget(preview_header)

        preview_image = QLabel()
        preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_image.setMinimumHeight(200)
        preview_layout.addWidget(preview_image)

        file_info = QLabel()
        file_info.setAlignment(Qt.AlignmentFlag.AlignLeft)
        file_info.setWordWrap(True)
        file_info.setTextFormat(Qt.TextFormat.RichText)
        preview_layout.addWidget(file_info)

        central_layout.addWidget(file_list, 3)
        central_layout.addWidget(preview_frame, 2)
        layout.addLayout(central_layout)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        open_button = QPushButton("ОТКРЫТЬ")
        open_button.setFixedHeight(30)
        cancel_button = QPushButton("ОТМЕНА")
        cancel_button.setFixedHeight(30)
        button_layout.addStretch()
        button_layout.addWidget(open_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

        for i, fp in enumerate(viewer.images):
            filename = os.path.basename(fp)
            file_ext = os.path.splitext(fp)[1].lower()
            file_size = os.path.getsize(fp) if os.path.exists(fp) else 0
            file_date = os.path.getmtime(fp) if os.path.exists(fp) else 0
            text = f"{i + 1}. {filename} ({file_ext[1:].upper()})" if file_ext else f"{i + 1}. {filename}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, i)
            item.setData(Qt.ItemDataRole.UserRole + 1, file_ext)
            item.setData(Qt.ItemDataRole.UserRole + 2, filename)
            item.setData(Qt.ItemDataRole.UserRole + 3, file_size)
            item.setData(Qt.ItemDataRole.UserRole + 4, file_date)
            item.setData(Qt.ItemDataRole.UserRole + 5, fp)
            if i == viewer.current_index:
                item.setSelected(True)
                file_list.scrollToItem(item)
            file_list.addItem(item)

        def on_item_double_clicked(item):
            ViewerNavigation.show_image(viewer, item.data(Qt.ItemDataRole.UserRole))
            dialog.accept()

        def on_open_clicked():
            selected = file_list.selectedItems()
            if selected:
                ViewerNavigation.show_image(viewer, selected[0].data(Qt.ItemDataRole.UserRole))
            dialog.accept()

        def on_search_text_changed(text):
            apply_filters(text)

        def on_goto_clicked():
            try:
                number = int(goto_input.text())
                if 1 <= number <= len(viewer.images):
                    for i in range(file_list.count()):
                        item = file_list.item(i)
                        if not item.isHidden() and item.text().startswith(f"{number}. "):
                            file_list.setCurrentItem(item)
                            file_list.scrollToItem(item)
                            break
            except ValueError:
                pass

        def apply_filters(search_text=""):
            active_filters = [ft for ft, btn in filter_buttons.items() if btn.isChecked() and ft != "all"]
            show_all = filter_buttons["all"].isChecked() or not active_filters
            visible_count = 0
            for i in range(file_list.count()):
                item = file_list.item(i)
                type_match = show_all or item.data(Qt.ItemDataRole.UserRole + 1) in active_filters
                search_match = not search_text or search_text.lower() in item.text().lower()
                item.setHidden(not (type_match and search_match))
                if not item.isHidden():
                    visible_count += 1
            info_label.setText(f"Показано: {visible_count} из {len(viewer.images)}")

        def on_filter_toggled():
            sender = dialog.sender()
            if sender == filter_buttons["all"] and sender.isChecked():
                for ft, btn in filter_buttons.items():
                    if ft != "all":
                        btn.blockSignals(True)
                        btn.setChecked(False)
                        btn.blockSignals(False)
            elif sender != filter_buttons["all"] and sender.isChecked():
                filter_buttons["all"].blockSignals(True)
                filter_buttons["all"].setChecked(False)
                filter_buttons["all"].blockSignals(False)
            if not any(btn.isChecked() for ft, btn in filter_buttons.items() if ft != "all"):
                filter_buttons["all"].blockSignals(True)
                filter_buttons["all"].setChecked(True)
                filter_buttons["all"].blockSignals(False)
            apply_filters(search_input.text())

        def on_sort_changed(index):
            items = [file_list.takeItem(0) for _ in range(file_list.count())]
            sort_keys = {
                0: lambda x: x.data(Qt.ItemDataRole.UserRole),
                1: lambda x: x.data(Qt.ItemDataRole.UserRole),
                2: lambda x: x.data(Qt.ItemDataRole.UserRole + 2).lower(),
                3: lambda x: x.data(Qt.ItemDataRole.UserRole + 2).lower(),
                4: lambda x: x.data(Qt.ItemDataRole.UserRole + 1),
                5: lambda x: x.data(Qt.ItemDataRole.UserRole + 3),
                6: lambda x: x.data(Qt.ItemDataRole.UserRole + 3),
                7: lambda x: x.data(Qt.ItemDataRole.UserRole + 4),
                8: lambda x: x.data(Qt.ItemDataRole.UserRole + 4),
            }
            reverse = index in (1, 3, 6, 7)
            items.sort(key=sort_keys.get(index, sort_keys[0]), reverse=reverse)
            for item in items:
                file_list.addItem(item)
            for i in range(file_list.count()):
                item = file_list.item(i)
                if item.data(Qt.ItemDataRole.UserRole) == viewer.current_index:
                    item.setSelected(True)
                    file_list.scrollToItem(item)
                    break

        def on_item_selection_changed():
            selected = file_list.selectedItems()
            if not selected:
                preview_image.clear()
                file_info.setText("")
                return
            item = selected[0]
            fp = item.data(Qt.ItemDataRole.UserRole + 5)
            ext = item.data(Qt.ItemDataRole.UserRole + 1)
            size = item.data(Qt.ItemDataRole.UserRole + 3)
            date = item.data(Qt.ItemDataRole.UserRole + 4)

            size_str = f"{size} байт" if size < 1024 else (f"{size / 1024:.1f} КБ" if size < 1024 * 1024 else f"{size / (1024 * 1024):.1f} МБ")
            date_str = datetime.fromtimestamp(date).strftime("%d.%m.%Y %H:%M:%S")

            info_text = f"<b>Имя файла:</b> {os.path.basename(fp)}<br>"
            info_text += f"<b>Тип:</b> {ext[1:].upper() if ext else 'Неизвестный'}<br>"
            info_text += f"<b>Размер:</b> {size_str}<br>"
            info_text += f"<b>Дата изменения:</b> {date_str}<br>"
            file_info.setText(info_text)

            if os.path.exists(fp) and ext.lower() in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff"):
                try:
                    pixmap = QPixmap(fp)
                    if not pixmap.isNull():
                        pixmap = pixmap.scaled(
                            preview_image.width() - 20, preview_image.height() - 20,
                            Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
                        )
                        preview_image.setPixmap(pixmap)
                    else:
                        preview_image.setText("Ошибка загрузки")
                except Exception:
                    preview_image.setText("Ошибка загрузки")
            elif ext.lower() == ".xml":
                preview_image.setText("XML документ")
            elif ext.lower() == ".pdf":
                preview_image.setText("PDF документ")
            else:
                preview_image.setText("Предпросмотр недоступен")

        file_list.itemDoubleClicked.connect(on_item_double_clicked)
        file_list.itemSelectionChanged.connect(on_item_selection_changed)
        open_button.clicked.connect(on_open_clicked)
        cancel_button.clicked.connect(dialog.reject)
        search_input.textChanged.connect(on_search_text_changed)
        goto_button.clicked.connect(on_goto_clicked)
        goto_input.returnPressed.connect(on_goto_clicked)
        sort_combo.currentIndexChanged.connect(on_sort_changed)
        for btn in filter_buttons.values():
            btn.toggled.connect(on_filter_toggled)
        if file_list.selectedItems():
            on_item_selection_changed()
        dialog.exec()
