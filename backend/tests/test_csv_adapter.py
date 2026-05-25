import pytest, pandas as pd, csv, os
from app.adapters.csv_adapter import CSVAdapter
from app.adapters.base import ConnectionResult


class TestCSVAdapterConnect:
    def test_connect_success(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        r = a.connect()
        assert isinstance(r, ConnectionResult)
        assert r.success is True
        assert r.tables_discovered == 4
        assert a.is_connected is True

    def test_connect_empty_directory(self, csv_directory_empty):
        a = CSVAdapter({"directory": csv_directory_empty})
        r = a.connect()
        assert r.success is False
        assert r.error == "NO_FILES_FOUND"

    def test_disconnect(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        a.disconnect()
        assert a.is_connected is False


class TestCSVAdapterListTables:
    def test_list_tables_returns_all(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        tables = a.list_tables()
        assert len(tables) == 4
        assert {t.name for t in tables} == {"gl_accounts", "customers", "vendors", "items"}

    def test_list_tables_module_hints(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        tm = {t.name: t for t in a.list_tables()}
        assert tm["gl_accounts"].module_hint == "Finance"
        assert tm["gl_accounts"].submodule_hint == "General Ledger"
        assert tm["customers"].module_hint == "Finance"
        assert tm["customers"].submodule_hint == "Accounts Receivable"


class TestCSVAdapterGetSchema:
    def test_schema_returns_column_names(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        s = a.get_schema("customers")
        assert s.table_name == "customers"
        assert len(s.fields) == 9  # Strict column count check
        
    def test_schema_raw_types_are_string(self, csv_directory):
        """M1 Strict Scope: CSV Adapter must only return 'string' for all columns."""
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        s = a.get_schema("customers")
        for f in s.fields:
            assert f.inferred_type == "string"

    def test_schema_analysis_fields_are_default(self, csv_directory):
        """M1 Strict Scope: PII, PK, FK must be False/None until M2."""
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        s = a.get_schema("customers")
        for f in s.fields:
            assert f.is_pii is False
            assert f.pii_type is None
            assert f.is_primary_key_candidate is False
            assert f.is_foreign_key_hint is False
            assert f.nullable is True  # Unknown until M2

    def test_schema_nonexistent_table(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        with pytest.raises(ValueError, match="not found"):
            a.get_schema("nonexistent")


class TestCSVAdapterSampleRows:
    def test_sample_default(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        df = a.sample_rows("items", n=100)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 100

    def test_sample_larger_than_total(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        df = a.sample_rows("vendors", n=1000)
        assert len(df) == 30


class TestCSVAdapterFullExtract:
    def test_full_extract_yields_all(self, csv_directory):
        a = CSVAdapter({"directory": csv_directory})
        a.connect()
        total = sum(len(b) for b in a.full_extract("customers", batch_size=25))
        assert total == 100
