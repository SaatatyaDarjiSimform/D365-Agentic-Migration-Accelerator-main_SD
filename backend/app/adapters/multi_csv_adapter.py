"""
MultiTableCSVAdapter — handles a single CSV file that contains multiple
logical tables identified by a discriminator column.

IMPROVEMENTS:
  - D365 HEAD-row detection for proper header identification
  - Row-index column auto-detection and removal
  - Header row at any position (not just row 0)
"""

import csv
import logging
from pathlib import Path
from typing import Generator, Optional

import pandas as pd

from app.adapters.base import (
    BaseAdapter, ConnectionResult, FieldInfo, SchemaInfo, TableInfo,
)
from app.utils.d365_taxonomy import classify_module

logger = logging.getLogger(__name__)

DISCRIMINATOR_CANDIDATES = [
    "table_name", "entity_type", "object_type", "module",
    "__table__", "record_type", "sheet_name", "entity",
]

_INDEX_CHUNK_SIZE = 50_000
_EXTRACT_CHUNK_SIZE = 10_000
_SCHEMA_SAMPLE_ROWS = 200


class MultiTableCSVAdapter(BaseAdapter):
    adapter_type = "csv_multi"

    def __init__(self, connection_config: dict):
        super().__init__(connection_config)
        raw_path = connection_config.get("file_path", "")
        self.file_path = Path(raw_path) if raw_path else None
        self._discriminator_col: Optional[str] = connection_config.get(
            "discriminator_column"
        )
        self._delimiter_mode = connection_config.get("delimiter", "auto")
        self._encoding_mode = connection_config.get("encoding", "auto")

        self._resolved_discriminator: Optional[str] = None
        self._encoding: str = "utf-8"
        self._delimiter: str = ","
        self._all_columns: list[str] = []
        self._row_index: dict[str, list[int]] = {}

        # ── NEW: header detection ──
        self._header_row: int = 0
        self._has_row_index_col: bool = False
        self._row_index_col_name: Optional[str] = None
        self._d365_entity_name: Optional[str] = None
        # Number of rows to skip before header (for D365 HEAD row, etc.)
        self._skip_rows_before_header: int = 0

    def connect(self) -> ConnectionResult:
        if not self.file_path or not self.file_path.exists():
            return ConnectionResult(
                success=False,
                message=f"File not found: {self.file_path}",
                error="FILE_NOT_FOUND",
            )
        try:
            from app.adapters.csv_adapter import CSVAdapter

            _helper = CSVAdapter({
                "directory": str(self.file_path.parent),
                "delimiter": self._delimiter_mode,
                "encoding": self._encoding_mode,
            })
            self._encoding = _helper._detect_encoding(self.file_path)
            self._delimiter = _helper._detect_delimiter(self.file_path, self._encoding)

            # ── Detect header row ──
            self._detect_header()

            # Read actual column headers at the detected header row
            with open(self.file_path, "r", encoding=self._encoding, errors="replace") as f:
                reader = csv.reader(f, delimiter=self._delimiter)
                for i, row in enumerate(reader):
                    if i == self._header_row:
                        raw_headers = row
                        break
                else:
                    raw_headers = []

            self._all_columns = [h.strip() for h in raw_headers]

            # ── Handle row-index column ──
            if self._has_row_index_col and self._all_columns:
                first_col = self._all_columns[0]
                first_str = str(first_col).strip()
                if first_str in ("0", "Unnamed: 0", "") or first_str.isdigit():
                    self._row_index_col_name = first_col

            disc = self._find_discriminator_from_headers(self._all_columns)
            self._resolved_discriminator = disc

            if not disc:
                table_key = self.file_path.stem.lower().replace("-", "_").replace(" ", "_")
                if self._d365_entity_name:
                    table_key = self._normalise_table_name(self._d365_entity_name)
                row_count = self._count_rows_fast()
                self._row_index = {table_key: list(range(row_count))}
                self._connected = True
                return ConnectionResult(
                    success=True,
                    message=f"No discriminator — single table '{table_key}'.",
                    tables_discovered=1,
                )

            self._row_index = self._build_row_index(disc)
            self._connected = True
            return ConnectionResult(
                success=True,
                message=f"Split on '{self._resolved_discriminator}' → {len(self._row_index)} virtual table(s).",
                tables_discovered=len(self._row_index),
            )
        except Exception as e:
            logger.error(f"MultiTableCSVAdapter connect failed: {e}", exc_info=True)
            return ConnectionResult(success=False, message=str(e), error=str(e))

    def disconnect(self) -> None:
        self._row_index.clear()
        self._resolved_discriminator = None
        self._connected = False

    def list_tables(self) -> list[TableInfo]:
        self._require_connected()
        tables = []
        for name in sorted(self._row_index):
            module_hint, submodule_hint = classify_module(name)
            tables.append(TableInfo(
                name=name,
                row_count=len(self._row_index[name]),
                module_hint=module_hint,
                submodule_hint=submodule_hint,
                source_file=self.file_path.name if self.file_path else None,
                metadata={
                    "discriminator_column": self._resolved_discriminator,
                    "source_file": str(self.file_path) if self.file_path else None,
                    "is_virtual_table": True,
                    "d365_entity_name": self._d365_entity_name,
                    "has_row_index_col": self._has_row_index_col,
                },
            ))
        return tables

    def get_schema(self, table_name: str) -> SchemaInfo:
        self._require_connected()
        self._validate_table_name(table_name)
        data_cols = self._data_columns()
        sample_df = self._read_rows_for_table(table_name, limit=_SCHEMA_SAMPLE_ROWS)
        fields = []
        for col in data_cols:
            inferred = "string"
            if col in sample_df.columns:
                inferred = self._infer_type(sample_df[col])
            fields.append(FieldInfo(name=col, inferred_type=inferred, nullable=True, is_pii=False))
        return SchemaInfo(
            table_name=table_name,
            fields=fields,
            primary_key_candidates=[],
            foreign_key_hints=[],
        )

    def sample_rows(self, table_name: str, n: int = 100) -> pd.DataFrame:
        self._require_connected()
        self._validate_table_name(table_name)
        return self._read_rows_for_table(table_name, limit=n)

    def full_extract(
        self, table_name: str, batch_size: int = _EXTRACT_CHUNK_SIZE
    ) -> Generator[pd.DataFrame, None, None]:
        self._require_connected()
        self._validate_table_name(table_name)
        target_rows = set(self._row_index[table_name])
        data_cols = self._data_columns()
        total_yielded = 0
        buffer: list[dict] = []

        for chunk_df in pd.read_csv(
            self.file_path,
            delimiter=self._delimiter,
            encoding=self._encoding,
            encoding_errors="replace",
            chunksize=_INDEX_CHUNK_SIZE,
            header=self._header_row,
            skiprows=range(self._skip_rows_before_header, self._header_row) if self._skip_rows_before_header > 0 else None,
            dtype=str,
            keep_default_na=False,
        ):
            chunk_df.columns = [c.strip() for c in chunk_df.columns]
            for abs_idx, row in chunk_df.iterrows():
                if abs_idx in target_rows:
                    record = {c: row[c] for c in data_cols if c in row}
                    buffer.append(record)
                    if len(buffer) >= batch_size:
                        yield pd.DataFrame(buffer)
                        total_yielded += len(buffer)
                        buffer = []
        if buffer:
            yield pd.DataFrame(buffer)
            total_yielded += len(buffer)
        logger.info(f"full_extract '{table_name}': {total_yielded} rows streamed")

    def validate_config(self) -> list[str]:
        errors = []
        if not self.file_path:
            errors.append("'file_path' is required")
        elif not self.file_path.exists():
            errors.append(f"File does not exist: {self.file_path}")
        elif self.file_path.suffix.lower() not in {".csv", ".tsv", ".txt"}:
            errors.append(f"Unsupported file type: {self.file_path.suffix}")
        return errors

    # ─── Internal helpers ───

    def _require_connected(self):
        if not self._connected:
            raise RuntimeError("Adapter not connected. Call connect() first.")

    def _validate_table_name(self, table_name: str):
        if table_name not in self._row_index:
            raise ValueError(
                f"Virtual table '{table_name}' not found. Available: {sorted(self._row_index)}"
            )

    def _data_columns(self) -> list[str]:
        """Return all columns except the discriminator and the row-index column."""
        disc_lower = (self._resolved_discriminator or "").lower()
        skip = {disc_lower}
        if self._row_index_col_name:
            skip.add(self._row_index_col_name.lower())
        return [c for c in self._all_columns if c.lower() not in skip]

    def _detect_header(self) -> None:
        """Detect header row, D365 metadata, and row-index column."""
        from app.utils.header_detector import detect_header_in_rows, MAX_HEADER_SCAN_ROWS

        try:
            df_raw = pd.read_csv(
                self.file_path,
                delimiter=self._delimiter,
                encoding=self._encoding,
                encoding_errors="replace",
                header=None,
                nrows=MAX_HEADER_SCAN_ROWS,
            )
            detection = detect_header_in_rows(df_raw)

            self._header_row = detection["header_row"]
            self._has_row_index_col = detection.get("has_row_index_col", False)
            self._d365_entity_name = detection.get("d365_entity_name")

            # Rows to skip before the header (D365 HEAD row, etc.)
            if detection.get("d365_head_row") and self._header_row > 0:
                self._skip_rows_before_header = 0  # We handle via header= param
            else:
                self._skip_rows_before_header = 0

            logger.info(
                f"MultiCSV header detection: header_row={self._header_row}, "
                f"d365={detection.get('d365_head_row')}, "
                f"entity={self._d365_entity_name}, "
                f"row_index_col={self._has_row_index_col}"
            )
        except Exception as e:
            logger.warning(f"MultiCSV header detection failed: {e}")
            self._header_row = 0
            self._has_row_index_col = False

    def _find_discriminator_from_headers(self, headers: list[str]) -> Optional[str]:
        col_lower_map = {c.lower(): c for c in headers}
        if self._discriminator_col:
            key = self._discriminator_col.lower()
            if key in col_lower_map:
                return col_lower_map[key]
        for candidate in DISCRIMINATOR_CANDIDATES:
            if candidate in col_lower_map:
                return col_lower_map[candidate]
        return None

    def _count_rows_fast(self) -> int:
        """Count data rows (after header row)."""
        count = 0
        with open(self.file_path, "r", encoding=self._encoding, errors="replace") as f:
            for i, _ in enumerate(f):
                if i > self._header_row:
                    count += 1
        return count

    def _build_row_index(self, disc_col: str) -> dict[str, list[int]]:
        index: dict[str, list[int]] = {}
        abs_row = 0

        read_kwargs = {
            "delimiter": self._delimiter,
            "encoding": self._encoding,
            "encoding_errors": "replace",
            "chunksize": _INDEX_CHUNK_SIZE,
            "header": self._header_row,
            "dtype": str,
            "keep_default_na": False,
        }

        for chunk_df in pd.read_csv(self.file_path, **read_kwargs):
            chunk_df.columns = [c.strip() for c in chunk_df.columns]
            if disc_col not in chunk_df.columns:
                abs_row += len(chunk_df)
                continue
            for raw_val in chunk_df[disc_col]:
                key = self._normalise_table_name(str(raw_val))
                if key not in index:
                    index[key] = []
                index[key].append(abs_row)
                abs_row += 1
        return index

    def _read_rows_for_table(
        self, table_name: str, limit: Optional[int] = None
    ) -> pd.DataFrame:
        target_set = set(self._row_index[table_name])
        data_cols = self._data_columns()
        rows: list[dict] = []
        abs_row = 0

        read_kwargs = {
            "delimiter": self._delimiter,
            "encoding": self._encoding,
            "encoding_errors": "replace",
            "chunksize": _INDEX_CHUNK_SIZE,
            "header": self._header_row,
            "dtype": str,
            "keep_default_na": False,
        }

        for chunk_df in pd.read_csv(self.file_path, **read_kwargs):
            chunk_df.columns = [c.strip() for c in chunk_df.columns]
            for _, row in chunk_df.iterrows():
                if abs_row in target_set:
                    rows.append({c: row.get(c, None) for c in data_cols})
                    if limit and len(rows) >= limit:
                        return pd.DataFrame(rows)
                abs_row += 1
        return pd.DataFrame(rows)

    @staticmethod
    def _normalise_table_name(raw: str) -> str:
        name = str(raw).strip().lower().replace(" ", "_").replace("-", "_")
        while "__" in name:
            name = name.replace("__", "_")
        return name.strip("_") or "unknown"

    @staticmethod
    def _infer_type(series: pd.Series) -> str:
        non_null = series.dropna().replace("", pd.NA).dropna()
        if non_null.empty:
            return "string"
        try:
            pd.to_numeric(non_null)
            if non_null.str.contains(r"\.").any():
                return "float"
            return "integer"
        except (ValueError, AttributeError):
            pass
        try:
            pd.to_datetime(non_null, infer_datetime_format=True)
            return "date"
        except (ValueError, TypeError):
            pass
        return "string"