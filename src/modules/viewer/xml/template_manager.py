"""
Менеджер шаблонов XML-документов.
"""

import json
import os
import shutil
from typing import Any, Dict, List, Optional

from infrastructure.paths import AppPaths


class TemplateManager:
    """Управляет шаблонами для визуализации налоговых XML."""

    def __init__(self):
        self.paths = AppPaths()
        self.templates_dir = self.paths.get_xml_templates_dir()

    def get_template(self, knd: str) -> Optional[Dict[str, Any]]:
        template_path = self.paths.get_template_path(knd)
        if not os.path.exists(template_path):
            return None
        try:
            with open(template_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def save_template(self, knd: str, template_data: Dict[str, Any]) -> bool:
        try:
            template_path = self.paths.get_template_path(knd)
            os.makedirs(os.path.dirname(template_path), exist_ok=True)
            with open(template_path, "w", encoding="utf-8", newline="\n") as f:
                json.dump(template_data, f, indent=4, ensure_ascii=False)
            return True
        except Exception:
            return False

    def has_template(self, knd: str) -> bool:
        template_path = self.paths.get_template_path(knd)
        pdf_path = self.paths.get_template_pdf_path(knd)
        tif_path = pdf_path.replace(".pdf", ".tif")
        return os.path.exists(template_path) and (os.path.exists(pdf_path) or os.path.exists(tif_path))

    def create_viewer_copy(self, knd: str) -> bool:
        try:
            original_pdf_path = self.paths.get_template_pdf_path(knd)
            original_tif_path = original_pdf_path.replace(".pdf", ".tif")
            viewer_pdf_path = self.paths.get_template_viewer_pdf_path(knd)
            viewer_tif_path = viewer_pdf_path.replace(".pdf", ".tif")

            source = original_pdf_path if os.path.exists(original_pdf_path) else (
                original_tif_path if os.path.exists(original_tif_path) else None
            )
            if not source:
                return False

            dest = viewer_pdf_path if source.endswith(".pdf") else viewer_tif_path
            if os.path.exists(dest):
                os.remove(dest)
            shutil.copy2(source, dest)
            return True
        except Exception:
            return False

    def get_template_pdf_path(self, knd: str) -> Optional[str]:
        pdf_path = self.paths.get_template_pdf_path(knd)
        tif_path = pdf_path.replace(".pdf", ".tif")
        if os.path.exists(pdf_path):
            return pdf_path
        elif os.path.exists(tif_path):
            return tif_path
        return None

    def get_template_viewer_pdf_path(self, knd: str) -> Optional[str]:
        for path_func in (self.paths.get_template_viewer_pdf_path, self.paths.get_template_pdf_path):
            for ext in (".pdf", ".tif"):
                path = path_func(knd)
                if ext == ".tif":
                    path = path.replace(".pdf", ".tif")
                if os.path.exists(path):
                    return path
        return None

    def list_templates(self) -> List[str]:
        templates = []
        if not os.path.exists(self.templates_dir):
            return templates
        for filename in os.listdir(self.templates_dir):
            if filename.endswith(".json"):
                knd = filename[:-5]
                if self.has_template(knd):
                    templates.append(knd)
        return templates

    def export_template(self, knd: str, export_path: str) -> bool:
        try:
            template_data = self.get_template(knd)
            template_file_path = self.get_template_pdf_path(knd)
            if not template_data or not template_file_path:
                return False
            os.makedirs(os.path.dirname(export_path), exist_ok=True)
            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(template_data, f, indent=4, ensure_ascii=False)
            ext = ".tif" if template_file_path.lower().endswith((".tif", ".tiff")) else ".pdf"
            shutil.copy2(template_file_path, export_path.replace(".json", ext))
            return True
        except Exception:
            return False

    def import_template(self, template_json_path: str, template_pdf_path: str) -> Optional[str]:
        try:
            with open(template_json_path, "r", encoding="utf-8") as f:
                template_data = json.load(f)
            knd = template_data.get("knd")
            if not knd:
                return None
            if self.save_template(knd, template_data):
                dest = self.paths.get_template_pdf_path(knd)
                if template_pdf_path.lower().endswith((".tif", ".tiff")):
                    dest = dest.replace(".pdf", ".tif")
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy2(template_pdf_path, dest)
                self.create_viewer_copy(knd)
                return knd
            return None
        except Exception:
            return None

    def get_template_dir(self, knd: str) -> str:
        return os.path.join(self.templates_dir, knd)

    def delete_template(self, knd: str) -> bool:
        try:
            template_dir = self.get_template_dir(knd)
            if os.path.exists(template_dir):
                shutil.rmtree(template_dir)
                return True
            return False
        except Exception:
            return False
