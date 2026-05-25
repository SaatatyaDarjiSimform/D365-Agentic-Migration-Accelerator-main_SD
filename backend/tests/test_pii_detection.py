from app.utils.pii_detection import detect_pii_field


class TestPIIDetection:
    def test_email_column(self):
        is_pii, pt = detect_pii_field("email", ["test@test.com"])
        assert is_pii is True and pt == "email"

    def test_phone_column(self):
        is_pii, pt = detect_pii_field("phone_number", [])
        assert is_pii is True and pt == "phone"

    def test_ssn_column(self):
        is_pii, pt = detect_pii_field("ssn", ["123-45-6789"])
        assert is_pii is True and pt == "ssn"

    def test_bank_account_column(self):
        is_pii, pt = detect_pii_field("bank_account_no", [])
        assert is_pii is True and pt == "bank_account"

    def test_salary_column(self):
        is_pii, pt = detect_pii_field("annual_salary", [50000])
        assert is_pii is True and pt == "salary"

    def test_non_pii_column(self):
        is_pii, pt = detect_pii_field("account_code", ["ACC-001"])
        assert is_pii is False and pt is None

    def test_email_value_pattern(self):
        is_pii, pt = detect_pii_field("contact_info", ["john@test.com", "jane@test.com", "bob@test.com"])
        assert is_pii is True and pt == "email"

    def test_tax_id_column(self):
        is_pii, pt = detect_pii_field("tax_id_number", [])
        assert is_pii is True and pt == "tax_id"

    def test_aadhaar_column(self):
        is_pii, pt = detect_pii_field("aadhaar_no", [])
        assert is_pii is True and pt == "aadhaar"