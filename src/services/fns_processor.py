"""
Сервис обработки архивов ФНС (Single Responsibility Principle).
Обрабатывает ZIP-архивы налоговой службы с packagedescription.xml.
"""

import os
import secrets
import shutil
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from config.constants import FileConstants, TaxConstants


class FNSPackageProcessor:
    """Процессор пакетов ФНС."""

    def __init__(self):
        self.temp_dir = None
        self.xml_path = None
        self.bin_dir = None
        self.output_dir = None
        self.keep_temp = False
        self._app_paths = None

        try:
            from infrastructure.paths import AppPaths
            self._app_paths = AppPaths()
        except Exception:
            self._app_paths = None

    def __del__(self):
        try:
            if not self.keep_temp and self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except Exception:
            pass

    def cleanup(self):
        try:
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                self.temp_dir = None
        except Exception:
            pass

    def process_fns_archive(self, archive_path: str) -> Dict[str, Any]:
        try:
            if self._app_paths and hasattr(self._app_paths, "temp_dir"):
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                random_suffix = secrets.randbelow(90000) + 10000
                temp_subdir = f"{FileConstants.FNS_TEMP_PREFIX}{timestamp}_{random_suffix}"
                self.temp_dir = os.path.join(self._app_paths.temp_dir, temp_subdir)
                os.makedirs(self.temp_dir, exist_ok=True)
            else:
                self.temp_dir = tempfile.mkdtemp(prefix=FileConstants.FNS_TEMP_PREFIX)

            self.keep_temp = True

            with ThreadPoolExecutor(max_workers=FileConstants.MAX_THREAD_WORKERS) as executor:
                extract_future = executor.submit(self._extract_zip, archive_path)
                extracted_files = extract_future.result()
                if not extracted_files:
                    return {"success": False, "error": "Не удалось извлечь файлы из архива."}

                xml_file = self._find_package_description_xml(extracted_files)
                if not xml_file:
                    return {"success": False, "error": "XML-файл с описанием пакета не найден."}

                self.xml_path = os.path.join(self.temp_dir, xml_file)
                self.bin_dir = self.temp_dir
                self.output_dir = os.path.join(self.temp_dir, "unpacked")
                os.makedirs(self.output_dir, exist_ok=True)

                analyze_future = executor.submit(self._analyze_package)
                for subdir in ("xml", "pdf", "signatures", "other"):
                    os.makedirs(os.path.join(self.output_dir, subdir), exist_ok=True)

                package_info = analyze_future.result()
                if not package_info:
                    return {"success": False, "error": "Не удалось проанализировать пакет."}

                unpack_future = executor.submit(self._unpack_documents)
                unpacked_files = unpack_future.result()
                if not unpacked_files:
                    return {"success": False, "error": "Не удалось распаковать документы."}

            return {
                "success": True,
                "package_info": package_info,
                "unpacked_files": unpacked_files,
                "temp_dir": self.temp_dir,
                "output_dir": self.output_dir,
                "keep_temp": self.keep_temp,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            if not self.keep_temp and self.temp_dir and os.path.exists(self.temp_dir):
                try:
                    shutil.rmtree(self.temp_dir)
                except Exception:
                    pass

    def _extract_zip(self, zip_path: str) -> List[str]:
        extracted_files = []
        try:
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                file_list = [
                    fn for fn in zip_ref.namelist()
                    if not fn.endswith("/") and not fn.startswith("__MACOSX")
                ]
                if not file_list:
                    return []

                def extract_file(file_name):
                    try:
                        zip_ref.extract(file_name, self.temp_dir)
                        if not self.temp_dir:
                            return file_name
                        extracted_path = os.path.join(self.temp_dir, file_name)
                        if extracted_path.lower().endswith(".bin"):
                            header = None
                            try:
                                with open(extracted_path, "rb") as f:
                                    header = f.read(16)
                            except (IOError, OSError):
                                return file_name

                            new_ext = None
                            if header and header.startswith(b"%PDF"):
                                new_ext = ".pdf"
                            elif header and (header.startswith(b"<?xml") or header.startswith(b"\xef\xbb\xbf<?xml")):
                                new_ext = ".xml"
                            elif header and header.startswith(b"\xff\xd8\xff"):
                                new_ext = ".jpg"
                            elif header and header.startswith(b"\x89PNG\r\n\x1a\n"):
                                new_ext = ".png"
                            elif header and header.startswith(b"0\x82") and len(header) < 16:
                                new_ext = ".sig"

                            if new_ext:
                                new_path = os.path.splitext(extracted_path)[0] + new_ext
                                try:
                                    os.rename(extracted_path, new_path)
                                    return file_name.replace(".bin", new_ext)
                                except Exception:
                                    pass
                        return file_name
                    except Exception:
                        return None

                with ThreadPoolExecutor(max_workers=min(20, len(file_list))) as executor:
                    future_to_file = {executor.submit(extract_file, fn): fn for fn in file_list}
                    for future in as_completed(future_to_file):
                        try:
                            result = future.result()
                            if result:
                                extracted_files.append(result)
                        except Exception:
                            pass
            return extracted_files
        except Exception:
            return []

    def _find_package_description_xml(self, files: List[str]) -> Optional[str]:
        for file_name in files:
            if os.path.basename(file_name).lower() == TaxConstants.PACKAGE_DESCRIPTION_FILE:
                return file_name
        for file_name in files:
            if file_name.lower().endswith(".xml"):
                if not self.temp_dir:
                    continue
                file_path = os.path.join(self.temp_dir, file_name)
                try:
                    tree = ET.parse(file_path)
                    root = tree.getroot()
                    if root.tag.endswith("ТрансИнф") or root.find(".//документ") is not None:
                        return file_name
                except Exception:
                    continue
        return None

    def _analyze_package(self) -> Optional[Dict[str, Any]]:
        try:
            if not self.xml_path or not os.path.exists(self.xml_path):
                return None
            with ThreadPoolExecutor(max_workers=FileConstants.MAX_THREAD_WORKERS) as executor:
                parse_future = executor.submit(self._parse_xml_file, self.xml_path)
                file_info_future = executor.submit(self._prepare_file_info)
                xml_data = parse_future.result()
                if not xml_data:
                    return None
                file_info = file_info_future.result()
                metadata_future = executor.submit(self._extract_metadata_from_xml, xml_data)
                metadata = metadata_future.result()
            return {
                "metadata": metadata,
                "file_info": file_info,
                "xml_path": self.xml_path,
                "bin_dir": self.bin_dir,
                "output_dir": self.output_dir,
            }
        except Exception:
            return None

    def _parse_xml_file(self, xml_path: str) -> Optional[ET.Element]:
        try:
            tree = ET.parse(xml_path)
            return tree.getroot()
        except Exception:
            return None

    def _prepare_file_info(self) -> Dict[str, Any]:
        try:
            if not self.temp_dir:
                return {}
            all_files = []
            for root, _, files in os.walk(self.temp_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(file_path, self.temp_dir)
                    file_size = os.path.getsize(file_path)
                    file_ext = os.path.splitext(file)[1].lower()
                    all_files.append({
                        "path": file_path,
                        "rel_path": rel_path,
                        "size": file_size,
                        "ext": file_ext,
                        "type": self._determine_file_type(file_ext),
                    })
            file_types = {}
            for fi in all_files:
                ft = fi["type"]
                file_types.setdefault(ft, []).append(fi)
            return {"all_files": all_files, "by_type": file_types, "count": len(all_files)}
        except Exception:
            return {}

    def _determine_file_type(self, ext: str) -> str:
        ext = ext.lower()
        if ext == ".xml":
            return "xml"
        elif ext == ".pdf":
            return "pdf"
        elif ext in (".sig", ".p7s", ".p7m"):
            return "signature"
        elif ext in (".bin", ".zip"):
            return "container"
        elif ext in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif"):
            return "image"
        return "other"

    def _extract_metadata_from_xml(self, root: Optional[ET.Element]) -> Dict[str, Any]:
        if not root:
            return {}
        try:
            metadata = dict(root.attrib)
            documents = []
            for doc_elem in root.findall(".//Документ"):
                doc_info = dict(doc_elem.attrib)
                files = [dict(fe.attrib) for fe in doc_elem.findall(".//Файл")]
                doc_info["files"] = files
                documents.append(doc_info)
            metadata["documents"] = documents
            return metadata
        except Exception:
            return {}

    def _unpack_documents(self) -> Dict[str, List[str]]:
        try:
            package_info = self._analyze_package()
            if not package_info:
                return {}
            unpacked_files = {"xml": [], "pdf": [], "other": [], "signatures": []}
            content_tasks = []
            signature_tasks = []

            for fi in package_info["file_info"]["all_files"]:
                if fi["type"] in ("xml", "pdf", "container"):
                    content_tasks.append(fi["path"])
                if fi["type"] == "signature":
                    signature_tasks.append(fi["path"])

            def unpack_task(task):
                return self._unpack_document(task)

            if content_tasks:
                with ThreadPoolExecutor(max_workers=min(10, len(content_tasks))) as executor:
                    future_to_task = {executor.submit(unpack_task, t): t for t in content_tasks}
                    for future in as_completed(future_to_task):
                        try:
                            output_path = future.result()
                            if output_path:
                                file_ext = os.path.splitext(output_path)[1].lower()
                                if file_ext == ".xml":
                                    unpacked_files["xml"].append(output_path)
                                elif file_ext == ".pdf":
                                    unpacked_files["pdf"].append(output_path)
                                elif file_ext in (".sig", ".p7s", ".p7m"):
                                    unpacked_files["signatures"].append(output_path)
                                else:
                                    unpacked_files["other"].append(output_path)
                        except Exception:
                            pass

            if signature_tasks:
                with ThreadPoolExecutor(max_workers=min(10, len(signature_tasks))) as executor:
                    future_to_task = {executor.submit(unpack_task, t): t for t in signature_tasks}
                    for future in as_completed(future_to_task):
                        try:
                            output_path = future.result()
                            if output_path:
                                unpacked_files["signatures"].append(output_path)
                        except Exception:
                            pass

            return unpacked_files
        except Exception:
            return {}

    def _unpack_document(self, bin_filename: str) -> Optional[str]:
        if not self.bin_dir or not self.output_dir:
            return None
        bin_path = bin_filename if os.path.isabs(bin_filename) else os.path.join(self.bin_dir, bin_filename)
        if not os.path.exists(bin_path):
            return None
        try:
            rel_name = os.path.relpath(bin_path, self.bin_dir) if self.bin_dir else os.path.basename(bin_path)
            output_path = os.path.join(self.output_dir, rel_name)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            try:
                with open(bin_path, "rb") as f:
                    data = f.read()
            except (IOError, OSError):
                return None

            format_hint = None
            if len(data) >= 4:
                header = data[:4]
                if header.startswith(b"\x1f\x8b"):
                    format_hint = "gzip"
                elif header.startswith(b"PK\x03\x04"):
                    format_hint = "zip"
                elif header.startswith(b"BZh"):
                    format_hint = "bzip2"

            is_xml = self._is_xml_data(data)
            is_pdf = data.startswith(b"%PDF-")

            file_ext = ".bin"
            decompressed_data = data

            if is_xml:
                file_ext = ".xml"
            elif is_pdf:
                file_ext = ".pdf"
            elif format_hint:
                success, decompressed, _ = self._try_decompress(data, format_hint)
                if success:
                    decompressed_data = decompressed
                    if self._is_xml_data(decompressed_data):
                        file_ext = ".xml"
                    elif decompressed_data.startswith(b"%PDF-"):
                        file_ext = ".pdf"
                    elif self._is_image_data(decompressed_data):
                        file_ext = ".jpg"
                    elif self._is_signature_data(decompressed_data):
                        file_ext = ".sig"
            else:
                if self._is_image_data(data):
                    file_ext = ".jpg"
                elif self._is_signature_data(data):
                    file_ext = ".sig"

            if file_ext != ".bin" or not output_path.lower().endswith(file_ext):
                output_path = os.path.splitext(output_path)[0] + file_ext

            try:
                with open(output_path, "wb") as f:
                    f.write(decompressed_data)
            except (IOError, OSError):
                return None

            return output_path if os.path.exists(output_path) else None
        except Exception:
            return None

    def _is_xml_data(self, data: bytes) -> bool:
        try:
            data_start = data[:100].decode("utf-8", errors="ignore").strip()
            return data_start.startswith("<?xml") or data_start.startswith("<")
        except Exception:
            return False

    def _try_decompress(self, data: bytes, format_hint: Optional[str] = None) -> Tuple[bool, bytes, Optional[str]]:
        attempts = []
        if format_hint:
            attempts.append(format_hint)
        attempts.extend(["zlib", "gzip", "bzip2", "zip"])

        for fmt in attempts:
            try:
                if fmt == "gzip":
                    import gzip
                    return True, gzip.decompress(data), "gzip"
                elif fmt == "zip":
                    import io
                    with io.BytesIO(data) as bs:
                        with zipfile.ZipFile(bs) as zf:
                            first_file = zf.namelist()[0]
                            return True, zf.read(first_file), "zip"
                elif fmt == "bzip2":
                    import bz2
                    return True, bz2.decompress(data), "bzip2"
                elif fmt == "zlib":
                    return True, zlib.decompress(data), "zlib"
            except Exception:
                pass
        return False, data, None

    def _is_image_data(self, data: bytes) -> bool:
        return (
            data.startswith(b"\xff\xd8\xff")
            or data.startswith(b"\x89PNG\r\n\x1a\n")
            or data.startswith(b"GIF87a")
            or data.startswith(b"GIF89a")
            or data.startswith(b"BM")
            or data.startswith(b"II*\x00")
            or data.startswith(b"MM\x00*")
        )

    def _is_signature_data(self, data: bytes) -> bool:
        if b"-----BEGIN PKCS7-----" in data:
            return True
        if data.startswith(b"0\x82") and (b"CMS" in data[:100] or len(data) < 5000):
            return True
        return False


def is_fns_archive(file_path: str) -> bool:
    """Проверяет, является ли ZIP-архив архивом ФНС."""
    if not zipfile.is_zipfile(file_path):
        return False
    try:
        with zipfile.ZipFile(file_path, "r") as zip_ref:
            file_list = zip_ref.namelist()

            has_package_description = any(
                os.path.basename(fn).lower() == TaxConstants.PACKAGE_DESCRIPTION_FILE
                for fn in file_list
            )
            if has_package_description:
                return True

            has_bin = any(fn.lower().endswith(".bin") for fn in file_list)
            has_xml = any(fn.lower().endswith(".xml") for fn in file_list)

            if has_bin and has_xml:
                for fn in file_list:
                    if fn.lower().endswith(".xml"):
                        temp_dir = None
                        try:
                            temp_dir = tempfile.mkdtemp(prefix=FileConstants.FNS_CHECK_PREFIX)
                            zip_ref.extract(fn, temp_dir)
                            xml_path = os.path.join(temp_dir, os.path.basename(fn))
                            tree = ET.parse(xml_path)
                            root = tree.getroot()
                            if root.tag.endswith("ТрансИнф") or root.find(".//документ") is not None:
                                return True
                        except Exception:
                            pass
                        finally:
                            if temp_dir:
                                shutil.rmtree(temp_dir, ignore_errors=True)
                return True
    except Exception:
        pass
    return False


def process_fns_archive(file_path: str) -> Dict[str, Any]:
    """Обрабатывает архив ФНС."""
    processor = FNSPackageProcessor()
    try:
        return processor.process_fns_archive(file_path)
    finally:
        processor.cleanup()
