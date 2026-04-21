"""
Менеджер системного трея с анимированным меню.
"""

import math
import random
from typing import Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import QObject, QPoint, QRect, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QAction, QBrush, QColor, QIcon, QLinearGradient,
    QPainter, QPainterPath, QPen, QRegion,
)
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from config.constants import GradientColors, UIConstants


class AnimatedTrayMenu(QMenu):
    """Анимированное меню системного трея."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(
            "AnimatedTrayMenu { background: transparent; border: none; }"
            "AnimatedTrayMenu::item { color: white; }"
            "AnimatedTrayMenu::item:selected { background: rgba(255, 255, 255, 40); }"
            "AnimatedTrayMenu::separator { background: rgba(255, 255, 255, 50); height: 1px; margin: 4px 8px; }"
        )
        self.corner_radius = UIConstants.CORNER_RADIUS

        self.blobs = []
        for _ in range(UIConstants.TRAY_BLOB_COUNT):
            self.blobs.append({
                "x": random.randint(20, 100),
                "y": random.randint(20, 100),
                "size": random.randint(15, 30),
                "speed_x": random.uniform(-0.2, 0.2),
                "speed_y": random.uniform(-0.2, 0.2),
                "color": QColor(
                    random.randint(100, 255), random.randint(100, 200),
                    random.randint(200, 255), random.randint(30, 70),
                ),
            })

        self.particles = []
        for _ in range(UIConstants.TRAY_PARTICLE_COUNT):
            self.particles.append({
                "x": random.randint(0, 150),
                "y": random.randint(0, 150),
                "size": random.uniform(0.5, 1.5),
                "opacity": random.randint(100, 200),
                "speed": random.uniform(0.05, 0.15),
                "flicker_speed": random.uniform(0.5, 1.2),
            })

        self.counter = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(UIConstants.TRAY_ANIMATION_INTERVAL)

    def update_animation(self):
        if not self.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground):
            return
        for blob in self.blobs:
            prev_x, prev_y = blob["x"], blob["y"]
            blob["x"] += blob["speed_x"]
            blob["y"] += blob["speed_y"]
            if blob["x"] < 0 or blob["x"] > self.width():
                blob["speed_x"] *= -1
                blob["x"] = prev_x
            if blob["y"] < 0 or blob["y"] > self.height():
                blob["speed_y"] *= -1
                blob["y"] = prev_y

        for particle in self.particles:
            particle["y"] -= particle["speed"]
            flicker = math.sin(self.counter * particle["flicker_speed"] * 0.05) * 30
            particle["opacity"] = max(100, min(230, 150 + flicker))
            if particle["y"] < 0:
                particle["y"] = self.height()
                particle["x"] = random.randint(0, self.width())

        self.counter += 1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        has_transparency = self.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        if has_transparency:
            clip_path = QPainterPath()
            clip_path.addRoundedRect(
                0, 0, self.width(), self.height(),
                self.corner_radius, self.corner_radius,
            )
            painter.setClipPath(clip_path)

            gradient = QLinearGradient(0, 0, self.width(), self.height())
            gradient.setColorAt(0, QColor(*GradientColors.SPLASH_START, 230))
            gradient.setColorAt(1, QColor(*GradientColors.SPLASH_END, 230))
            painter.setBrush(QBrush(gradient))
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.drawRoundedRect(
                QRect(0, 0, self.width(), self.height()),
                self.corner_radius, self.corner_radius,
            )

            for blob in self.blobs:
                path = QPainterPath()
                pulse = math.sin(self.counter / 10) * 2
                current_size = blob["size"] + pulse
                radial_gradient = QLinearGradient(
                    blob["x"] - current_size / 2, blob["y"] - current_size / 2,
                    blob["x"] + current_size / 2, blob["y"] + current_size / 2,
                )
                radial_gradient.setColorAt(0, QColor(
                    blob["color"].red(), blob["color"].green(),
                    blob["color"].blue(), blob["color"].alpha(),
                ))
                radial_gradient.setColorAt(1, QColor(
                    blob["color"].red(), blob["color"].green(),
                    blob["color"].blue(), 0,
                ))
                path.addEllipse(
                    blob["x"] - current_size / 2, blob["y"] - current_size / 2,
                    current_size, current_size,
                )
                painter.fillPath(path, QBrush(radial_gradient))

            for particle in self.particles:
                color = QColor(255, 255, 255, int(particle["opacity"]))
                painter.setPen(color)
                painter.setBrush(color)
                painter.drawEllipse(
                    QPoint(int(particle["x"]), int(particle["y"])),
                    int(particle["size"]), int(particle["size"]),
                )
        else:
            painter.setBrush(QBrush(QColor("#1E1E2E")))
            painter.setPen(QPen(QColor("#3F3F46"), 1))
            painter.drawRect(0, 0, self.width(), self.height())

        super().paintEvent(event)

    def resizeEvent(self, event):
        path = QPainterPath()
        path.addRoundedRect(
            0, 0, self.width(), self.height(),
            self.corner_radius, self.corner_radius,
        )
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))
        super().resizeEvent(event)

    def addMenu(self, title):
        submenu = AnimatedTrayMenu(self)
        submenu.setTitle(title)
        submenu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        action = self.addAction(title)
        action.setMenu(submenu)
        return submenu


class StandardTrayMenu(QMenu):
    """Стандартное меню без анимации."""
    def __init__(self, parent=None):
        super().__init__(parent)


class TrayManager(QObject):
    """Менеджер системного трея."""
    tray_activated = pyqtSignal(QSystemTrayIcon.ActivationReason)
    action_triggered = pyqtSignal(str)

    def __init__(
        self,
        app_icon: QIcon,
        parent: Optional[QObject] = None,
        menu_items: Optional[List[Tuple[str, str, Optional[str]]]] = None,
        use_animated_menu: bool = False,
    ):
        super().__init__(parent)
        self.app = QApplication.instance()
        self.tray_icon = QSystemTrayIcon(app_icon, parent)
        self.tray_menu = AnimatedTrayMenu() if use_animated_menu else StandardTrayMenu()
        self.actions: Dict[str, QAction] = {}
        self._init_menu(menu_items)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)

    def _init_menu(self, menu_items: Optional[List[Tuple[str, str, Optional[str]]]] = None) -> None:
        if menu_items:
            for item_id, text, tooltip in menu_items:
                if item_id == "separator":
                    self.tray_menu.addSeparator()
                    continue
                action = QAction(text, self.tray_menu)
                if tooltip:
                    action.setToolTip(tooltip)
                action.triggered.connect(
                    lambda checked, item=item_id: self._on_action_triggered(item)
                )
                self.actions[item_id] = action
                self.tray_menu.addAction(action)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        self.tray_activated.emit(reason)

    def _on_action_triggered(self, item_id: str) -> None:
        self.action_triggered.emit(item_id)

    def show(self) -> None:
        self.tray_icon.show()

    def hide(self) -> None:
        self.tray_icon.hide()

    def set_tooltip(self, tooltip: str) -> None:
        self.tray_icon.setToolTip(tooltip)

    def show_message(
        self, title: str, message: str,
        icon: QSystemTrayIcon.MessageIcon = QSystemTrayIcon.MessageIcon.Information,
        timeout: int = 5000,
    ) -> None:
        self.tray_icon.showMessage(title, message, icon, timeout)

    def enable_action(self, item_id: str, enabled: bool = True) -> None:
        if item_id in self.actions:
            self.actions[item_id].setEnabled(enabled)

    def add_custom_action(
        self, text: str, callback: Callable,
        tooltip: Optional[str] = None,
        before_item: Optional[str] = None,
    ) -> QAction:
        action = QAction(text, self.tray_menu)
        if tooltip:
            action.setToolTip(tooltip)
        action.triggered.connect(callback)
        if before_item and before_item in self.actions:
            self.tray_menu.insertAction(self.actions[before_item], action)
        else:
            self.tray_menu.addAction(action)
        return action
