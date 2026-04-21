"""
Сервис определения типов файлов (Single Responsibility Principle).
Реализует интерфейс IFileDetector для инверсии зависимостей.
"""

import mimetypes
import os
import re
import tarfile
import xml.etree.ElementTree as ET
import zipfile
from typing import List

import rarfile

from config.constants import FileConstants, TaxConstants
from core.interfaces import IFileDetector

mimetypes.init()


class FileDetector(IFileDetector):
    """Определитель типов файлов."""

    def is_pdf(self, file_path: str) -> bool:
        if file_path.lower().endswith(".pdf"):
            return True
        try:
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type == "application/pdf":
                return True
            with open(file_path, "rb") as f:
                header = f.read(5)
                return header == FileConstants.PDF_MAGIC
        except Exception:
            return False

    def is_image(self, file_path: str) -> bool:
        try:
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type and mime_type.startswith("image/"):
                return True
        except Exception:
            pass
        try:
            ext = os.path.splitext(file_path)[1].lower()
            if ext in FileConstants.IMAGE_EXTENSIONS:
                return True
        except Exception:
            pass
        try:
            return self.is_heic(file_path)
        except Exception:
            return False

    def is_heic(self, file_path: str) -> bool:
        try:
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type in ("image/heic", "image/heif"):
                return True
            with open(file_path, "rb") as f:
                header = f.read(32)
            for magic in FileConstants.HEIC_MAGIC_BYTES:
                if magic in header:
                    return True
            if file_path.lower().endswith((".jpg", ".jpeg")):
                try:
                    with open(file_path, "rb") as f:
                        content = f.read(4096)
                    if (
                        b"hvc1" in content
                        or b"heic" in content
                        or b"hevc" in content
                        or (b"ftyp" in content and (b"heic" in content or b"mif1" in content))
                    ):
                        return True
                except Exception:
                    pass
        except Exception:
            pass
        return False

    def is_archive(self, file_path: str) -> bool:
        return self.is_zip(file_path) or self.is_rar(file_path) or self.is_tar(file_path)

    def is_zip(self, file_path: str) -> bool:
        try:
            ext = os.path.splitext(file_path.lower())[1]
            if ext in FileConstants.OFFICE_EXTENSIONS:
                return False
            return zipfile.is_zipfile(file_path)
        except Exception:
            return False

    def is_rar(self, file_path: str) -> bool:
        try:
            return rarfile.is_rarfile(file_path)
        except Exception:
            return False

    def is_tar(self, file_path: str) -> bool:
        try:
            return tarfile.is_tarfile(file_path)
        except Exception:
            return False

    def is_tax_xml(self, file_path: str) -> bool:
        if not file_path.lower().endswith(".xml"):
            return False
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()

            document = root.find(".//Документ")
            if document is not None:
                knd = document.get("КНД")
                if knd in TaxConstants.SUPPORTED_KND_CODES:
                    for elem_name in TaxConstants.PAYMENT_ELEMENTS:
                        if document.find(f".//{elem_name}") is not None:
                            return True

            if root.tag.endswith("ТрансИнф"):
                documents = root.findall(".//документ")
                if documents:
                    for doc in documents:
                        doc_type = doc.get("типДокумента", "")
                        if doc_type in ("представление", "приложение"):
                            return True

            if root.tag.endswith("Документ"):
                knd = root.get("КНД")
                if knd in TaxConstants.SUPPORTED_KND_CODES:
                    return True
        except Exception:
            pass
        return False

    def is_system_file(self, file_path: str) -> bool:
        filename = os.path.basename(file_path)
        return bool(re.search(FileConstants.UUID_PATTERN, filename, re.IGNORECASE))

    def is_directory(self, file_path: str) -> bool:
        return os.path.isdir(file_path)

    def get_files_from_directory(self, directory_path: str) -> List[str]:
        files = []
        for root, _, filenames in os.walk(directory_path):
            for filename in filenames:
                files.append(os.path.join(root, filename))
        return files


# Глобальный экземпляр
_file_detector = FileDetector()


def get_file_detector() -> FileDetector:
    return _file_detector
