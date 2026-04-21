"""
Сервис парсинга налоговых XML-документов (Single Responsibility Principle).
"""

import os
import xml.etree.ElementTree as ET
from typing import Optional

from config.constants import TaxConstants


class XMLTaxDocument:
    """Модель налогового XML-документа."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.document_type = ""
        self.document_type_name = ""
        self.document_number = ""
        self.document_date = ""
        self.tax_year = ""
        self.organization_name = ""
        self.organization_inn = ""
        self.organization_kpp = ""
        self.signer_name = ""
        self.payer_info = {}
        self.beneficiary_info = {}
        self.payment_info = {}
        self.is_valid = False

        self._parse_file()

    def _parse_file(self):
        try:
            tree = ET.parse(self.file_path)
            root = tree.getroot()

            document = root.find(".//Документ")
            if document is not None:
                self.document_type = document.get("КНД", "")
                self.document_date = document.get("ДатаДок", "")
                self.tax_year = document.get("ОтчГод", "")
                self.document_type_name = TaxConstants.KND_NAMES.get(
                    self.document_type,
                    f"Неизвестный тип документа (КНД {self.document_type})",
                )

                np_info = document.find(".//СвНП")
                if np_info is not None:
                    np_ul = np_info.find(".//НПЮЛ")
                    if np_ul is not None:
                        self.organization_name = np_ul.get("НаимОрг", "").replace("&quot;", '"')
                        self.organization_inn = np_ul.get("ИННЮЛ", "")
                        self.organization_kpp = np_ul.get("КПП", "")

                signer = document.find(".//Подписант/ФИО")
                if signer is not None:
                    self.signer_name = (
                        f"{signer.get('Фамилия', '')} "
                        f"{signer.get('Имя', '')} "
                        f"{signer.get('Отчество', '')}"
                    )

                # Парсинг информации о платежах по типу КНД
                parsers = {
                    TaxConstants.KND_EDUCATION: self._parse_education_payment,
                    TaxConstants.KND_MEDICAL: self._parse_medical_payment,
                    TaxConstants.KND_FITNESS: self._parse_fitness_payment,
                    TaxConstants.KND_INSURANCE: self._parse_insurance_payment,
                    TaxConstants.KND_PENSION: self._parse_pension_payment,
                }
                parser = parsers.get(self.document_type)
                if parser:
                    parser(document)

                self.is_valid = True
        except Exception:
            self.is_valid = False

    def _get_document_type_code(self, code: str) -> str:
        return TaxConstants.DOCUMENT_TYPE_CODES.get(
            code, f"Неизвестный тип документа (код {code})"
        )

    def _parse_person_info(self, element, fio_tag=".//ФИО", doc_tag=".//СведДок"):
        """Извлекает информацию о физическом лице."""
        if element is None:
            return {}
        fio = element.find(fio_tag)
        doc = element.find(doc_tag)
        return {
            "inn": element.get("ИНН", ""),
            "birth_date": element.get("ДатаРожд", ""),
            "last_name": fio.get("Фамилия", "") if fio is not None else "",
            "first_name": fio.get("Имя", "") if fio is not None else "",
            "middle_name": fio.get("Отчество", "") if fio is not None else "",
            "document_type": self._get_document_type_code(doc.get("КодВидДок", "")) if doc is not None else "",
            "document_number": doc.get("СерНомДок", "") if doc is not None else "",
            "document_date": doc.get("ДатаДок", "") if doc is not None else "",
        }

    def _parse_education_payment(self, document):
        payment_info = document.find(f".//{TaxConstants.XML_EDUCATION_PAYMENT}")
        if payment_info is not None:
            self.document_number = payment_info.get("НомерСправ", "")
            self.payment_info = {
                "number": payment_info.get("НомерСправ", ""),
                "correction_number": payment_info.get("НомКорр", ""),
                "form_of_education": "Очная" if payment_info.get("ПрФормОбуч") == "1" else "Заочная",
                "is_student": payment_info.get("ПрОбуч") == "1",
                "amount": payment_info.get("СуммаРасх", ""),
            }
            self.payer_info = self._parse_person_info(document.find(".//НППлатОбрУсл"))
            self.beneficiary_info = self._parse_person_info(document.find(".//Обучаемый"))

    def _parse_medical_payment(self, document):
        payment_info = document.find(f".//{TaxConstants.XML_MEDICAL_PAYMENT}")
        if payment_info is not None:
            self.document_number = payment_info.get("НомерСправ", "")
            self.payment_info = {
                "number": payment_info.get("НомерСправ", ""),
                "correction_number": payment_info.get("НомКорр", ""),
                "is_patient": payment_info.get("ПрПациент") == "1",
                "amount_code_1": payment_info.get("СуммаКод1", ""),
                "amount_code_2": payment_info.get("СуммаКод2", ""),
                "total_amount": str(
                    int(payment_info.get("СуммаКод1", "0"))
                    + int(payment_info.get("СуммаКод2", "0"))
                ),
            }
            self.payer_info = self._parse_person_info(document.find(".//НППлатМедУсл"))
            self.beneficiary_info = self._parse_person_info(document.find(".//Пациент"))

    def _parse_fitness_payment(self, document):
        payment_info = document.find(f".//{TaxConstants.XML_FITNESS_PAYMENT}")
        if payment_info is not None:
            self.document_number = payment_info.get("НомерСправ", "")
            self.payment_info = {
                "number": payment_info.get("НомерСправ", ""),
                "correction_number": payment_info.get("НомКорр", ""),
                "is_client": payment_info.get("ПрКлиент") == "1",
                "amount": payment_info.get("СуммаРасх", ""),
            }
            self.payer_info = self._parse_person_info(document.find(".//НППлатФизУсл"))
            self.beneficiary_info = self._parse_person_info(document.find(".//Клиент"))

    def _parse_insurance_payment(self, document):
        pass

    def _parse_pension_payment(self, document):
        pass

    def get_summary(self) -> str:
        if not self.is_valid:
            return "Недействительный документ"

        summary = f"{self.document_type_name}\n"
        summary += f"Номер: {self.document_number}, Дата: {self.document_date}, Год: {self.tax_year}\n"
        summary += f"Организация: {self.organization_name}\n"
        summary += f"ИНН/КПП: {self.organization_inn}/{self.organization_kpp}\n"

        if self.payment_info:
            if "amount" in self.payment_info:
                summary += f"Сумма: {self.payment_info['amount']} руб.\n"
            elif "total_amount" in self.payment_info:
                if self.document_type == TaxConstants.KND_MEDICAL:
                    summary += (
                        f"Сумма: {self.payment_info['total_amount']} руб. "
                        f"(Код 1: {self.payment_info.get('amount_code_1', '')} руб., "
                        f"Код 2: {self.payment_info.get('amount_code_2', '')} руб.)\n"
                    )
                else:
                    summary += f"Сумма: {self.payment_info['total_amount']} руб.\n"
        return summary

    def get_details(self) -> str:
        if not self.is_valid:
            return "Недействительный документ"

        details = f"=== {self.document_type_name} ===\n\n"
        details += f"Номер справки: {self.document_number}\n"
        details += f"Дата документа: {self.document_date}\n"
        details += f"Отчетный год: {self.tax_year}\n\n"
        details += "=== Организация ===\n\n"
        details += f"Наименование: {self.organization_name}\n"
        details += f"ИНН: {self.organization_inn}\n"
        details += f"КПП: {self.organization_kpp}\n"
        details += f"Подписант: {self.signer_name}\n\n"

        if self.payment_info:
            details += "=== Информация о платеже ===\n\n"
            payment_labels = {
                "number": "Номер справки",
                "correction_number": "Номер корректировки",
                "form_of_education": "Форма обучения",
                "amount": "Сумма расходов",
                "amount_code_1": "Сумма (код 1)",
                "amount_code_2": "Сумма (код 2)",
                "total_amount": "Общая сумма",
            }
            for key, value in self.payment_info.items():
                if key in ("is_patient", "is_client", "is_student") and value:
                    labels = {"is_patient": "Плательщик является пациентом",
                              "is_client": "Плательщик является клиентом",
                              "is_student": "Плательщик является обучающимся"}
                    details += f"{labels.get(key, key)}\n"
                elif key in payment_labels:
                    suffix = " руб." if "amount" in key.lower() or "сумма" in key.lower() else ""
                    details += f"{payment_labels[key]}: {value}{suffix}\n"
            details += "\n"

        if self.payer_info:
            details += "=== Информация о плательщике ===\n\n"
            details += self._format_person_info(self.payer_info)

        if self.beneficiary_info:
            details += "=== Информация о получателе услуг ===\n\n"
            details += self._format_person_info(self.beneficiary_info)

        return details

    def _format_person_info(self, info: dict) -> str:
        text = f"ФИО: {info.get('last_name', '')} {info.get('first_name', '')} {info.get('middle_name', '')}\n"
        text += f"ИНН: {info.get('inn', '')}\n"
        text += f"Дата рождения: {info.get('birth_date', '')}\n"
        text += f"Документ: {info.get('document_type', '')} {info.get('document_number', '')}\n"
        text += f"Дата выдачи: {info.get('document_date', '')}\n\n"
        return text


def is_tax_xml_file(file_path: str) -> bool:
    """Проверяет, является ли файл налоговым XML."""
    if not file_path.lower().endswith(".xml"):
        return False
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        document = root.find(".//Документ")
        if document is not None:
            knd = document.get("КНД")
            if knd:
                return True
    except Exception:
        pass
    return False


def parse_tax_xml_file(file_path: str) -> Optional[XMLTaxDocument]:
    """Парсит налоговый XML-файл."""
    if not is_tax_xml_file(file_path):
        return None
    return XMLTaxDocument(file_path)
