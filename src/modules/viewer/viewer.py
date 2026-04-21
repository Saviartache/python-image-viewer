"""
Главный класс просмотрщика изображений — фасад.
"""

from PyQt6.QtGui import QDragEnterEvent, QDropEvent

from .viewer_core import ImageViewerCore
from .viewer_events import ViewerEvents
from .viewer_file_operations import ViewerFileOperations
from .viewer_navigation import ViewerNavigation
from .viewer_print import ViewerPrint
from .viewer_ui import ViewerUI


class ImageViewer(ImageViewerCore):
    """Фасад для просмотрщика изображений."""

    def __init__(self):
        super().__init__()

    def init_ui(self):
        ViewerUI.init_ui(self)

    def update_navigation_buttons(self):
        ViewerUI.update_navigation_buttons(self)

    def update_counter(self):
        ViewerUI.update_counter(self)

    def show_image(self, index):
        ViewerNavigation.show_image(self, index)

    def show_next_image(self):
        ViewerNavigation.show_next_image(self)

    def show_previous_image(self):
        ViewerNavigation.show_previous_image(self)

    def show_files_menu(self, event):
        ViewerNavigation.show_files_menu(self, event)

    def select_images(self):
        ViewerFileOperations.select_images(self)

    def add_images(self, files):
        ViewerFileOperations.add_images(self, files)

    def delete_images(self):
        ViewerFileOperations.delete_images(self)

    def show_image_info(self):
        ViewerFileOperations.show_image_info(self)

    def print_current_image(self):
        ViewerPrint.print_current_image(self)

    def dragEnterEvent(self, event: QDragEnterEvent):
        ViewerEvents.dragEnterEvent(self, event)

    def dragMoveEvent(self, event):
        ViewerEvents.dragMoveEvent(self, event)

    def dropEvent(self, event: QDropEvent):
        ViewerEvents.dropEvent(self, event)

    def keyPressEvent(self, event):
        ViewerEvents.keyPressEvent(self, event)

    def closeEvent(self, event):
        super().closeEvent(event)

    def close(self):
        super().close()
