"""PII detection for column names and sample values."""

import re
from typing import Any, Optional

PII_COLUMN_PATTERNS = {
    "email": [re.compile(r"(?i)(email|e_mail|e-mail|mail_addr|email_addr)")],
    "phone": [re.compile(r"(?i)(phone|tel|mobile|cell|fax|telephone|contact_no|phone_no)")],
    "ssn": [re.compile(r"(?i)(ssn|social_security|social_sec|soc_sec)")],
    "aadhaar": [re.compile(r"(?i)(aadhaar|aadhar|uid_number|unique_id)")],
    "pan": [re.compile(r"(?i)(pan_number|pan_no|pan_card|permanent_account)")],
    "credit_card": [re.compile(r"(?i)(credit_card|cc_number|card_no|card_number|cc_num)")],
    "bank_account": [re.compile(r"(?i)(bank_account|bank_acct|acct_no|account_no|account_number|iban|swift)")],
    "tax_id": [re.compile(r"(?i)(tax_id|tax_number|taxpayer|ein|tin|vat_no|gst_no|tax_reg)")],
    "date_of_birth": [re.compile(r"(?i)(dob|date_of_birth|birth_date|birthday|born_on)")],
    "passport": [re.compile(r"(?i)(passport|passport_no|passport_number)")],
    "salary": [re.compile(r"(?i)(salary|compensation|wage|pay_rate|gross_pay|net_pay|ctc|annual_salary)")],
    "address": [re.compile(r"(?i)(address|street_addr|home_addr|res_addr)")],
    "national_id": [re.compile(r"(?i)(national_id|national_no|identity_no|id_number|id_no|citizen_id)")],
}

PII_VALUE_PATTERNS = {
    "email": re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"),
    "phone": re.compile(r"^[\+]?[\d\s\-\(\)]{7,15}$"),
    "ssn": re.compile(r"^\d{3}-?\d{2}-?\d{4}$"),
    "aadhaar": re.compile(r"^\d{4}\s?\d{4}\s?\d{4}$"),
    "credit_card": re.compile(r"^\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}$"),
}


def detect_pii_field(column_name: str, sample_values: list[Any]) -> tuple[bool, Optional[str]]:
    """Detect if a field contains PII based on column name and sample values."""
    # 1. Column name patterns (strongest signal)
    for pii_type, patterns in PII_COLUMN_PATTERNS.items():
        for pattern in patterns:
            if pattern.search(column_name):
                return True, pii_type

    # 2. Value patterns (per-type check — fixed from gap 6)
    if sample_values:
        non_null = [str(v) for v in sample_values if v is not None and str(v).strip()]
        if non_null:
            check_count = min(5, len(non_null))
            for pii_type, pattern in PII_VALUE_PATTERNS.items():
                type_matches = sum(
                    1 for val in non_null[:check_count] if pattern.match(val.strip())
                )
                if type_matches >= check_count * 0.6:
                    return True, pii_type
    return False, None


def get_pii_summary(fields: list[dict]) -> dict:
    pii_fields = [f for f in fields if f.get("is_pii")]
    total = len(fields)
    return {
        "pii_count": len(pii_fields),
        "pii_fields": [{"name": f["name"], "pii_type": f.get("pii_type")} for f in pii_fields],
        "pii_score": round(len(pii_fields) / max(total, 1), 3),
    }