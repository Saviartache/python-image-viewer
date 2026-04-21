import tempfile
from typing import Any, Dict, Optional

import fitz
from PIL import Image

from ..data_extractor import XMLDataExtractor


class TemplateFiller:
    @staticmethod
    def fill_template(
        template_path: str,
        xml_file_path: str,
        fields: list,
        xml_data: Dict[str, Any],
    ) -> Optional[str]:
        try:
            if template_path.lower().endswith((".tif", ".tiff")):
                return TemplateFiller._fill_tif_template(
                    template_path, xml_file_path, fields, xml_data
                )
            else:
                return TemplateFiller._fill_pdf_template(
                    template_path, xml_file_path, fields, xml_data
                )
        except Exception as e:
            import traceback

            traceback.print_exc()
            return None

    @staticmethod
    def _fill_tif_template(
        template_path: str,
        xml_file_path: str,
        fields: list,
        xml_data: Dict[str, Any],
    ) -> Optional[str]:
        try:
            img = Image.open(template_path)

            for field in fields:
                field_name = field.get("name", "")
                xpath = field.get("xpath", "")
                value = TemplateFiller._get_value(
                    xml_data, xpath, field_name, xml_file_path, field
                )
                if value:
                    pass

            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".tif")
            temp_file.close()
            filled_path = temp_file.name
            img.save(filled_path)

            return filled_path
        except Exception as e:
            return None

    @staticmethod
    def _fill_pdf_template(
        template_path: str,
        xml_file_path: str,
        fields: list,
        xml_data: Dict[str, Any],
    ) -> Optional[str]:
        try:
            pdf_doc = fitz.open(template_path)
            filled_count = 0
            
            fields_by_page = {}
            for field in fields:
                page_num = field.get("page", 0)
                if page_num not in fields_by_page:
                    fields_by_page[page_num] = []
                fields_by_page[page_num].append(field)
            
            for page_num in range(len(pdf_doc)):
                if page_num not in fields_by_page:
                    continue
                    
                page = pdf_doc[page_num]
                page_fields = fields_by_page[page_num]
                
                for field in page_fields:
                    field_name = field.get("name", "")
                    xpath = field.get("xpath", "")
                    value = TemplateFiller._get_value(
                        xml_data, xpath, field_name, xml_file_path, field
                    )
                    if value:
                        filled_count += 1
                        pdf_x = field.get("x", 0)
                        pdf_y = field.get("y", 0)
                        pdf_width = field.get("width", 100)
                        pdf_height = field.get("height", 20)
                        
                        font_family = field.get("font_family", "Times New Roman")
                        font_size = field.get("font_size", 12)
                        letter_spacing = field.get("letter_spacing", 1.9)
                        line_height = field.get("line_height", 1.0)
                        horizontal_align = field.get("horizontal_align", "Слева")
                        vertical_align = field.get("vertical_align", "Центр")
                        text_indent = field.get("text_indent", 0.0)
                        date_split = field.get("date_split", None)
                        
                        if date_split and isinstance(value, str):
                            parts = value.split(".")
                            if len(parts) == 3:
                                spacing1 = date_split.get("spacing1", 0.0)
                                spacing2 = date_split.get("spacing2", 0.0)
                                value_parts = [parts[0], parts[1], parts[2]]
                            else:
                                value_parts = [value]
                        else:
                            value_parts = [value]
                        
                        rect = fitz.Rect(pdf_x, pdf_y, pdf_x + pdf_width, pdf_y + pdf_height)
                        
                        try:
                            from fitz import TextWriter
                            writer = TextWriter(page.rect)
                            
                            fontname = f"{font_family}-Regular"
                            try:
                                writer.set_font(fontname, fontsize=font_size)
                            except:
                                writer.set_font("helv", fontsize=font_size)
                            
                            if len(value_parts) == 3:
                                base_x = pdf_x + text_indent
                                
                                part_widths = []
                                for part in value_parts:
                                    if letter_spacing != 0.0:
                                        part_width = len(part) * font_size * 0.6 + (len(part) - 1) * letter_spacing
                                    else:
                                        part_width = len(part) * font_size * 0.6
                                    part_widths.append(part_width)
                                
                                total_width = sum(part_widths) + spacing1 + spacing2
                                
                                if horizontal_align == "Центр":
                                    current_x = base_x + (pdf_width - total_width) / 2
                                elif horizontal_align == "Справа":
                                    current_x = base_x + pdf_width - total_width
                                else:
                                    current_x = base_x
                                
                                for i, part in enumerate(value_parts):
                                    part_width = part_widths[i]
                                    text_rect = fitz.Rect(current_x, pdf_y, current_x + part_width, pdf_y + pdf_height)
                                    
                                    if vertical_align == "Центр":
                                        text_rect.y0 = pdf_y + (pdf_height / 2)
                                    elif vertical_align == "Снизу":
                                        text_rect.y0 = pdf_y + pdf_height
                                    else:
                                        text_rect.y0 = pdf_y
                                    
                                    if letter_spacing != 0.0:
                                        char_x = current_x
                                        for char in part:
                                            char_width = font_size * 0.6
                                            char_rect = fitz.Rect(char_x, pdf_y, char_x + char_width, pdf_y + pdf_height)
                                            if vertical_align == "Центр":
                                                char_rect.y0 = pdf_y + (pdf_height / 2)
                                            elif vertical_align == "Снизу":
                                                char_rect.y0 = pdf_y + pdf_height
                                            else:
                                                char_rect.y0 = pdf_y
                                            writer.append(char_rect, char)
                                            char_x += char_width + letter_spacing
                                    else:
                                        writer.append(text_rect, part)
                                    
                                    if i < 2:
                                        spacing = spacing1 if i == 0 else spacing2
                                        current_x += part_width + spacing
                                
                                writer.write_text(page)
                            else:
                                available_width = pdf_width - text_indent - 4
                                line_height_scaled = font_size * line_height
                                
                                def calculate_text_width(text):
                                    if letter_spacing != 0.0:
                                        return len(text) * font_size * 0.6 + (len(text) - 1) * letter_spacing
                                    else:
                                        return len(text) * font_size * 0.6
                                
                                def wrap_text(text, max_width):
                                    words = text.split()
                                    if not words:
                                        return []
                                    
                                    lines = []
                                    current_line = []
                                    current_width = 0
                                    
                                    for word in words:
                                        word_width = calculate_text_width(word)
                                        space_width = calculate_text_width(" ") if current_line else 0
                                        
                                        if current_line and current_width + space_width + word_width > max_width:
                                            lines.append(" ".join(current_line))
                                            current_line = [word]
                                            current_width = word_width
                                        else:
                                            if current_line:
                                                current_width += space_width
                                            current_line.append(word)
                                            current_width += word_width
                                    
                                    if current_line:
                                        lines.append(" ".join(current_line))
                                    
                                    return lines
                                
                                text_lines = wrap_text(value, available_width)
                                
                                if not text_lines:
                                    text_lines = [value]
                                
                                total_text_height = len(text_lines) * line_height_scaled
                                
                                if vertical_align == "Центр":
                                    start_y = pdf_y + (pdf_height - total_text_height) / 2
                                elif vertical_align == "Снизу":
                                    start_y = pdf_y + pdf_height - total_text_height - 2
                                else:
                                    start_y = pdf_y + 2
                                
                                base_text_x = pdf_x + text_indent + 2
                                
                                for line_idx, line in enumerate(text_lines):
                                    line_width = calculate_text_width(line)
                                    
                                    if horizontal_align == "Центр":
                                        text_x = base_text_x + (available_width - line_width) / 2
                                    elif horizontal_align == "Справа":
                                        text_x = base_text_x + available_width - line_width
                                    else:
                                        text_x = base_text_x
                                    
                                    line_y = start_y + line_idx * line_height_scaled
                                    
                                    text_rect = fitz.Rect(text_x, line_y, text_x + line_width, line_y + font_size)
                                    
                                    if letter_spacing != 0.0:
                                        char_x = text_x
                                        for char in line:
                                            char_width = font_size * 0.6
                                            char_rect = fitz.Rect(char_x, line_y, char_x + char_width, line_y + font_size)
                                            writer.append(char_rect, char)
                                            char_x += char_width + letter_spacing
                                    else:
                                        line_rect = fitz.Rect(text_x, line_y, text_x + line_width, line_y + font_size)
                                        writer.append(line_rect, line)
                                
                                writer.write_text(page)
                        except Exception as e:
                            try:
                                point = fitz.Point(pdf_x + text_indent, pdf_y + font_size)
                                page.insert_text(point, value, fontsize=font_size, fontname=font_family)
                            except:
                                pass

            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            temp_file.close()
            filled_path = temp_file.name
            pdf_doc.save(filled_path)
            pdf_doc.close()

            return filled_path
        except Exception as e:
            import traceback
            traceback.print_exc()
            return None

    @staticmethod
    def _get_value(
        xml_data: Dict[str, Any],
        xpath: str,
        field_name: str,
        xml_file_path: str,
        field: Dict[str, Any] = None,
    ) -> Optional[str]:
        if not xpath:
            return TemplateFiller._get_value_by_name(xml_data, field_name)

        if not xpath.startswith(".") and not xpath.startswith("/"):
            return xpath

        try:
            context = field.get("context") if isinstance(field, dict) else None
            value = XMLDataExtractor.get_value_by_path(xml_file_path, xpath, context)
            if value:
                return value
            else:
                pass
        except Exception as e:
            import traceback

            traceback.print_exc()

        return TemplateFiller._get_value_by_name(xml_data, field_name)

    @staticmethod
    def _get_value_by_name(xml_data: Dict[str, Any], field_name: str) -> Optional[str]:
        field_name_lower = field_name.lower()

        def search_dict(d, name, depth=0):
            if depth > 10:
                return None
            if isinstance(d, dict):
                for key, value in d.items():
                    if name in key.lower():
                        if isinstance(value, str):
                            return value
                        elif isinstance(value, dict):
                            result = search_dict(value, name, depth + 1)
                            if result:
                                return result
                    if isinstance(value, dict):
                        result = search_dict(value, name, depth + 1)
                        if result:
                            return result
                    elif isinstance(value, str) and name in value.lower():
                        return value
            return None

        result = search_dict(xml_data, field_name_lower)
        if not result:
            pass

        return result
