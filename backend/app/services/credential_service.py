"""Secure credential retrieval via Azure Key Vault."""

import logging
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)


class CredentialService:
    def __init__(self):
        self._client = None
        if settings.key_vault_enabled and settings.key_vault_url:
            try:
                from azure.identity import DefaultAzureCredential
                from azure.keyvault.secrets import SecretClient
                credential = DefaultAzureCredential()
                self._client = SecretClient(vault_url=settings.key_vault_url, credential=credential)
                logger.info(f"Key Vault client initialized: {settings.key_vault_url}")
            except Exception as e:
                logger.error(f"Failed to initialize Key Vault client: {e}")

    def get_secret(self, secret_name: str) -> Optional[str]:
        if not self._client:
            logger.warning("Key Vault not configured — returning None")
            return None
        try:
            return self._client.get_secret(secret_name).value
        except Exception as e:
            logger.error(f"Failed to retrieve secret '{secret_name}': {e}")
            return None

    def get_connection_credentials(self, adapter_type: str, config: dict) -> dict:
        if adapter_type == "csv":
            return config
        resolved = config.copy()
        kv_fields = {
            "sap": ["username_secret", "password_secret"],
            "odbc": ["connection_string_secret"],
            "rest": ["auth_secret", "api_key_secret"],
        }
        for field_name in kv_fields.get(adapter_type, []):
            if field_name in resolved:
                secret_name = resolved[field_name]
                secret_value = self.get_secret(secret_name)
                if secret_value:
                    actual_field = field_name.replace("_secret", "")
                    resolved[actual_field] = secret_value
                    del resolved[field_name]
        return resolved