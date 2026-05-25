"""REST API Adapter — Stub for future implementation."""

from app.adapters.base import BaseAdapter, TableInfo, SchemaInfo, ConnectionResult
import pandas as pd
from typing import Generator


class RESTAdapter(BaseAdapter):
    adapter_type = "rest"

    def connect(self) -> ConnectionResult:
        raise NotImplementedError("REST adapter pending Sprint 3")

    def disconnect(self) -> None:
        raise NotImplementedError("REST adapter pending Sprint 3")

    def list_tables(self) -> list[TableInfo]:
        raise NotImplementedError("REST adapter pending Sprint 3")

    def get_schema(self, table_name: str) -> SchemaInfo:
        raise NotImplementedError("REST adapter pending Sprint 3")

    def sample_rows(self, table_name: str, n: int = 100) -> pd.DataFrame:
        raise NotImplementedError("REST adapter pending Sprint 3")

    def full_extract(self, table_name: str, batch_size: int = 10000) -> Generator[pd.DataFrame, None, None]:
        raise NotImplementedError("REST adapter pending Sprint 3")