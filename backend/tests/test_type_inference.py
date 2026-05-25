from app.utils.type_inference import infer_column_type


class TestTypeInference:
    def test_integer(self):
        assert infer_column_type([1, 2, 3, 4, 5]) == "integer"

    def test_float(self):
        assert infer_column_type([1.5, 2.3, 3.7]) == "float"

    def test_string(self):
        assert infer_column_type(["hello", "world", "test"]) == "string"

    def test_date(self):
        assert infer_column_type(["2024-01-15", "2024-02-20", "2024-03-10"]) == "date"

    def test_datetime(self):
        assert infer_column_type(["2024-01-15 10:30:00", "2024-02-20 14:45:00"]) == "datetime"

    def test_boolean(self):
        assert infer_column_type(["true", "false", "yes", "no"]) == "boolean"

    def test_mixed_int_float(self):
        assert infer_column_type([1, 2.5, 3, 4.7]) == "float"

    def test_empty(self):
        assert infer_column_type([]) == "string"

    def test_string_integers(self):
        assert infer_column_type(["100", "200", "300"]) == "integer"