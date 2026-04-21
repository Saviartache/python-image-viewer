"""
Базовый класс просмотрщика изображений — состояние и свойства.
"""

from infrastructure.file_tracker import get_file_tracker
from ui.styles import StyledWidget
from config.constants import AppConstants


class ImageViewerCore(StyledWidget):
    """Ядро просмотрщика: управление состоянием."""

    def __init__(self):
        super().__init__(title=AppConstants.WINDOW_TITLE_VIEWER)

        self.regular_images = []
        self.system_images = []
        self.tax_xml_images = []

        self.regular_index = -1
        self.system_index = -1
        self.tax_xml_index = -1

        self.regular_pdf_states = {}
        self.system_pdf_states = {}
        self.tax_xml_pdf_states = {}

        self.regular_rotation_states = {}
        self.system_rotation_states = {}
        self.tax_xml_rotation_states = {}

        self.regular_pdf_page_rotations = {}
        self.system_pdf_page_rotations = {}
        self.tax_xml_pdf_page_rotations = {}

        self.is_processing = False
        self.current_tab = 0

        self.tab_widget = None
        self.regular_image_label = None
        self.system_image_label = None
        self.tax_xml_image_label = None
        self.counter_label = None
        self.prev_btn = None
        self.next_btn = None
        self.rotate_left_btn = None
        self.rotate_right_btn = None
        self.info_btn = None
        self.fit_btn = None
        self.select_btn = None
        self.delete_btn = None
        self.print_btn = None

        self.init_ui()

    @property
    def images(self):
        if self.current_tab == 0:
            return self.regular_images
        elif self.current_tab == 1:
            return self.system_images
        return self.tax_xml_images

    @property
    def current_index(self):
        if self.current_tab == 0:
            return self.regular_index
        elif self.current_tab == 1:
            return self.system_index
        return self.tax_xml_index

    @current_index.setter
    def current_index(self, value):
        if self.current_tab == 0:
            self.regular_index = value
        elif self.current_tab == 1:
            self.system_index = value
        else:
            self.tax_xml_index = value

    @property
    def pdf_states(self):
        if self.current_tab == 0:
            return self.regular_pdf_states
        elif self.current_tab == 1:
            return self.system_pdf_states
        return self.tax_xml_pdf_states

    @property
    def rotation_states(self):
        if self.current_tab == 0:
            return self.regular_rotation_states
        elif self.current_tab == 1:
            return self.system_rotation_states
        return self.tax_xml_rotation_states

    @property
    def pdf_page_rotations(self):
        if self.current_tab == 0:
            return self.regular_pdf_page_rotations
        elif self.current_tab == 1:
            return self.system_pdf_page_rotations
        return self.tax_xml_pdf_page_rotations

    @property
    def image_label(self):
        if self.current_tab == 0:
            return self.regular_image_label
        elif self.current_tab == 1:
            return self.system_image_label
        return self.tax_xml_image_label

    def _clear_all_state(self):
        """Очищает все состояние."""
        for attr in (
            "regular_images", "system_images", "tax_xml_images",
        ):
            getattr(self, attr).clear() if hasattr(self, attr) else None

        self.regular_index = self.system_index = self.tax_xml_index = -1

        for attr in (
            "regular_pdf_states", "system_pdf_states", "tax_xml_pdf_states",
            "regular_rotation_states", "system_rotation_states", "tax_xml_rotation_states",
            "regular_pdf_page_rotations", "system_pdf_page_rotations", "tax_xml_pdf_page_rotations",
        ):
            getattr(self, attr, {}).clear() if hasattr(self, attr) else None

    def closeEvent(self, event):
        try:
            get_file_tracker().clear_all()
            self._clear_all_state()
            for label_attr in ("regular_image_label", "system_image_label", "tax_xml_image_label"):
                label = getattr(self, label_attr, None)
                if label and hasattr(label, "clear"):
                    label.clear()
        except Exception:
            pass
        event.accept()

    def close(self):
        self._clear_all_state()
        for label_attr in ("regular_image_label", "system_image_label", "tax_xml_image_label"):
            label = getattr(self, label_attr, None)
            if label and hasattr(label, "clear"):
                label.clear()
        super().close()

    def clear_images(self):
        self._clear_all_state()
        if hasattr(self, "regular_image_label"):
            self.regular_image_label.clear()
        if hasattr(self, "system_image_label"):
            self.system_image_label.clear()
        if hasattr(self, "tax_xml_viewer") and hasattr(self.tax_xml_viewer, "clear"):
            self.tax_xml_viewer.clear()
        from .viewer_ui import ViewerUI
        ViewerUI.update_tab_counters(self)
        ViewerUI.update_navigation_buttons(self)
