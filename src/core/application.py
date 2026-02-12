"""
Главный контроллер приложения.
Управляет жизненным циклом: инициализация, трей, завершение.
"""

import sys

from PyQt6.QtCore import QObject
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication

from config.constants import AppConstants
from infrastructure.paths import AppPaths
from infrastructure.resources import get_app_icon
from modules.viewer.main import run_viewer
from ui.tray.tray_manager import TrayManager


class TrayMenuItems:
    """Идентификаторы элементов меню трея."""
    OPEN = "open"
    EXIT = "exit"


def create_tray(app_icon, parent=None):
    """Создать и настроить системный трей."""
    tray_manager = TrayManager(app_icon, parent, [], use_animated_menu=True)
    tray_manager.set_tooltip(AppConstants.APP_NAME)

    tray_manager.tray_menu.clear()
    tray_manager.actions.clear()

    open_action = QAction("Просмотр изображений", tray_manager.tray_menu)
    open_action.setToolTip("Открыть главное окно приложения")
    open_action.triggered.connect(
        lambda: handle_tray_action(TrayMenuItems.OPEN, tray_manager)
    )
    tray_manager.tray_menu.addAction(open_action)
    tray_manager.actions[TrayMenuItems.OPEN] = open_action

    tray_manager.tray_menu.addSeparator()

    exit_action = QAction("Выход", tray_manager.tray_menu)
    exit_action.setToolTip("Завершить работу приложения")
    exit_action.triggered.connect(
        lambda: handle_tray_action(TrayMenuItems.EXIT, tray_manager)
    )
    tray_manager.tray_menu.addAction(exit_action)
    tray_manager.actions[TrayMenuItems.EXIT] = exit_action

    tray_manager.show()
    return tray_manager


def handle_tray_action(action_type, tray_manager, app=None):
    """Обработка действий из контекстного меню трея."""
    if action_type == TrayMenuItems.EXIT:
        app = app or QApplication.instance()
        if app:
            cleanup_resources(tray_manager, app)
            QApplication.closeAllWindows()
            QApplication.processEvents()
            app.quit()
    elif action_type == TrayMenuItems.OPEN:
        run_viewer()


def cleanup_resources(tray_manager, app):
    """Очистка ресурсов при завершении."""
    try:
        QApplication.closeAllWindows()
        QApplication.processEvents()
    except Exception:
        pass

    if tray_manager:
        try:
            tray_manager.hide()
            tray_manager.deleteLater()
        except Exception:
            pass

    QApplication.processEvents()


class ApplicationController(QObject):
    """Главный контроллер приложения."""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.app.setQuitOnLastWindowClosed(False)
        self.tray_manager = None

    def start(self):
        """Инициализация и запуск приложения."""
        # Создание директорий
        paths = AppPaths()
        paths.initialize()

        # Установка иконки
        app_icon = get_app_icon()
        self.app.setWindowIcon(app_icon)

        # Настройка трея
        self.tray_manager = create_tray(app_icon, self)

        self.app.aboutToQuit.connect(self.cleanup)

    def cleanup(self):
        """Очистка ресурсов."""
        cleanup_resources(self.tray_manager, self.app)
        self.tray_manager = None


def run_app():
    """Точка входа приложения."""
    app = QApplication(sys.argv)
    controller = ApplicationController(app)
    controller.start()
    sys.exit(app.exec())
