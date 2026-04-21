"""
Модуль для работы с пользовательским интерфейсом просмотрщика.
"""

import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout, QSizePolicy, QTabWidget, QVBoxLayout, QWidget,
)

from config.constants import UIConstants
from services.file_detector import get_file_detector
from services.xml_parser import parse_tax_xml_file
from ui.styles import StyledLabel, ViewerStyles
from ui.widgets.image_label import ImageLabel

_detector = get_file_detector()


class ViewerUI:
    """Управление пользовательским интерфейсом просмотрщика."""

    @staticmethod
    def init_ui(viewer):
        layout = QVBoxLayout()
        layout.setContentsMargins(
            ViewerStyles.PADDING, ViewerStyles.PADDING,
            ViewerStyles.PADDING, ViewerStyles.PADDING,
        )
        layout.setSpacing(ViewerStyles.SPACING)

        viewer.tab_widget = QTabWidget()
        viewer.tab_widget.setTabPosition(QTabWidget.TabPosition.North)
        viewer.tab_widget.setDocumentMode(True)

        regular_tab = QWidget()
        system_tab = QWidget()
        viewer.tax_xml_tab = QWidget()

        regular_layout = QVBoxLayout(regular_tab)
        system_layout = QVBoxLayout(system_tab)
        tax_xml_layout = QVBoxLayout(viewer.tax_xml_tab)

        viewer.regular_image_label = ImageLabel(viewer)
        viewer.system_image_label = ImageLabel(viewer)

        # XML template viewer
        try:
            from modules.viewer.xml import XMLTemplateViewer
            viewer.tax_xml_viewer = XMLTemplateViewer()
        except ImportError:
            from PyQt6.QtWidgets import QTextEdit
            viewer.tax_xml_viewer = QTextEdit()
            viewer.tax_xml_viewer.setReadOnly(True)

        regular_layout.addWidget(viewer.regular_image_label)
        system_layout.addWidget(viewer.system_image_label)
        tax_xml_layout.addWidget(viewer.tax_xml_viewer)

        viewer.tab_widget.addTab(regular_tab, f"{UIConstants.TAB_REGULAR} (0)")
        viewer.tab_widget.addTab(system_tab, f"{UIConstants.TAB_SYSTEM} (0)")

        viewer.tab_widget.currentChanged.connect(
            lambda index: ViewerUI._on_tab_changed(viewer, index)
        )

        layout.addWidget(viewer.tab_widget)

        # Навигация и управление
        counter_layout = QHBoxLayout()

        viewer.rotate_left_btn = ViewerStyles.create_button(UIConstants.BTN_ROTATE_LEFT)
        viewer.rotate_left_btn.setFixedWidth(30)
        viewer.rotate_left_btn.clicked.connect(lambda: viewer.image_label.rotate_left())

        viewer.prev_btn = ViewerStyles.create_button(UIConstants.BTN_PREV)
        viewer.prev_btn.setFixedWidth(30)
        viewer.prev_btn.clicked.connect(viewer.show_previous_image)

        viewer.counter_label = StyledLabel()
        viewer.counter_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        viewer.counter_label.setFixedHeight(30)
        viewer.counter_label.setCursor(Qt.CursorShape.PointingHandCursor)
        viewer.counter_label.mousePressEvent = viewer.show_files_menu

        viewer.next_btn = ViewerStyles.create_button(UIConstants.BTN_NEXT)
        viewer.next_btn.setFixedWidth(30)
        viewer.next_btn.clicked.connect(viewer.show_next_image)

        viewer.rotate_right_btn = ViewerStyles.create_button(UIConstants.BTN_ROTATE_RIGHT)
        viewer.rotate_right_btn.setFixedWidth(30)
        viewer.rotate_right_btn.clicked.connect(lambda: viewer.image_label.rotate_right())

        viewer.info_btn = ViewerStyles.create_button(UIConstants.BTN_INFO)
        viewer.info_btn.setFixedWidth(30)
        viewer.info_btn.setToolTip("Информация о файле")
        viewer.info_btn.clicked.connect(viewer.show_image_info)
        viewer.info_btn.setEnabled(False)

        viewer.fit_btn = ViewerStyles.create_button(UIConstants.BTN_FIT)
        viewer.fit_btn.setFixedWidth(30)
        viewer.fit_btn.setToolTip("Подогнать размер")
        viewer.fit_btn.clicked.connect(lambda: viewer.image_label.fit_in_view())
        viewer.fit_btn.setEnabled(False)

        counter_layout.addWidget(viewer.rotate_left_btn)
        counter_layout.addWidget(viewer.prev_btn)
        counter_layout.addWidget(viewer.counter_label)
        counter_layout.addWidget(viewer.next_btn)
        counter_layout.addWidget(viewer.rotate_right_btn)
        counter_layout.addWidget(viewer.info_btn)
        counter_layout.addWidget(viewer.fit_btn)
        layout.addLayout(counter_layout)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(ViewerStyles.SPACING)

        viewer.select_btn = ViewerStyles.create_button(UIConstants.BTN_SELECT)
        viewer.delete_btn = ViewerStyles.create_button(UIConstants.BTN_DELETE)
        viewer.print_btn = ViewerStyles.create_button(UIConstants.BTN_PRINT)

        viewer.select_btn.clicked.connect(viewer.select_images)
        viewer.delete_btn.clicked.connect(viewer.delete_images)
        viewer.print_btn.clicked.connect(viewer.print_current_image)

        for btn in (viewer.select_btn, viewer.delete_btn, viewer.print_btn):
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        viewer.print_btn.setEnabled(False)

        btn_layout.addWidget(viewer.select_btn)
        btn_layout.addWidget(viewer.delete_btn)
        btn_layout.addWidget(viewer.print_btn)
        layout.addLayout(btn_layout)

        viewer.setAcceptDrops(True)

        ViewerUI.update_navigation_buttons(viewer)
        ViewerUI.update_counter(viewer)
        ViewerUI.update_tab_counters(viewer)

        viewer.setContentLayout(layout)
        viewer.showMaximized()

    @staticmethod
    def _on_tab_changed(viewer, index):
        old_tab = viewer.current_tab

        if (
            old_tab >= 0
            and hasattr(viewer, "image_label")
            and viewer.image_label is not None
            and 0 <= viewer.current_index < len(viewer.images)
        ):
            current_file = viewer.images[viewer.current_index]
            if _detector.is_pdf(current_file):
                viewer.pdf_states[current_file] = viewer.image_label.current_page
                if hasattr(viewer.image_label, "_save_current_page_rotation"):
                    viewer.image_label._save_current_page_rotation()
            elif hasattr(viewer.image_label, "current_rotation") and viewer.image_label.current_rotation != 0:
                viewer.rotation_states[current_file] = viewer.image_label.current_rotation

        viewer.current_tab = index

        if len(viewer.images) > 0:
            if viewer.current_index == -1:
                from .viewer_navigation import ViewerNavigation
                ViewerNavigation.show_image(viewer, 0)
            else:
                ViewerUI.update_navigation_buttons(viewer)
                ViewerUI.update_counter(viewer)
                tab_widget = viewer.tab_widget.widget(index)
                if tab_widget == viewer.tax_xml_tab:
                    ViewerUI._update_xml_viewer(viewer)
        else:
            ViewerUI.update_navigation_buttons(viewer)
            ViewerUI.update_counter(viewer)

    @staticmethod
    def _update_xml_viewer(viewer):
        if not viewer.tax_xml_images or viewer.tax_xml_index < 0:
            viewer.tax_xml_viewer.clear()
            return
        if viewer.tax_xml_index < len(viewer.tax_xml_images):
            current_file = viewer.tax_xml_images[viewer.tax_xml_index]
            viewer.tax_xml_viewer.load_xml_file(current_file)

    @staticmethod
    def update_tab_counters(viewer):
        viewer.tab_widget.setTabText(0, f"{UIConstants.TAB_REGULAR} ({len(viewer.regular_images)})")

        has_invalid = any(
            not _detector.is_system_file(fp) or not _detector.is_pdf(fp)
            for fp in viewer.system_images
        )
        system_text = f"{UIConstants.TAB_SYSTEM} ({len(viewer.system_images)})"
        viewer.tab_widget.setTabText(1, system_text)
        viewer.tab_widget.tabBar().setTabTextColor(
            1, Qt.GlobalColor.red if has_invalid else Qt.GlobalColor.black
        )

        viewer.tab_widget.setTabText(
            2, f"{UIConstants.TAB_TAX_XML} ({len(viewer.tax_xml_images)})"
        )

        if len(viewer.tax_xml_images) > 0:
            if viewer.tab_widget.indexOf(viewer.tax_xml_tab) == -1:
                viewer.tab_widget.addTab(
                    viewer.tax_xml_tab,
                    f"{UIConstants.TAB_TAX_XML} ({len(viewer.tax_xml_images)})",
                )
        else:
            tax_tab_index = viewer.tab_widget.indexOf(viewer.tax_xml_tab)
            if tax_tab_index != -1:
                viewer.tab_widget.removeTab(tax_tab_index)

    @staticmethod
    def update_navigation_buttons(viewer):
        if not hasattr(viewer, "images"):
            return

        has_images = len(viewer.images) > 0
        has_any = (
            len(getattr(viewer, "regular_images", []))
            + len(getattr(viewer, "system_images", []))
            + len(getattr(viewer, "tax_xml_images", []))
        ) > 0

        can_go_prev = False
        can_go_next = False
        is_xml = False

        if has_images and 0 <= viewer.current_index < len(viewer.images):
            current_file = viewer.images[viewer.current_index]
            is_pdf = _detector.is_pdf(current_file)
            is_xml = _detector.is_tax_xml(current_file)

            can_go_prev = viewer.current_index > 0
            can_go_next = viewer.current_index < len(viewer.images) - 1

            if is_pdf and hasattr(viewer, "image_label") and hasattr(viewer.image_label, "current_page"):
                can_go_prev = can_go_prev or viewer.image_label.current_page > 0
                can_go_next = can_go_next or (viewer.image_label.current_page < len(viewer.image_label.pages) - 1)

            if is_xml and hasattr(viewer, "tax_xml_viewer") and viewer.tax_xml_viewer:
                if hasattr(viewer.tax_xml_viewer, "get_current_page") and hasattr(viewer.tax_xml_viewer, "get_page_count"):
                    cp = viewer.tax_xml_viewer.get_current_page() - 1
                    pc = viewer.tax_xml_viewer.get_page_count()
                    can_go_prev = can_go_prev or cp > 0
                    can_go_next = can_go_next or (cp < pc - 1)

        if hasattr(viewer, "prev_btn"):
            viewer.prev_btn.setEnabled(can_go_prev)
        if hasattr(viewer, "next_btn"):
            viewer.next_btn.setEnabled(can_go_next)
        if hasattr(viewer, "delete_btn"):
            viewer.delete_btn.setEnabled(has_any)
        if hasattr(viewer, "print_btn"):
            viewer.print_btn.setEnabled(has_images)
            viewer.print_btn.setText(UIConstants.BTN_PRINT)
        if hasattr(viewer, "info_btn"):
            viewer.info_btn.setEnabled(has_images)
        if hasattr(viewer, "rotate_left_btn"):
            viewer.rotate_left_btn.setEnabled(has_images and not is_xml)
        if hasattr(viewer, "rotate_right_btn"):
            viewer.rotate_right_btn.setEnabled(has_images and not is_xml)
        if hasattr(viewer, "fit_btn"):
            viewer.fit_btn.setEnabled(has_images and not is_xml)

        if hasattr(viewer, "current_tab") and viewer.current_tab != 2 and hasattr(viewer, "image_label"):
            if hasattr(viewer.image_label, "prev_button"):
                viewer.image_label.prev_button.setEnabled(can_go_prev)
                viewer.image_label.prev_button.setVisible(has_images)
            if hasattr(viewer.image_label, "next_button"):
                viewer.image_label.next_button.setEnabled(can_go_next)
                viewer.image_label.next_button.setVisible(has_images)

    @staticmethod
    def update_counter(viewer):
        if viewer.is_processing:
            viewer.counter_label.setText(UIConstants.MSG_PROCESSING)
            viewer.counter_label.setToolTip("")
            return

        if len(viewer.images) > 0:
            current_file = viewer.images[viewer.current_index]
            filename = os.path.basename(current_file)

            if _detector.is_pdf(current_file):
                page_info = f" (стр. {viewer.image_label.get_current_page()} из {viewer.image_label.get_page_count()})"
            elif _detector.is_tax_xml(current_file) and hasattr(viewer, "tax_xml_viewer") and viewer.tax_xml_viewer:
                if hasattr(viewer.tax_xml_viewer, "get_current_page") and hasattr(viewer.tax_xml_viewer, "get_page_count"):
                    pc = viewer.tax_xml_viewer.get_page_count()
                    page_info = f" (стр. {viewer.tax_xml_viewer.get_current_page()} из {pc})" if pc > 1 else ""
                else:
                    page_info = ""
            else:
                page_info = ""

            viewer.counter_label.setText(
                f"{filename}{page_info} ({viewer.current_index + 1} из {len(viewer.images)})"
            )
            viewer.counter_label.setToolTip(UIConstants.MSG_CLICK_TO_VIEW)
        else:
            viewer.counter_label.setText(UIConstants.MSG_NO_IMAGES)
            viewer.counter_label.setToolTip("")
