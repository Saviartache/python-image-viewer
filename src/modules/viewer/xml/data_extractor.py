"""
Экстрактор данных из XML-документов.
"""

import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional


class XMLDataExtractor:
    """Извлечение структурированных данных из XML."""

    @staticmethod
    def extract_all_data(xml_file_path: str) -> Dict[str, Any]:
        try:
            tree = ET.parse(xml_file_path)
            root = tree.getroot()
            data = XMLDataExtractor._element_to_dict(root, [])
            knd = XMLDataExtractor._find_knd_recursive(data)
            if knd:
                data["knd"] = knd
            return data
        except Exception:
            return {}

    @staticmethod
    def _element_to_dict(element: ET.Element, path: List[str], max_depth: int = 50) -> Dict[str, Any]:
        if len(path) > max_depth:
            return {}
        current_path = path + [element.tag]
        result = {}
        if element.attrib:
            result["_attributes"] = dict(element.attrib)
        text_content = (element.text or "").strip()
        if text_content:
            result["_text"] = text_content
        tail_content = (element.tail or "").strip()
        if tail_content:
            result["_tail"] = tail_content

        children_by_tag = {}
        for child in element:
            children_by_tag.setdefault(child.tag, []).append(child)

        for tag, children in children_by_tag.items():
            if len(children) == 1:
                child_dict = XMLDataExtractor._element_to_dict(children[0], current_path, max_depth)
                if child_dict:
                    result[tag] = child_dict
                else:
                    child_item = {}
                    if children[0].attrib:
                        child_item["_attributes"] = dict(children[0].attrib)
                    child_text = (children[0].text or "").strip()
                    if child_text:
                        child_item["_text"] = child_text
                    if child_item:
                        result[tag] = child_item
            else:
                child_list = []
                for child in children:
                    child_dict = XMLDataExtractor._element_to_dict(child, current_path, max_depth)
                    if child_dict:
                        child_list.append(child_dict)
                    else:
                        child_item = {}
                        if child.attrib:
                            child_item["_attributes"] = dict(child.attrib)
                        child_text = (child.text or "").strip()
                        if child_text:
                            child_item["_text"] = child_text
                        if child_item:
                            child_list.append(child_item)
                if child_list:
                    result[tag] = child_list

        if not result and not list(element):
            return {"_empty": True}
        return result

    @staticmethod
    def _find_knd_recursive(data) -> Optional[str]:
        if isinstance(data, dict):
            if "_attributes" in data:
                knd = data["_attributes"].get("КНД") or data["_attributes"].get("knd")
                if knd:
                    return str(knd)
            for key, value in data.items():
                if key.startswith("_"):
                    continue
                knd = XMLDataExtractor._find_knd_recursive(value)
                if knd:
                    return knd
        elif isinstance(data, list):
            for item in data:
                knd = XMLDataExtractor._find_knd_recursive(item)
                if knd:
                    return knd
        return None

    @staticmethod
    def find_xml_tags_by_text(xml_file_path: str, search_text: str) -> List[Dict[str, Any]]:
        try:
            tree = ET.parse(xml_file_path)
            root = tree.getroot()
            results = []
            if not search_text or not search_text.strip():
                XMLDataExtractor._extract_all_elements_with_attributes(root, [], results)
            else:
                XMLDataExtractor._search_in_element(root, search_text, [], results)
            return results
        except Exception:
            return []

    @staticmethod
    def _build_indexed_path(element, path, parent_element):
        """Build xpath path segment with sibling index for disambiguation.

        If an element has siblings with the same tag under the same parent,
        we append [N] (1-based) to make the path unique. For example:
          Документ/СпрОплМедУсл/НППлатМедУсл/ФИО  (only one ФИО under НППлатМедУсл)
          Документ/Строка[1]  vs  Документ/Строка[2]  (two Строка siblings)
        """
        tag_part = element.tag
        if parent_element is not None:
            siblings = [c for c in parent_element if c.tag == element.tag]
            if len(siblings) > 1:
                try:
                    idx = siblings.index(element)
                    tag_part = f"{element.tag}[{idx + 1}]"
                except ValueError:
                    pass
        current_path = path + [tag_part]
        return current_path

    @staticmethod
    def _extract_all_elements_with_attributes(element, path, results, parent_element=None):
        current_path = XMLDataExtractor._build_indexed_path(element, path, parent_element)
        if element.attrib:
            xpath = "/".join(current_path)
            if not xpath.startswith("."):
                xpath = "." + xpath
            context = XMLDataExtractor._get_element_context(element, path, parent_element)
            for attr_name, attr_value in element.attrib.items():
                results.append({
                    "path": f"{xpath}/@{attr_name}",
                    "tag": element.tag,
                    "attribute": attr_name,
                    "value": attr_value,
                    "attributes": element.attrib,
                    "text": (element.text or "").strip(),
                    "context": context,
                })
        for child in element:
            XMLDataExtractor._extract_all_elements_with_attributes(child, current_path, results, element)
        if not element.attrib and not list(element):
            text_content = (element.text or "").strip()
            if text_content:
                xpath = "/".join(current_path)
                if not xpath.startswith("."):
                    xpath = "." + xpath
                context = XMLDataExtractor._get_element_context(element, path, parent_element)
                results.append({
                    "path": xpath, "tag": element.tag,
                    "attributes": {}, "text": text_content, "context": context,
                })

    @staticmethod
    def _search_in_element(element, search_text, path, results, parent_element=None):
        if not search_text or not search_text.strip():
            return
        current_path = XMLDataExtractor._build_indexed_path(element, path, parent_element)
        search_lower = search_text.lower().strip()
        text_content = (element.text or "").strip()
        found_in_text = search_lower in text_content.lower() if text_content else False
        found_in_tag = search_lower in element.tag.lower()
        attr_matches = {}
        for an, av in element.attrib.items():
            if search_lower in str(an).lower() or search_lower in str(av).lower():
                attr_matches[an] = av
        found_in_attrs = bool(attr_matches)

        if found_in_text or found_in_tag or found_in_attrs:
            xpath = "/".join(current_path)
            if not xpath.startswith("."):
                xpath = "." + xpath
            context = XMLDataExtractor._get_element_context(element, path, parent_element)
            if found_in_attrs and element.attrib:
                for an, av in element.attrib.items():
                    if search_lower in str(an).lower() or search_lower in str(av).lower():
                        results.append({
                            "path": f"{xpath}/@{an}", "tag": element.tag,
                            "attribute": an, "value": av,
                            "attributes": element.attrib, "text": text_content,
                            "attr_matches": {an: av}, "context": context,
                        })
            else:
                results.append({
                    "path": xpath, "tag": element.tag,
                    "text": text_content, "attributes": element.attrib,
                    "attr_matches": attr_matches, "context": context,
                })
        for child in element:
            XMLDataExtractor._search_in_element(child, search_text, current_path, results, element)

    @staticmethod
    def _get_element_context(element, parent_path, parent_element=None):
        context = {
            "parent_path": "/".join(parent_path) if parent_path else "",
            "parent_tag": parent_path[-1] if parent_path else "",
            "sibling_index": 0,
            "parent_attributes": {},
        }
        if parent_element is not None:
            context["parent_attributes"] = dict(parent_element.attrib)
            siblings = [c for c in parent_element if c.tag == element.tag]
            if len(siblings) > 1:
                try:
                    context["sibling_index"] = siblings.index(element)
                except ValueError:
                    pass
        return context

    @staticmethod
    def _strip_root_tag(xpath: str, root_tag: str) -> str:
        """Strip leading root element tag from xpath since root.find() searches relative to root."""
        if xpath == root_tag:
            return ""
        if xpath.startswith(root_tag + "/"):
            return xpath[len(root_tag) + 1:]
        return xpath

    @staticmethod
    def _resolve_element_by_path(root: ET.Element, element_path: str) -> Optional[ET.Element]:
        """Resolve an element supporting indexed paths like Tag[1]/Child[2].

        Handles paths with [N] indices (1-based, as in XPath convention)
        and plain paths without indices.
        """
        if not element_path:
            return root

        parts = element_path.split("/")
        current_elements = [root]

        for part in parts:
            if not current_elements:
                return None

            # Parse tag name and optional index: "Tag[2]" -> ("Tag", 2)
            tag = part
            index = None
            if "[" in part and part.endswith("]"):
                bracket_pos = part.index("[")
                tag = part[:bracket_pos]
                try:
                    index = int(part[bracket_pos + 1:-1])
                except ValueError:
                    return None

            # Find all children with this tag across current elements
            # (normally current_elements has one item)
            parent = current_elements[0]
            children = [c for c in parent if c.tag == tag]

            if not children:
                return None

            if index is not None:
                # 1-based index
                if 1 <= index <= len(children):
                    current_elements = [children[index - 1]]
                else:
                    return None
            else:
                # No index - take the first match
                current_elements = [children[0]]

        return current_elements[0] if current_elements else None

    @staticmethod
    def get_value_by_path(xml_file_path: str, xpath: str, context=None) -> Optional[str]:
        try:
            tree = ET.parse(xml_file_path)
            root = tree.getroot()
            if xpath.startswith("."):
                xpath = xpath[1:]
            if xpath.startswith("/"):
                xpath = xpath[1:]

            root_tag = root.tag

            if "/@" in xpath:
                element_path, attr_name = xpath.rsplit("/@", 1)
                if element_path.startswith("."):
                    element_path = element_path[1:]
                if element_path.startswith("/"):
                    element_path = element_path[1:]

                element_path = XMLDataExtractor._strip_root_tag(element_path, root_tag)

                if not element_path:
                    # Attribute is on root element itself
                    if attr_name in root.attrib:
                        return root.attrib[attr_name]
                    return None

                element = XMLDataExtractor._resolve_element_by_path(root, element_path)
                if element is not None and attr_name in element.attrib:
                    return element.attrib[attr_name]
                return None

            xpath = XMLDataExtractor._strip_root_tag(xpath, root_tag)

            if not xpath:
                # Path points to root element itself
                text_content = (root.text or "").strip()
                if text_content:
                    return text_content
                if root.attrib:
                    return list(root.attrib.values())[0]
                return None

            element = XMLDataExtractor._resolve_element_by_path(root, xpath)
            if element is not None:
                text_content = (element.text or "").strip()
                if text_content:
                    return text_content
                if element.attrib:
                    return list(element.attrib.values())[0]
            return None
        except Exception:
            return None
