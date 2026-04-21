"""
Обработчики событий просмотрщика.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDragEnterEvent, QDropEvent


class ViewerEvents:
    @staticmethod
    def dragEnterEvent(viewer, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    @staticmethod
    def dragMoveEvent(viewer, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    @staticmethod
    def dropEvent(viewer, event: QDropEvent):
        try:
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
                files = [url.toLocalFile() for url in event.mimeData().urls()]
                from .viewer_file_operations import ViewerFileOperations
                ViewerFileOperations.add_images(viewer, files)
        except Exception:
            pass

    @staticmethod
    def toggle_fullscreen(viewer):
        if not hasattr(viewer, "is_fullscreen"):
            viewer.is_fullscreen = False
        viewer.is_fullscreen = not viewer.is_fullscreen
        if viewer.is_fullscreen:
            if not hasattr(viewer, "window_flags"):
                viewer.window_flags = viewer.windowFlags()
            viewer.setWindowFlags(viewer.windowFlags() | Qt.WindowType.FramelessWindowHint)
            viewer.showMaximized()
        else:
            if hasattr(viewer, "window_flags"):
                viewer.setWindowFlags(viewer.window_flags)
            else:
                viewer.setWindowFlags(viewer.windowFlags() & ~Qt.WindowType.FramelessWindowHint)
            viewer.showNormal()

    @staticmethod
    def keyPressEvent(viewer, event):
        if event.key() == Qt.Key.Key_Left:
            from .viewer_navigation import ViewerNavigation
            ViewerNavigation.show_previous_image(viewer)
            event.accept()
        elif event.key() == Qt.Key.Key_Right:
            from .viewer_navigation import ViewerNavigation
            ViewerNavigation.show_next_image(viewer)
            event.accept()
        elif event.key() == Qt.Key.Key_F11:
            ViewerEvents.toggle_fullscreen(viewer)
            event.accept()
        else:
            from .viewer_core import ImageViewerCore
            ImageViewerCore.keyPressEvent(viewer, event)
