"""
Виджет отображения изображений и PDF-файлов.
"""

import gc
import os

import fitz
from PyQt6.QtCore import QPoint, QRectF, Qt
from PyQt6.QtGui import (
    QDragEnterEvent, QDropEvent, QPainter, QPixmap, QWheelEvent,
)
from PyQt6.QtWidgets import (
    QGraphicsPixmapItem, QGraphicsScene, QGraphicsView, QPushButton,
)

from config.constants import FileConstants, UIConstants, ViewerConstants
from services.file_detector import get_file_detector


class NavigationButton(QPushButton):
    """Кнопка навигации для просмотрщика."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedWidth(UIConstants.BUTTON_NAV_WIDTH)
        self.raise_()
        self.setStyleSheet(UIConstants.NAV_BUTTON_STYLE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setVisible(True)


class ImageLabel(QGraphicsView):
    """Компонент для отображения изображений и PDF."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._viewer_parent = parent
        self._detector = get_file_detector()

        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
            | QPainter.RenderHint.TextAntialiasing
        )
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.SmartViewportUpdate)
        self.setOptimizationFlags(
            QGraphicsView.OptimizationFlag.DontAdjustForAntialiasing
            | QGraphicsView.OptimizationFlag.DontSavePainterState
        )
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)

        self.zoom_factor = ViewerConstants.ZOOM_FACTOR
        self.min_zoom = ViewerConstants.MIN_ZOOM
        self.max_zoom = ViewerConstants.MAX_ZOOM
        self.current_zoom = 1.0
        self.current_item = None
        self.current_pdf = None
        self.current_rotation = 0
        self.current_page = 0
        self.pages = []

        self.setAcceptDrops(True)
        self._buttons_visible = False

        self.prev_button = NavigationButton(UIConstants.BTN_PREV, self)
        self.next_button = NavigationButton(UIConstants.BTN_NEXT, self)
        self.prev_button.setVisible(True)
        self.next_button.setVisible(True)
        self.prev_button.raise_()
        self.next_button.raise_()

        self.prev_button.clicked.connect(self._on_prev_clicked)
        self.next_button.clicked.connect(self._on_next_clicked)
        self.update_button_positions()

    def _on_prev_clicked(self):
        if hasattr(self.window(), "show_previous_image"):
            self.window().show_previous_image()

    def _on_next_clicked(self):
        if hasattr(self.window(), "show_next_image"):
            self.window().show_next_image()

    def update_button_positions(self):
        if self.width() > 0 and self.height() > 0:
            button_height = self.height()
            self.prev_button.setFixedHeight(button_height)
            self.next_button.setFixedHeight(button_height)
            scrollbar_width = (
                self.verticalScrollBar().width()
                if self.verticalScrollBar().isVisible()
                else 0
            )
            self.prev_button.move(0, 0)
            self.next_button.move(self.width() - self.next_button.width() - scrollbar_width, 0)
            self.prev_button.raise_()
            self.next_button.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_button_positions()
        self.prev_button.raise_()
        self.next_button.raise_()

    def set_file(self, file_path, fit=True):
        self.scene.clear()
        self.current_item = None
        self.current_rotation = 0
        self.current_page = 0
        self.pages = []

        if not file_path:
            return

        parent_widget = self.window()
        saved_rotation = 0
        saved_page_rotations = {}

        if hasattr(parent_widget, "rotation_states") and file_path in parent_widget.rotation_states:
            saved_rotation = parent_widget.rotation_states[file_path]
            self.current_rotation = saved_rotation

        if hasattr(parent_widget, "pdf_page_rotations") and file_path in parent_widget.pdf_page_rotations:
            saved_page_rotations = parent_widget.pdf_page_rotations[file_path]

        if self._detector.is_pdf(file_path):
            doc = None
            try:
                doc = fitz.open(file_path)
                zoom = FileConstants.PDF_RENDER_ZOOM
                mat = fitz.Matrix(zoom, zoom)

                for page_idx, page in enumerate(doc):
                    try:
                        pix = page.get_pixmap(matrix=mat)
                        img_data = pix.tobytes("ppm")
                        pixmap = QPixmap()
                        pixmap.loadFromData(img_data)
                        item = self.scene.addPixmap(pixmap)
                        item.setVisible(False)
                        item.setTransformOriginPoint(pixmap.width() / 2, pixmap.height() / 2)

                        page_rotation = saved_page_rotations.get(page_idx, saved_rotation if saved_rotation != 0 else 0)
                        if page_rotation != 0:
                            item.setRotation(page_rotation)
                        self.pages.append(item)
                    except Exception:
                        continue
            except Exception:
                return
            finally:
                if doc:
                    doc.close()
                    gc.collect()

            if self.pages:
                self.current_item = self.pages[0]
                self.current_item.setVisible(True)
                self.scene.setSceneRect(QRectF(self.current_item.pixmap().rect()))
                self.current_rotation = saved_page_rotations.get(0, saved_rotation)
        else:
            try:
                pixmap = QPixmap(file_path)
                if not pixmap.isNull():
                    self.current_item = self.scene.addPixmap(pixmap)
                    self.pages = [self.current_item]
                    self.current_item.setTransformOriginPoint(pixmap.width() / 2, pixmap.height() / 2)
                    if saved_rotation != 0:
                        self.current_item.setRotation(saved_rotation)
                    self.scene.setSceneRect(QRectF(pixmap.rect()))
                else:
                    return
            except Exception:
                return

        if fit and self.current_item:
            self.fit_in_view()
            self.current_zoom = 1.0

    def next_page(self):
        if len(self.pages) > 1 and self.current_page < len(self.pages) - 1:
            self._save_current_page_rotation()
            self.pages[self.current_page].setVisible(False)
            self.current_page += 1
            self.current_item = self.pages[self.current_page]
            self._restore_current_page_rotation()
            self.current_item.setVisible(True)
            self.scene.setSceneRect(QRectF(self.current_item.pixmap().rect()))
            self.fit_in_view()
            return True
        return False

    def prev_page(self):
        if len(self.pages) > 1 and self.current_page > 0:
            self._save_current_page_rotation()
            self.pages[self.current_page].setVisible(False)
            self.current_page -= 1
            self.current_item = self.pages[self.current_page]
            self._restore_current_page_rotation()
            self.current_item.setVisible(True)
            self.scene.setSceneRect(QRectF(self.current_item.pixmap().rect()))
            self.fit_in_view()
            return True
        return False

    def _save_current_page_rotation(self):
        parent_widget = self.window()
        if (
            hasattr(parent_widget, "current_index")
            and hasattr(parent_widget, "images")
            and 0 <= parent_widget.current_index < len(parent_widget.images)
            and self.current_item is not None
        ):
            current_file = parent_widget.images[parent_widget.current_index]
            if self._detector.is_pdf(current_file) and hasattr(parent_widget, "pdf_page_rotations"):
                if current_file not in parent_widget.pdf_page_rotations:
                    parent_widget.pdf_page_rotations[current_file] = {}
                if self.current_rotation != 0:
                    parent_widget.pdf_page_rotations[current_file][self.current_page] = self.current_rotation

    def _restore_current_page_rotation(self):
        if self.current_item is None:
            return
        parent_widget = self.window()
        if (
            hasattr(parent_widget, "current_index")
            and hasattr(parent_widget, "images")
            and 0 <= parent_widget.current_index < len(parent_widget.images)
        ):
            current_file = parent_widget.images[parent_widget.current_index]
            page_rotation = 0

            if (
                self._detector.is_pdf(current_file)
                and hasattr(parent_widget, "pdf_page_rotations")
                and current_file in parent_widget.pdf_page_rotations
                and self.current_page in parent_widget.pdf_page_rotations[current_file]
            ):
                page_rotation = parent_widget.pdf_page_rotations[current_file][self.current_page]
            elif hasattr(parent_widget, "rotation_states") and current_file in parent_widget.rotation_states:
                page_rotation = parent_widget.rotation_states[current_file]

            if page_rotation != 0:
                pixmap = self.current_item.pixmap()
                self.current_item.setTransformOriginPoint(pixmap.width() / 2, pixmap.height() / 2)
                self.current_item.setRotation(page_rotation)
                self.current_rotation = page_rotation
            else:
                self.current_item.setRotation(0)
                self.current_rotation = 0

    def get_page_count(self):
        return len(self.pages)

    def get_current_page(self):
        return self.current_page + 1

    def fit_in_view(self):
        if not self.scene.items():
            return
        viewport_width = self.viewport().width()
        viewport_height = self.viewport().height()
        scene_rect = self.scene.itemsBoundingRect()
        image_width = scene_rect.width()
        image_height = scene_rect.height()
        scale_width = viewport_width / image_width if image_width > 0 else 1
        scale_height = viewport_height / image_height if image_height > 0 else 1
        scale = min(scale_width, scale_height)
        self.resetTransform()
        self.scale(scale, scale)
        self.current_zoom = scale
        self.centerOn(scene_rect.center())
        self.update()

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Left:
            parent = self.window()
            if hasattr(parent, "show_previous_image"):
                parent.show_previous_image()
            event.accept()
        elif event.key() == Qt.Key.Key_Right:
            parent = self.window()
            if hasattr(parent, "show_next_image"):
                parent.show_next_image()
            event.accept()
        elif event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Plus:
                self.zoom_in()
                event.accept()
            elif event.key() == Qt.Key.Key_Minus:
                self.zoom_out()
                event.accept()
        else:
            super().keyPressEvent(event)

    def zoom_in(self):
        if self.current_zoom < self.max_zoom:
            self.scale(self.zoom_factor, self.zoom_factor)
            self.current_zoom *= self.zoom_factor

    def zoom_out(self):
        if self.current_zoom > self.min_zoom:
            self.scale(1 / self.zoom_factor, 1 / self.zoom_factor)
            self.current_zoom /= self.zoom_factor

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        try:
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
                urls = event.mimeData().urls()
                files = [url.toLocalFile() for url in urls]
                parent = self._viewer_parent or self.window()
                if parent and hasattr(parent, "add_images"):
                    parent.add_images(files)
        except Exception:
            pass

    def _rotate(self, angle):
        if not self.scene.items():
            return
        old_zoom = self.current_zoom
        self.current_rotation = (self.current_rotation + angle) % ViewerConstants.ROTATION_FULL
        for item in self.scene.items():
            if isinstance(item, QGraphicsPixmapItem):
                pixmap = item.pixmap()
                item.setTransformOriginPoint(pixmap.width() / 2, pixmap.height() / 2)
                item.setRotation(self.current_rotation)
        rect = self.scene.itemsBoundingRect()
        self.scene.setSceneRect(rect)
        self.centerOn(rect.center())
        self.fit_in_view()
        self.scale(old_zoom, old_zoom)
        self.current_zoom = old_zoom

        # Сохраняем в родительский виджет
        parent_widget = self.window()
        if (
            hasattr(parent_widget, "current_index")
            and hasattr(parent_widget, "images")
            and 0 <= parent_widget.current_index < len(parent_widget.images)
        ):
            current_file = parent_widget.images[parent_widget.current_index]
            if self._detector.is_pdf(current_file) and hasattr(parent_widget, "pdf_page_rotations"):
                if current_file not in parent_widget.pdf_page_rotations:
                    parent_widget.pdf_page_rotations[current_file] = {}
                parent_widget.pdf_page_rotations[current_file][self.current_page] = self.current_rotation
            elif hasattr(parent_widget, "rotation_states"):
                parent_widget.rotation_states[current_file] = self.current_rotation

    def rotate_left(self):
        self._rotate(-ViewerConstants.ROTATION_STEP)

    def rotate_right(self):
        self._rotate(ViewerConstants.ROTATION_STEP)

    def clear(self):
        if self.scene:
            for item in self.scene.items():
                self.scene.removeItem(item)
            self.scene.clear()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.current_item = None
        self.current_pdf = None
        self.pages = []
        self.current_page = 0
        self.current_zoom = 1.0
        self.current_rotation = 0
        self.resetTransform()
        self.setSceneRect(QRectF())
        self.viewport().update()
        self.update()
