import json
import os
from typing import Any, Dict, Optional

from config.constants import AppConstants
from core.interfaces import IPathProvider, ISettingsProvider


class AppPaths(IPathProvider, ISettingsProvider):
    """Управление путями файловой системы приложения."""

    def __init__(self):
        self._app_name = AppConstants.APP_NAME
        self._module_name = AppConstants.MODULE_NAME

        self._base_dir = os.path.join(os.path.expanduser("~"), self._app_name)
        self._module_dir = os.path.join(self._base_dir, self._module_name)
        self._temp_dir = os.path.join(self._module_dir, "temp")
        self._settings_file = os.path.join(self._module_dir, "settings.json")
        self._templates_file = os.path.join(self._module_dir, "templates.json")
        self._xml_templates_dir = os.path.join(self._module_dir, "xml_templates")

    @property
    def base_dir(self) -> str:
        return self._base_dir

    @property
    def module_dir(self) -> str:
        return self._module_dir

    @property
    def temp_dir(self) -> str:
        return self._temp_dir

    @property
    def settings_file(self) -> str:
        return self._settings_file

    @property
    def templates_file(self) -> str:
        return self._templates_file

    @property
    def xml_templates_dir(self) -> str:
        return self._xml_templates_dir

    def initialize(self) -> bool:
        try:
            self._create_directories()
            self._create_default_files()
            return True
        except Exception:
            return False

    def cleanup(self) -> None:
        try:
            self._cleanup_temp_directory()
        except Exception:
            pass

    def _create_directories(self) -> None:
        for directory in [self._module_dir, self._temp_dir, self._xml_templates_dir]:
            os.makedirs(directory, exist_ok=True)

    def _create_default_files(self) -> None:
        default_configs = {
            self._templates_file: {
                "pages": [
                    {
                        "name": "Основные",
                        "templates": [
                            {
                                "id": 1,
                                "name": "ЛК ФНС",
                                "text": "«Личный кабинет налогоплательщика для физических лиц»",
                            }
                        ],
                    }
                ],
                "settings": {
                    "activation_key": "Ctrl+Space",
                    "menu_radius": 180,
                    "animation_speed": 200,
                    "opacity": 0.95,
                    "auto_close": True,
                    "show_tooltips": True,
                    "template_font_size": 12,
                },
            },
        }

        for file_path, default_data in default_configs.items():
            if not os.path.exists(file_path):
                self._save_json(file_path, default_data)

    def _save_json(self, file_path: str, data: Dict[str, Any]) -> None:
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception:
            pass

    def _load_json(self, file_path: str) -> Optional[Dict[str, Any]]:
        if not os.path.exists(file_path):
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                if not content.strip():
                    return None
                f.seek(0)
                return json.load(f)
        except Exception:
            return None

    def _cleanup_temp_directory(self) -> None:
        if not os.path.exists(self._temp_dir):
            return
        for filename in os.listdir(self._temp_dir):
            file_path = os.path.join(self._temp_dir, filename)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    import shutil
                    shutil.rmtree(file_path)
            except Exception:
                pass

    def get_settings(self) -> Optional[Dict[str, Any]]:
        return self._load_json(self._settings_file)

    def save_settings(self, settings: Dict[str, Any]) -> bool:
        try:
            self._save_json(self._settings_file, settings)
            return True
        except Exception:
            return False

    def get_templates(self) -> Optional[Dict[str, Any]]:
        return self._load_json(self._templates_file)

    def save_templates(self, templates: Dict[str, Any]) -> bool:
        try:
            self._save_json(self._templates_file, templates)
            return True
        except Exception:
            return False

    def ensure_directory_exists(self, directory: str) -> bool:
        try:
            os.makedirs(directory, exist_ok=True)
            return True
        except Exception:
            return False

    def get_absolute_path(self, relative_path: str) -> str:
        return os.path.join(self._base_dir, relative_path)

    def get_relative_path(self, absolute_path: str) -> Optional[str]:
        try:
            absolute_path = os.path.normpath(absolute_path)
            base_dir = os.path.normpath(self._base_dir)
            if absolute_path.startswith(base_dir):
                return os.path.relpath(absolute_path, base_dir)
            return None
        except Exception:
            return None

    def get_xml_templates_dir(self) -> str:
        return self._xml_templates_dir

    def get_template_path(self, knd: str) -> str:
        return os.path.join(self._xml_templates_dir, knd, "template.json")

    def get_template_pdf_path(self, knd: str) -> str:
        return os.path.join(self._xml_templates_dir, knd, "template.pdf")

    def get_template_viewer_pdf_path(self, knd: str) -> str:
        return os.path.join(self._xml_templates_dir, knd, "template_viewer.pdf")
