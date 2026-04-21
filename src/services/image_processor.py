"""
Сервис обработки файлов и изображений (Single Responsibility Principle).
Обрабатывает файлы, конвертирует HEIC, извлекает из архивов.
"""

import os
import random
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any, Dict, List, Optional

import rarfile
from PyQt6.QtCore import QObject, pyqtSignal

from config.constants import FileConstants
from infrastructure.file_tracker import get_file_tracker
from services.file_detector import get_file_detector


class ConversionProgress(QObject):
    """Сигналы прогресса конвертации."""
    progress = pyqtSignal(int, int)
    file_processed = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)


class ImageProcessor:
    """Обработчик изображений и файлов (Singleton)."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.progress = ConversionProgress()
        self._executor = ThreadPoolExecutor(max_workers=FileConstants.MAX_THREAD_WORKERS)
        self.temp_dir = self._get_temp_dir()
        self._detector = get_file_detector()
        self._tracker = get_file_tracker()
        self._initialized = True

    def _get_temp_dir(self) -> str:
        try:
            from infrastructure.paths import AppPaths
            paths = AppPaths()
            temp_dir = paths.temp_dir
            os.makedirs(temp_dir, exist_ok=True)
            return temp_dir
        except Exception:
            temp_dir = os.path.join(tempfile.gettempdir(), FileConstants.TEMP_DIR_PREFIX)
            os.makedirs(temp_dir, exist_ok=True)
            return temp_dir

    def _categorize_file(self, file_path: str) -> str:
        try:
            if not file_path or not os.path.exists(file_path):
                return "system"
            if self._detector.is_tax_xml(file_path):
                return "tax_xml"
            if self._detector.is_pdf(file_path):
                return "regular"
            if self._detector.is_image(file_path):
                return "regular"
            if self._detector.is_system_file(file_path):
                return "system"
        except Exception:
            pass
        return "system"

    def _register_file(
        self,
        file_path: Optional[str],
        file_categories: Dict[str, List[str]],
        preferred_category: Optional[str] = None,
    ) -> Optional[str]:
        if not file_path or not os.path.exists(file_path):
            return None
        try:
            category = preferred_category or self._categorize_file(file_path)
            if category not in file_categories:
                file_categories[category] = []
            file_categories[category].append(file_path)
            self.progress.file_processed.emit(file_path)
            return category
        except Exception:
            return None

    def _get_available_rar_tool(self) -> Optional[str]:
        try:
            for tool in ("unrar", "unar", "7z", "7za", "bsdtar"):
                if shutil.which(tool):
                    return tool
        except Exception:
            pass
        return None

    def _extract_rar_with_system_tool(self, rar_path: str, extract_dir: str) -> List[str]:
        tool = self._get_available_rar_tool()
        if not tool:
            raise RuntimeError(
                "Не удалось найти установленный инструмент для распаковки RAR"
            )
        cmd = []
        if tool == "unrar":
            cmd = [tool, "x", "-o+", "-idq", rar_path, extract_dir]
        elif tool == "unar":
            cmd = [tool, "-force-overwrite", "-output-directory", extract_dir, rar_path]
        elif tool in ("7z", "7za"):
            cmd = [tool, "x", "-y", f"-o{extract_dir}", rar_path]
        elif tool == "bsdtar":
            cmd = [tool, "-xf", rar_path, "-C", extract_dir]

        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            stderr = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(f"Команда {tool} завершилась с ошибкой: {stderr or 'неизвестная ошибка'}")

        extracted_files: List[str] = []
        for root, _, files in os.walk(extract_dir):
            for filename in files:
                extracted_files.append(os.path.join(root, filename))
        return extracted_files

    def _handle_extracted_file(
        self,
        extracted_path: str,
        file_categories: Dict[str, List[str]],
        processed_files: List[str],
    ) -> None:
        if not extracted_path or not os.path.exists(extracted_path):
            return
        if extracted_path.lower().endswith((".jpg", ".jpeg")) and self._detector.is_heic(extracted_path):
            converted_path = self._convert_heic(extracted_path)
            if converted_path:
                extracted_path = converted_path
        processed_files.append(extracted_path)
        self._register_file(extracted_path, file_categories)

    def _convert_heic(self, file_path: str) -> Optional[str]:
        output_path = None
        try:
            if not os.path.exists(file_path):
                self.progress.error.emit(f"Файл не существует: {file_path}")
                return None

            timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
            random_suffix = random.randint(10000, 99999)
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            safe_name = re.sub(r"[^\w\.-]", "_", base_name)
            output_path = os.path.join(
                self.temp_dir, f"heic_{timestamp}_{random_suffix}_{safe_name}.jpg"
            )

            try:
                import pillow_heif
                from PIL import Image

                pillow_heif.register_heif_opener()
                try:
                    with Image.open(file_path) as img:
                        if img.mode != "RGB":
                            img = img.convert("RGB")
                        img.save(output_path, "JPEG", quality=FileConstants.HEIC_JPEG_QUALITY)
                        self._tracker.add(output_path)
                        return output_path
                except Exception:
                    try:
                        heif_img = pillow_heif.read_heif(file_path)
                        pil_img = Image.frombytes(
                            heif_img.mode, heif_img.size, heif_img.data, "raw", heif_img.mode
                        )
                        if pil_img.mode != "RGB":
                            pil_img = pil_img.convert("RGB")
                        pil_img.save(output_path, "JPEG", quality=FileConstants.HEIC_JPEG_QUALITY)
                        self._tracker.add(output_path)
                        return output_path
                    except Exception as heif_error:
                        raise heif_error
            except ImportError:
                self.progress.error.emit(
                    "Модуль pillow-heif не установлен. Установите его для поддержки HEIC/HEIF файлов."
                )
                return None
            except Exception as e:
                self.progress.error.emit(f"Ошибка при конвертации HEIC/HEIF: {str(e)}")
                if output_path and os.path.exists(output_path):
                    try:
                        os.remove(output_path)
                    except Exception:
                        pass
                return None
        except Exception as e:
            self.progress.error.emit(f"Ошибка при конвертации HEIC/HEIF файла: {str(e)}")
            if output_path and os.path.exists(output_path):
                try:
                    os.remove(output_path)
                except Exception:
                    pass
            return None

    def process_files(self, files: List[str]) -> Dict[str, Any]:
        processed_files = []
        file_categories = {"regular": [], "system": [], "tax_xml": []}

        if not files:
            return {"files": [], "categories": file_categories}

        valid_files = [f for f in files if os.path.exists(f)]
        for f in files:
            if not os.path.exists(f):
                self.progress.error.emit(f"Файл не существует: {f}")

        if not valid_files:
            return {"files": [], "categories": file_categories}

        try:
            os.makedirs(self.temp_dir, exist_ok=True)
        except Exception as e:
            self.progress.error.emit(f"Ошибка при создании временной директории: {str(e)}")
            return {"files": [], "categories": file_categories}

        zip_files, rar_files, tar_files, directories, other_files = [], [], [], [], []
        for file_path in valid_files:
            try:
                if self._detector.is_directory(file_path):
                    directories.append(file_path)
                elif self._detector.is_zip(file_path):
                    zip_files.append(file_path)
                elif self._detector.is_rar(file_path):
                    rar_files.append(file_path)
                elif self._detector.is_tar(file_path):
                    tar_files.append(file_path)
                else:
                    other_files.append(file_path)
            except Exception as e:
                self.progress.error.emit(f"Ошибка при определении типа файла {file_path}: {str(e)}")

        total_files = len(valid_files)
        estimated_total = (
            total_files
            + len(zip_files) * 5
            + len(rar_files) * 5
            + len(tar_files) * 5
            + len(directories) * 10
        )
        self.progress.progress.emit(0, estimated_total)

        # Обработка директорий
        for directory in directories:
            try:
                directory_files = self._detector.get_files_from_directory(directory)
                result = self.process_files(directory_files)
                for category, files_list in result.get("categories", {}).items():
                    file_categories[category].extend(files_list)
                processed_files.extend(result.get("files", []))
            except Exception as e:
                self.progress.error.emit(f"Ошибка при обработке директории {directory}: {str(e)}")

        # Обработка ZIP
        for zip_file in zip_files:
            try:
                result = self._process_zip(zip_file)
                for category, files_list in result.get("categories", {}).items():
                    file_categories[category].extend(files_list)
                processed_files.extend(result.get("files", []))
            except Exception as e:
                self.progress.error.emit(f"Ошибка при обработке ZIP-архива {zip_file}: {str(e)}")

        # Обработка RAR
        for rar_file in rar_files:
            try:
                result = self._process_rar(rar_file)
                for category, files_list in result.get("categories", {}).items():
                    file_categories[category].extend(files_list)
                processed_files.extend(result.get("files", []))
            except Exception as e:
                self.progress.error.emit(f"Ошибка при обработке RAR-архива {rar_file}: {str(e)}")

        # Обработка TAR
        for tar_file in tar_files:
            try:
                result = self._process_tar(tar_file)
                for category, files_list in result.get("categories", {}).items():
                    file_categories[category].extend(files_list)
                processed_files.extend(result.get("files", []))
            except Exception as e:
                self.progress.error.emit(f"Ошибка при обработке TAR-архива {tar_file}: {str(e)}")

        # Обработка остальных файлов через пул потоков
        try:
            with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as executor:
                future_to_file = {
                    executor.submit(self._process_single_file, fp): fp
                    for fp in other_files if os.path.exists(fp)
                }
                for i, future in enumerate(as_completed(future_to_file)):
                    file_path = future_to_file[future]
                    try:
                        processed_file = future.result()
                        if processed_file and os.path.exists(processed_file):
                            processed_files.append(processed_file)
                            self._register_file(processed_file, file_categories)
                    except Exception as e:
                        self.progress.error.emit(f"Ошибка при обработке файла {file_path}: {str(e)}")
                    self.progress.progress.emit(i + 1, len(other_files))
        except Exception as e:
            self.progress.error.emit(f"Ошибка при обработке обычных файлов: {str(e)}")

        # Фильтруем несуществующие файлы
        for category in file_categories:
            file_categories[category] = [f for f in file_categories[category] if os.path.exists(f)]
        processed_files = list(set(f for f in processed_files if os.path.exists(f)))

        return {"files": processed_files, "categories": file_categories}

    def _process_single_file(self, file_path: str) -> Optional[str]:
        try:
            if not os.path.exists(file_path):
                return None
            if self._detector.is_zip(file_path):
                return None
            if self._detector.is_heic(file_path):
                return self._convert_heic(file_path)
            if file_path.lower().endswith((".jpg", ".jpeg")):
                try:
                    from PIL import Image
                    img = Image.open(file_path)
                    img.verify()
                    return file_path
                except Exception:
                    heic_result = self._convert_heic(file_path)
                    return heic_result if heic_result else file_path
            return file_path
        except Exception as e:
            self.progress.error.emit(f"Ошибка при обработке файла {file_path}: {str(e)}")
            return None

    def _process_zip(self, zip_path: str) -> Dict[str, Any]:
        processed_files = []
        file_categories = {"regular": [], "system": [], "tax_xml": []}

        if not os.path.exists(zip_path):
            return {"files": [], "categories": file_categories, "is_fns_archive": False}

        # Проверяем, является ли архив ФНС
        try:
            from services.fns_processor import is_fns_archive, process_fns_archive
            if is_fns_archive(zip_path):
                self.progress.progress.emit(0, 1)
                result = process_fns_archive(zip_path)
                if result["success"]:
                    unpacked_files = result["unpacked_files"]
                    for file_path in unpacked_files.get("xml", []):
                        if file_path and os.path.exists(file_path):
                            processed_files.append(file_path)
                            self._register_file(file_path, file_categories)
                    for file_path in unpacked_files.get("pdf", []):
                        if file_path and os.path.exists(file_path):
                            processed_files.append(file_path)
                            self._register_file(file_path, file_categories, "regular")
                    for file_path in unpacked_files.get("other", []):
                        if file_path and os.path.exists(file_path):
                            processed_files.append(file_path)
                            self._register_file(file_path, file_categories)
                    for file_path in unpacked_files.get("signatures", []):
                        if file_path and os.path.exists(file_path):
                            processed_files.append(file_path)
                            self._register_file(file_path, file_categories, "system")
                    if "temp_dir" in result and result["temp_dir"]:
                        self._tracker.add(result["temp_dir"])
                    self.progress.progress.emit(1, 1)
                    if processed_files:
                        return {"files": processed_files, "categories": file_categories, "is_fns_archive": True}
                else:
                    self.progress.error.emit(
                        f"Ошибка при обработке архива ФНС: {result.get('error', 'Неизвестная ошибка')}"
                    )
        except ImportError:
            pass
        except Exception as e:
            self.progress.error.emit(f"Ошибка при проверке архива ФНС: {str(e)}")

        # Обычная обработка ZIP
        extract_dir = None
        try:
            extract_dir = os.path.join(
                self.temp_dir, f"zip_{int(time.time())}_{random.randint(1000, 9999)}"
            )
            os.makedirs(extract_dir, exist_ok=True)

            try:
                zip_ref = zipfile.ZipFile(zip_path, "r")
            except zipfile.BadZipFile:
                self.progress.error.emit(f"Архив поврежден: {zip_path}")
                return {"files": [], "categories": file_categories, "is_fns_archive": False}
            except Exception as e:
                self.progress.error.emit(f"Ошибка при открытии ZIP: {str(e)}")
                return {"files": [], "categories": file_categories, "is_fns_archive": False}

            with zip_ref:
                for file_name in zip_ref.namelist():
                    if file_name.endswith("/"):
                        continue
                    try:
                        zip_ref.extract(file_name, extract_dir)
                        extracted_path = os.path.join(extract_dir, file_name)
                        if os.path.exists(extracted_path):
                            self._handle_extracted_file(extracted_path, file_categories, processed_files)
                    except Exception as e:
                        self.progress.error.emit(f"Ошибка при извлечении {file_name}: {str(e)}")

            if extract_dir and os.path.exists(extract_dir):
                self._tracker.add(extract_dir)

            return {"files": processed_files, "categories": file_categories, "is_fns_archive": False}
        except Exception as e:
            self.progress.error.emit(f"Ошибка при обработке ZIP {zip_path}: {str(e)}")
            if extract_dir and os.path.exists(extract_dir):
                self._tracker.add(extract_dir)
            return {"files": [], "categories": file_categories, "is_fns_archive": False}

    def _process_rar(self, rar_path: str) -> Dict[str, Any]:
        processed_files = []
        file_categories = {"regular": [], "system": [], "tax_xml": []}

        if not os.path.exists(rar_path):
            return {"files": [], "categories": file_categories}

        extract_dir = os.path.join(
            self.temp_dir, f"rar_{int(time.time())}_{random.randint(1000, 9999)}"
        )
        os.makedirs(extract_dir, exist_ok=True)
        extract_dir_abs = os.path.abspath(extract_dir)

        def _process_extracted_paths(paths: List[str]) -> None:
            for raw_path in paths:
                if not raw_path:
                    continue
                extracted_norm = os.path.abspath(os.path.normpath(raw_path))
                if not extracted_norm.startswith(extract_dir_abs + os.sep) and extracted_norm != extract_dir_abs:
                    continue
                if not os.path.exists(extracted_norm):
                    continue
                self._handle_extracted_file(extracted_norm, file_categories, processed_files)

        try:
            try:
                rar_ref = rarfile.RarFile(rar_path, "r")
            except rarfile.RarCannotExec:
                raise
            except Exception as e:
                self.progress.error.emit(f"Ошибка при открытии RAR {rar_path}: {str(e)}")
                return {"files": [], "categories": file_categories}

            try:
                with rar_ref:
                    member_paths: List[str] = []
                    try:
                        member_list = rar_ref.infolist()
                    except Exception as e:
                        self.progress.error.emit(f"Ошибка при чтении списка файлов RAR: {str(e)}")
                        return {"files": [], "categories": file_categories}

                    for member in member_list:
                        is_dir = False
                        if hasattr(member, "isdir"):
                            try:
                                is_dir = member.isdir()
                            except Exception:
                                is_dir = False
                        if is_dir:
                            continue
                        member_name = getattr(member, "filename", None) or getattr(member, "name", "")
                        if not member_name:
                            continue
                        normalized_name = member_name.replace("\\", os.sep)
                        try:
                            rar_ref.extract(member, extract_dir)
                            member_paths.append(os.path.join(extract_dir, normalized_name))
                        except Exception as e:
                            self.progress.error.emit(f"Ошибка при извлечении {member_name}: {str(e)}")

                    _process_extracted_paths(member_paths)

                if extract_dir and os.path.exists(extract_dir):
                    self._tracker.add(extract_dir)
                return {"files": processed_files, "categories": file_categories}
            except Exception as e:
                self.progress.error.emit(f"Ошибка при обработке RAR: {str(e)}")
                if extract_dir and os.path.exists(extract_dir):
                    self._tracker.add(extract_dir)
                return {"files": [], "categories": file_categories}
        except rarfile.RarCannotExec:
            try:
                extracted_paths = self._extract_rar_with_system_tool(rar_path, extract_dir)
                _process_extracted_paths(extracted_paths)
                if extract_dir and os.path.exists(extract_dir):
                    self._tracker.add(extract_dir)
                return {"files": processed_files, "categories": file_categories}
            except Exception as fallback_error:
                self.progress.error.emit(f"Не удалось распаковать RAR {rar_path}: {fallback_error}")
        except Exception as e:
            self.progress.error.emit(f"Ошибка при обработке RAR {rar_path}: {str(e)}")

        return {"files": [], "categories": file_categories}

    def _process_tar(self, tar_path: str) -> Dict[str, Any]:
        processed_files = []
        file_categories = {"regular": [], "system": [], "tax_xml": []}

        if not os.path.exists(tar_path):
            return {"files": [], "categories": file_categories}

        extract_dir = None
        try:
            extract_dir = os.path.join(
                self.temp_dir, f"tar_{int(time.time())}_{random.randint(1000, 9999)}"
            )
            os.makedirs(extract_dir, exist_ok=True)

            try:
                tar_ref = tarfile.open(tar_path, "r:*")
            except Exception as e:
                self.progress.error.emit(f"Ошибка при открытии TAR {tar_path}: {str(e)}")
                return {"files": [], "categories": file_categories}

            with tar_ref:
                try:
                    file_list = tar_ref.getnames()
                except Exception as e:
                    self.progress.error.emit(f"Ошибка при чтении списка TAR: {str(e)}")
                    return {"files": [], "categories": file_categories}

                for file_name in file_list:
                    if file_name.endswith("/"):
                        continue
                    try:
                        member = tar_ref.getmember(file_name)
                        if member.isdir():
                            continue
                    except Exception:
                        continue
                    try:
                        tar_ref.extract(file_name, extract_dir)
                        extracted_path = os.path.join(extract_dir, file_name)
                        if os.path.exists(extracted_path):
                            self._handle_extracted_file(extracted_path, file_categories, processed_files)
                    except Exception as e:
                        self.progress.error.emit(f"Ошибка при извлечении {file_name}: {str(e)}")

            if extract_dir and os.path.exists(extract_dir):
                self._tracker.add(extract_dir)
            return {"files": processed_files, "categories": file_categories}
        except Exception as e:
            self.progress.error.emit(f"Ошибка при обработке TAR {tar_path}: {str(e)}")
            if extract_dir and os.path.exists(extract_dir):
                self._tracker.add(extract_dir)
            return {"files": [], "categories": file_categories}


# Глобальный экземпляр
_image_processor = None


def get_image_processor() -> ImageProcessor:
    global _image_processor
    if _image_processor is None:
        _image_processor = ImageProcessor()
    return _image_processor


def process_images(files: List[str]) -> Dict[str, Any]:
    return get_image_processor().process_files(files)


def cleanup_temp_files() -> None:
    try:
        processor = get_image_processor()
        temp_dir = processor.temp_dir
        if not os.path.exists(temp_dir):
            return
        for file in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, file)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path, ignore_errors=True)
            except Exception:
                pass
    except Exception:
        pass
