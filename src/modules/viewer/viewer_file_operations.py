"""
Операции с файлами просмотрщика.
"""

import gc
import os

from PyQt6.QtWidgets import QApplication, QFileDialog

from config.constants import FileConstants
from services.image_processor import cleanup_temp_files, get_image_processor
from ui.widgets.image_info import ImageInfoDialog


class ViewerFileOperations:
    @staticmethod
    def select_images(viewer):
        files, _ = QFileDialog.getOpenFileNames(
            viewer, "Выберите файл", "", FileConstants.FILE_DIALOG_FILTER,
        )
        if files:
            ViewerFileOperations.add_images(viewer, files)

    @staticmethod
    def add_images(viewer, files):
        try:
            if not files:
                return
            viewer.setEnabled(False)
            viewer.is_processing = True
            viewer.counter_label.setText("Подготовка к обработке...")
            viewer.select_btn.setEnabled(False)
            viewer.delete_btn.setEnabled(False)
            viewer.print_btn.setEnabled(False)
            QApplication.processEvents()

            try:
                processor = get_image_processor()
                processor.progress.progress.connect(
                    lambda c, t: ViewerFileOperations._update_progress(viewer, c, t)
                )
                processor.progress.finished.connect(
                    lambda: ViewerFileOperations._processing_finished(viewer)
                )
                processor.progress.error.connect(
                    lambda e: ViewerFileOperations._show_error(viewer, e)
                )

                result = processor.process_files(files)
                if not result:
                    return

                file_categories = result.get("categories", {})

                regular_count = system_count = tax_xml_count = 0
                for fp in file_categories.get("regular", []):
                    if fp and os.path.exists(fp):
                        viewer.regular_images.append(fp)
                        regular_count += 1
                for fp in file_categories.get("system", []):
                    if fp and os.path.exists(fp):
                        viewer.system_images.append(fp)
                        system_count += 1
                for fp in file_categories.get("tax_xml", []):
                    if fp and os.path.exists(fp):
                        viewer.tax_xml_images.append(fp)
                        tax_xml_count += 1

                QApplication.processEvents()

                from .viewer_ui import ViewerUI
                try:
                    ViewerUI.update_tab_counters(viewer)
                except Exception:
                    pass

                try:
                    if tax_xml_count > 0 and viewer.tax_xml_index == -1:
                        viewer.tab_widget.setCurrentIndex(2)
                        viewer.current_tab = 2
                        from .viewer_navigation import ViewerNavigation
                        ViewerNavigation.show_image(viewer, 0)
                        ViewerUI._update_xml_viewer(viewer)
                    elif regular_count > 0 and viewer.regular_index == -1:
                        viewer.tab_widget.setCurrentIndex(0)
                        viewer.current_tab = 0
                        from .viewer_navigation import ViewerNavigation
                        ViewerNavigation.show_image(viewer, 0)
                    elif system_count > 0 and viewer.system_index == -1:
                        viewer.tab_widget.setCurrentIndex(1)
                        viewer.current_tab = 1
                        from .viewer_navigation import ViewerNavigation
                        ViewerNavigation.show_image(viewer, 0)
                    else:
                        ViewerUI.update_navigation_buttons(viewer)
                        ViewerUI.update_counter(viewer)
                        if viewer.current_tab == 2 and tax_xml_count > 0:
                            ViewerUI._update_xml_viewer(viewer)
                except Exception:
                    pass

            except Exception as e:
                try:
                    viewer.counter_label.setText(f"Ошибка при обработке: {str(e)}")
                    QApplication.processEvents()
                except Exception:
                    pass
        except Exception as e:
            try:
                viewer.counter_label.setText(f"Критическая ошибка: {str(e)}")
                QApplication.processEvents()
            except Exception:
                pass
        finally:
            viewer.is_processing = False
            viewer.setEnabled(True)
            viewer.select_btn.setEnabled(True)
            has_any = (
                len(viewer.regular_images) + len(viewer.system_images) + len(viewer.tax_xml_images)
            ) > 0
            viewer.delete_btn.setEnabled(has_any)
            viewer.print_btn.setEnabled(len(viewer.images) > 0)
            from .viewer_ui import ViewerUI
            ViewerUI.update_counter(viewer)

    @staticmethod
    def _update_progress(viewer, current, total):
        try:
            if total > 0:
                percent = int(current / total * 100)
                viewer.counter_label.setText(f"Обработка файлов: {percent}% ({current}/{total})")
            else:
                viewer.counter_label.setText("Обработка файлов...")
            QApplication.processEvents()
        except Exception:
            pass

    @staticmethod
    def _processing_finished(viewer):
        try:
            viewer.is_processing = False
            viewer.setEnabled(True)
            viewer.select_btn.setEnabled(True)
            viewer.delete_btn.setEnabled(True)
            viewer.print_btn.setEnabled(True)
            from .viewer_ui import ViewerUI
            ViewerUI.update_tab_counters(viewer)
            ViewerUI.update_navigation_buttons(viewer)
            ViewerUI.update_counter(viewer)
            gc.collect()
        except Exception:
            pass

    @staticmethod
    def _show_error(viewer, error_message):
        try:
            viewer.counter_label.setText(f"Ошибка: {error_message}")
            QApplication.processEvents()
        except Exception:
            pass

    @staticmethod
    def delete_images(viewer):
        try:
            viewer.regular_image_label.clear()
            viewer.system_image_label.clear()
            if hasattr(viewer, "tax_xml_viewer"):
                viewer.tax_xml_viewer.clear()
            cleanup_temp_files()
            viewer.regular_images = []
            viewer.regular_index = -1
            viewer.regular_pdf_states.clear()
            viewer.system_images = []
            viewer.system_index = -1
            viewer.system_pdf_states.clear()
            viewer.tax_xml_images = []
            viewer.tax_xml_index = -1
            viewer.tax_xml_pdf_states.clear()
            from .viewer_ui import ViewerUI
            ViewerUI.update_tab_counters(viewer)
            ViewerUI.update_navigation_buttons(viewer)
            ViewerUI.update_counter(viewer)
            gc.collect()
        except Exception:
            pass

    @staticmethod
    def show_image_info(viewer):
        if not viewer.images or viewer.current_index < 0:
            return
        dialog = ImageInfoDialog(viewer, viewer.images[viewer.current_index])
        dialog.exec()
