"""Factory for creating adapter instances based on type."""

from app.adapters.base import BaseAdapter
from app.adapters.csv_adapter import CSVAdapter
from app.adapters.multi_csv_adapter import MultiTableCSVAdapter
from app.adapters.excel_adapter import ExcelAdapter
from app.adapters.sap_adapter import SAPAdapter
from app.adapters.odbc_adapter import ODBCAdapter
from app.adapters.rest_adapter import RESTAdapter
from app.adapters.tally_adapter import TallyAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "csv": CSVAdapter,
    "csv_multi": MultiTableCSVAdapter,
    "excel": ExcelAdapter,
    "sap": SAPAdapter,
    "odbc": ODBCAdapter,
    "rest": RESTAdapter,
    "tally": TallyAdapter,
}


class AdapterFactory:
    @staticmethod
    def create(adapter_type: str, connection_config: dict) -> BaseAdapter:
        if adapter_type not in ADAPTER_REGISTRY:
            available = ", ".join(ADAPTER_REGISTRY.keys())
            raise ValueError(f"Unknown adapter type: '{adapter_type}'. Available: {available}")
        adapter = ADAPTER_REGISTRY[adapter_type](connection_config)
        errors = adapter.validate_config()
        if errors:
            raise ValueError(f"Invalid config for {adapter_type}: {'; '.join(errors)}")
        return adapter

    @staticmethod
    def get_supported_types() -> list[str]:
        return list(ADAPTER_REGISTRY.keys())

    @staticmethod
    def get_config_schema(adapter_type: str) -> dict:
        schemas = {
            "csv": {"fields": [
                {"name": "directory", "type": "text", "label": "Upload Directory", "required": True},
                {"name": "delimiter", "type": "select", "label": "Delimiter",
                 "required": False, "default": "auto", "options": ["auto", ",", ";", "\\t", "|"]},
                {"name": "encoding", "type": "select", "label": "Encoding",
                 "required": False, "default": "auto", "options": ["auto", "utf-8", "latin-1", "cp1252"]},
                {"name": "has_header", "type": "boolean", "label": "First row is header",
                 "required": False, "default": True},
            ]},
            "csv_multi": {"fields": [
                {"name": "file_path", "type": "text", "label": "File Path (multi-table CSV)", "required": True},
                {"name": "discriminator_column", "type": "text",
                 "label": "Discriminator Column (auto-detected if blank)", "required": False},
            ]},
            "excel": {"fields": [
                {"name": "file_path", "type": "text", "label": "Excel File Path", "required": True},
                {"name": "header_row", "type": "text", "label": "Header Row (0-based)", "required": False, "default": "0"},
                {"name": "skip_sheets", "type": "text", "label": "Sheets to skip (comma-separated)", "required": False},
            ]},
            "sap": {"fields": [
                {"name": "host", "type": "text", "label": "SAP Host", "required": True},
                {"name": "system_number", "type": "text", "label": "System Number", "required": True},
                {"name": "client", "type": "text", "label": "Client", "required": True},
                {"name": "username_secret", "type": "keyvault_ref", "label": "Username (Key Vault)", "required": True},
                {"name": "password_secret", "type": "keyvault_ref", "label": "Password (Key Vault)", "required": True},
            ]},
            "odbc": {"fields": [
                {"name": "connection_string_secret", "type": "keyvault_ref",
                 "label": "Connection String (Key Vault)", "required": True},
                {"name": "schema", "type": "text", "label": "Schema", "required": False, "default": "dbo"},
            ]},
            "rest": {"fields": [
                {"name": "base_url", "type": "text", "label": "Base URL", "required": True},
                {"name": "auth_type", "type": "select", "label": "Auth Type", "required": True,
                 "options": ["bearer", "basic", "api_key", "oauth2"]},
                {"name": "auth_secret", "type": "keyvault_ref", "label": "Auth Secret (Key Vault)", "required": True},
            ]},
            "tally": {"fields": [
                {"name": "host", "type": "text", "label": "Tally Server Host", "required": True},
                {"name": "port", "type": "text", "label": "Port", "required": False, "default": "9000"},
                {"name": "company", "type": "text", "label": "Tally Company Name", "required": True},
            ]},
        }
        return schemas.get(adapter_type, {"fields": []})