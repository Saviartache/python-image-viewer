"""
Абстрактные интерфейсы для инверсии зависимостей (Dependency Inversion Principle).
Все модули зависят от абстракций, а не от конкретных реализаций.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Set


class IPathProvider(ABC):
    """Интерфейс для поставщика путей файловой системы."""

    @abstractmethod
    def initialize(self) -> bool:
        ...

    @abstractmethod
    def cleanup(self) -> None:
        ...

    @property
    @abstractmethod
    def base_dir(self) -> str:
        ...

    @property
    @abstractmethod
    def temp_dir(self) -> str:
        ...

    @property
    @abstractmethod
    def xml_templates_dir(self) -> str:
        ...

    @abstractmethod
    def get_template_path(self, knd: str) -> str:
        ...

    @abstractmethod
    def get_template_pdf_path(self, knd: str) -> str:
        ...

    @abstractmethod
    def get_template_viewer_pdf_path(self, knd: str) -> str:
        ...


class IResourceProvider(ABC):
    """Интерфейс для поставщика ресурсов."""

    @abstractmethod
    def get_app_icon(self):
        ...

    @abstractmethod
    def get_pixmap(self, filename: str):
        ...

    @abstractmethod
    def get_resource_path(self, relative_path: str) -> str:
        ...


class IFileTracker(ABC):
    """Интерфейс для отслеживания временных файлов."""

    @abstractmethod
    def add(self, filepath: str) -> None:
        ...

    @abstractmethod
    def remove(self, filepath: str) -> None:
        ...

    @abstractmethod
    def clear_all(self) -> None:
        ...


class IFileDetector(ABC):
    """Интерфейс для определения типов файлов."""

    @abstractmethod
    def is_pdf(self, file_path: str) -> bool:
        ...

    @abstractmethod
    def is_image(self, file_path: str) -> bool:
        ...

    @abstractmethod
    def is_heic(self, file_path: str) -> bool:
        ...

    @abstractmethod
    def is_archive(self, file_path: str) -> bool:
        ...

    @abstractmethod
    def is_tax_xml(self, file_path: str) -> bool:
        ...

    @abstractmethod
    def is_system_file(self, file_path: str) -> bool:
        ...


class IFileProcessor(ABC):
    """Интерфейс для обработки файлов."""

    @abstractmethod
    def process_files(self, files: List[str]) -> Dict[str, Any]:
        ...


class IArchiveHandler(ABC):
    """Интерфейс для работы с архивами."""

    @abstractmethod
    def extract(self, archive_path: str) -> Dict[str, Any]:
        ...


class IImageConverter(ABC):
    """Интерфейс для конвертации изображений."""

    @abstractmethod
    def convert(self, file_path: str) -> Optional[str]:
        ...


class ISettingsProvider(ABC):
    """Интерфейс для управления настройками."""

    @abstractmethod
    def get_settings(self) -> Optional[Dict[str, Any]]:
        ...

    @abstractmethod
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        ...

