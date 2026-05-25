"""
Base Adapter Interface — The contract ALL source adapters must implement.
Downstream agents (Profiler, Mapper, Loader) only depend on this interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional, Generator
import pandas as pd
import logging


@dataclass
class TableInfo:
    """Metadata about a single table/collection in the source system."""
    name: str
    row_count: int
    module_hint: Optional[str] = None
    submodule_hint: Optional[str] = None
    source_file: Optional[str] = None
    metadata: dict = field(default_factory=dict)


@dataclass
class FieldInfo:
    """Metadata about a single field/column in a source table."""
    name: str
    inferred_type: str
    nullable: bool = True
    is_pii: bool = False
    pii_type: Optional[str] = None
    unique_count: Optional[int] = None
    null_count: Optional[int] = None
    sample_values: list = field(default_factory=list)
    is_primary_key_candidate: bool = False
    is_foreign_key_hint: bool = False
    fk_reference_table: Optional[str] = None
    fk_reference_field: Optional[str] = None
    metadata: dict = field(default_factory=dict)


@dataclass
class SchemaInfo:
    """Complete schema information for a single source table."""
    table_name: str
    fields: list[FieldInfo]
    primary_key_candidates: list[str] = field(default_factory=list)
    foreign_key_hints: list[dict] = field(default_factory=list)


@dataclass
class ConnectionResult:
    """Result of a connection attempt."""
    success: bool
    message: str
    tables_discovered: int = 0
    error: Optional[str] = None


class BaseAdapter(ABC):
    """
    Abstract base class for all source ERP adapters.
    Implementations: CSVAdapter, SAPAdapter, ODBCAdapter, RESTAdapter
    """

    adapter_type: str = "base"

    def __init__(self, connection_config: dict):
        self.connection_config = connection_config
        self._connected = False
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    @abstractmethod
    def connect(self) -> ConnectionResult:
        """Establish connection to the source system."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection and release resources."""
        pass

    @abstractmethod
    def list_tables(self) -> list[TableInfo]:
        """List all available tables/collections in the source system."""
        pass

    @abstractmethod
    def get_schema(self, table_name: str) -> SchemaInfo:
        """Extract schema metadata for a specific table."""
        pass

    @abstractmethod
    def sample_rows(self, table_name: str, n: int = 100) -> pd.DataFrame:
        """Sample N rows from a table for profiling."""
        pass

    @abstractmethod
    def full_extract(
        self, table_name: str, batch_size: int = 10000
    ) -> Generator[pd.DataFrame, None, None]:
        """Full extraction yielding DataFrames in batches."""
        pass

    @property
    def is_connected(self) -> bool:
        return self._connected

    def health_check(self) -> dict:
        tables = []
        if self._connected:
            try:
                tables = self.list_tables()
            except Exception:
                pass
        return {
            "adapter_type": self.adapter_type,
            "connected": self._connected,
            "tables_accessible": len(tables),
        }

    def validate_config(self) -> list[str]:
        return []

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False