"""Tally Adapter — Stub for future implementation."""

from app.adapters.base import BaseAdapter, TableInfo, SchemaInfo, ConnectionResult
import pandas as pd
from typing import Generator


class TallyAdapter(BaseAdapter):
    adapter_type = "tally"

    def connect(self) -> ConnectionResult:
        raise NotImplementedError("Tally adapter pending future sprint")

    def disconnect(self) -> None:
        raise NotImplementedError("Tally adapter pending future sprint")

    def list_tables(self) -> list[TableInfo]:
        raise NotImplementedError("Tally adapter pending future sprint")

    def get_schema(self, table_name: str) -> SchemaInfo:
        raise NotImplementedError("Tally adapter pending future sprint")

    def sample_rows(self, table_name: str, n: int = 100) -> pd.DataFrame:
        raise NotImplementedError("Tally adapter pending future sprint")

    def full_extract(self, table_name: str, batch_size: int = 10000) -> Generator[pd.DataFrame, None, None]:
        raise NotImplementedError("Tally adapter pending future sprint")