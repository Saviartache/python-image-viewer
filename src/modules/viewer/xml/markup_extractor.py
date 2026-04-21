"""
Экстрактор разметки из PDF/TIF шаблонов.
"""

import os
from typing import Any, Dict, List

import fitz
from PIL import Image


class MarkupExtractor:
    """Извлекает поля форм и аннотации из PDF-файлов."""

    @staticmethod
    def extract_markup(file_path: str) -> List[Dict[str, Any]]:
        try:
            if file_path.lower().endswith((".tif", ".tiff")):
                return MarkupExtractor._extract_from_tif(file_path)
            return MarkupExtractor._extract_from_pdf(file_path)
        except Exception:
            return []

    @staticmethod
    def _extract_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
        fields = []
        try:
            pdf_doc = fitz.open(pdf_path)
            if len(pdf_doc) == 0:
                pdf_doc.close()
                return fields

            for page_num in range(len(pdf_doc)):
                page = pdf_doc[page_num]
                for widget in page.widgets():
                    field_rect = widget.rect
                    if field_rect:
                        fields.append({
                            "name": widget.field_name or f"Поле_{len(fields) + 1}",
                            "x": field_rect.x0, "y": field_rect.y0,
                            "width": field_rect.width, "height": field_rect.height,
                            "xpath": "", "value": widget.field_value or "",
                            "type": widget.field_type_string or "text",
                            "from_markup": True, "page": page_num,
                        })
                for annot in page.annots():
                    annot_rect = annot.rect
                    annot_type = annot.type[1] if annot.type else "text"
                    annot_content = annot.info.get("content", "") or annot.info.get("title", "")
                    if annot_rect and annot_type in ("Text", "FreeText", "Widget"):
                        fields.append({
                            "name": annot_content[:50] if annot_content else f"Аннотация_{len(fields) + 1}",
                            "x": annot_rect.x0, "y": annot_rect.y0,
                            "width": max(annot_rect.width, 100),
                            "height": max(annot_rect.height, 20),
                            "xpath": "", "value": annot_content,
                            "type": annot_type.lower(),
                            "from_markup": True, "page": page_num,
                        })
            pdf_doc.close()
            return fields
        except Exception:
            return []

    @staticmethod
    def _extract_from_tif(tif_path: str) -> List[Dict[str, Any]]:
        try:
            img = Image.open(tif_path)
            _ = img.size
            return []
        except Exception:
            return []

    @staticmethod
    def has_markup(file_path: str) -> bool:
        try:
            if file_path.lower().endswith((".tif", ".tiff")):
                return False
            pdf_doc = fitz.open(file_path)
            if len(pdf_doc) == 0:
                pdf_doc.close()
                return False
            for page_num in range(len(pdf_doc)):
                page = pdf_doc[page_num]
                if list(page.widgets()) or list(page.annots()):
                    pdf_doc.close()
                    return True
            pdf_doc.close()
            return False
        except Exception:
            return False
