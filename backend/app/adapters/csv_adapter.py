"""
CSV Adapter — M1 Priority Implementation.

SUPPORTS:
  - single_file mode to prevent scanning entire directory
  - D365 F&O / BC HEAD-row detection via header_detector utility
  - Row-index column (0, 1, 2…) auto-detected and dropped
  - Headers at any row (not just row 0)
  - Mixed file types in a single migration
"""

import os
import csv
import chardet
from pathlib import Path
from typing import Optional, Generator
import pandas as pd
import logging

from app.adapters.base import (
    BaseAdapter, TableInfo, FieldInfo, SchemaInfo, ConnectionResult,
)
from app.utils.d365_taxonomy import classify_module

logger = logging.getLogger(__name__)


class CSVAdapter(BaseAdapter):
    adapter_type = "csv"
    SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".txt"}

    def __init__(self, connection_config: dict):
        super().__init__(connection_config)
        self.directory = Path(connection_config.get("directory", ""))
        # ── single_file mode ──
        self._single_file = connection_config.get("single_file")
        self.delimiter_mode = connection_config.get("delimiter", "auto")
        self.encoding_mode = connection_config.get("encoding", "auto")
        self.has_header = connection_config.get("has_header", True)
        # Explicit header_row: -1 = auto-detect, 0+ = fixed row index
        self._explicit_header_row: int = int(connection_config.get("header_row", -1))

        self._file_map: dict[str, Path] = {}
        self._delimiter_cache: dict[str, str] = {}
        self._encoding_cache: dict[str, str] = {}
        self._row_count_cache: dict[str, int] = {}
        # ── NEW: header detection caches ──
        self._header_row_cache: dict[str, int] = {}      # table → header row index
        self._row_index_col_cache: dict[str, Optional[str]] = {}  # table → col name to drop
        self._d365_entity_cache: dict[str, Optional[str]] = {}    # table → entity name

    def connect(self) -> ConnectionResult:
        try:
            if self._single_file:
                fp = Path(self._single_file)
                if not fp.exists():
                    return ConnectionResult(success=False, message=f"File not found: {fp}", error="FILE_NOT_FOUND")
                if fp.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                    return ConnectionResult(success=False, message=f"Unsupported file type: {fp.suffix}", error="UNSUPPORTED_TYPE")
                tn = self._filename_to_table_name(fp)
                self._file_map[tn] = fp
                self._encoding_cache[tn] = self._detect_encoding(fp)
                self._delimiter_cache[tn] = self._detect_delimiter(fp, self._encoding_cache[tn])
                self._detect_header_for_table(tn, fp)
                self._row_count_cache[tn] = self._count_rows(
                    fp, self._delimiter_cache[tn], self._encoding_cache[tn],
                    self._header_row_cache.get(tn, 0),
                )
                self._connected = True
                return ConnectionResult(success=True, message=f"Connected to single file. 1 table.", tables_discovered=1)

            # Directory-scan mode
            if not self.directory.exists():
                return ConnectionResult(success=False, message=f"Directory not found: {self.directory}", error="DIR_NOT_FOUND")
            if not self.directory.is_dir():
                return ConnectionResult(success=False, message=f"Not a directory: {self.directory}", error="NOT_A_DIRECTORY")

            csv_files = self._discover_files()
            if not csv_files:
                return ConnectionResult(success=False, message=f"No CSV/TSV files found in {self.directory}", error="NO_FILES_FOUND")

            for fp in csv_files:
                tn = self._filename_to_table_name(fp)
                self._file_map[tn] = fp
                self._encoding_cache[tn] = self._detect_encoding(fp)
                self._delimiter_cache[tn] = self._detect_delimiter(fp, self._encoding_cache[tn])
                self._detect_header_for_table(tn, fp)
                self._row_count_cache[tn] = self._count_rows(
                    fp, self._delimiter_cache[tn], self._encoding_cache[tn],
                    self._header_row_cache.get(tn, 0),
                )

            self._connected = True
            return ConnectionResult(
                success=True,
                message=f"Connected. Found {len(self._file_map)} CSV tables.",
                tables_discovered=len(self._file_map),
            )
        except Exception as e:
            logger.error(f"CSV adapter connection failed: {e}", exc_info=True)
            return ConnectionResult(success=False, message=str(e), error=str(e))

    def disconnect(self) -> None:
        self._file_map.clear()
        self._delimiter_cache.clear()
        self._encoding_cache.clear()
        self._row_count_cache.clear()
        self._header_row_cache.clear()
        self._row_index_col_cache.clear()
        self._d365_entity_cache.clear()
        self._connected = False

    def list_tables(self) -> list[TableInfo]:
        if not self._connected:
            raise RuntimeError("Adapter not connected. Call connect() first.")
        tables = []
        for tn, fp in sorted(self._file_map.items()):
            # Use D365 entity name for display if available
            display_name = self._d365_entity_cache.get(tn) or tn
            module_hint, submodule_hint = classify_module(display_name)
            tables.append(TableInfo(
                name=tn,
                row_count=self._row_count_cache.get(tn, 0),
                module_hint=module_hint,
                submodule_hint=submodule_hint,
                source_file=fp.name,
                metadata={
                    "file_size_bytes": fp.stat().st_size,
                    "delimiter": self._delimiter_cache.get(tn, ","),
                    "encoding": self._encoding_cache.get(tn, "utf-8"),
                    "header_row": self._header_row_cache.get(tn, 0),
                    "d365_entity_name": self._d365_entity_cache.get(tn),
                    "has_row_index_col": self._row_index_col_cache.get(tn) is not None,
                },
            ))
        return tables

    def get_schema(self, table_name: str) -> SchemaInfo:
        if not self._connected:
            raise RuntimeError("Adapter not connected.")
        if table_name not in self._file_map:
            raise ValueError(f"Table '{table_name}' not found. Available: {list(self._file_map.keys())}")
        fp = self._file_map[table_name]
        delim = self._delimiter_cache[table_name]
        enc = self._encoding_cache[table_name]
        header_row = self._header_row_cache.get(table_name, 0)
        row_index_col = self._row_index_col_cache.get(table_name)

        header_df = self._safe_read_csv(fp, delim, enc, nrows=1, header_row=header_row)
        fields = []
        for col in header_df.columns:
            if col == row_index_col:
                continue  # Skip row-index column
            fields.append(FieldInfo(name=col, inferred_type="string", nullable=True, is_pii=False))
        return SchemaInfo(table_name=table_name, fields=fields, primary_key_candidates=[], foreign_key_hints=[])

    def sample_rows(self, table_name: str, n: int = 100) -> pd.DataFrame:
        if not self._connected:
            raise RuntimeError("Adapter not connected.")
        if table_name not in self._file_map:
            raise ValueError(f"Table '{table_name}' not found.")
        fp = self._file_map[table_name]
        header_row = self._header_row_cache.get(table_name, 0)
        row_index_col = self._row_index_col_cache.get(table_name)

        df = self._safe_read_csv(
            fp, self._delimiter_cache[table_name], self._encoding_cache[table_name],
            nrows=n, header_row=header_row,
        )
        if row_index_col and row_index_col in df.columns:
            df = df.drop(columns=[row_index_col])
        return df

    def full_extract(self, table_name: str, batch_size: int = 10000) -> Generator[pd.DataFrame, None, None]:
        if not self._connected:
            raise RuntimeError("Adapter not connected.")
        if table_name not in self._file_map:
            raise ValueError(f"Table '{table_name}' not found.")
        fp = self._file_map[table_name]
        header_row = self._header_row_cache.get(table_name, 0)
        row_index_col = self._row_index_col_cache.get(table_name)
        total = 0

        for chunk in pd.read_csv(
            fp,
            delimiter=self._delimiter_cache[table_name],
            encoding=self._encoding_cache[table_name],
            header=header_row,
            chunksize=batch_size,
            dtype=str,
            keep_default_na=True,
        ):
            if row_index_col and row_index_col in chunk.columns:
                chunk = chunk.drop(columns=[row_index_col])
            total += len(chunk)
            yield chunk
        logger.info(f"Full extract '{table_name}': {total} rows")

    # ─── CSV Helpers ───

    def _discover_files(self) -> list[Path]:
        files = []
        for ext in self.SUPPORTED_EXTENSIONS:
            files.extend(self.directory.glob(f"*{ext}"))
            files.extend(self.directory.glob(f"*{ext.upper()}"))
        return sorted(set(files))

    def _filename_to_table_name(self, fp: Path) -> str:
        name = fp.stem.replace(" ", "_").replace("-", "_")
        while "__" in name:
            name = name.replace("__", "_")
        return name.strip("_").lower()

    def _detect_encoding(self, fp: Path) -> str:
        if self.encoding_mode != "auto":
            return self.encoding_mode
        try:
            with open(fp, "rb") as f:
                raw = f.read(10000)
                result = chardet.detect(raw)
                enc = result.get("encoding", "utf-8")
                if result.get("confidence", 0) < 0.7:
                    return "utf-8"
                if enc and enc.lower() in ("ascii", "iso-8859-1"):
                    return "utf-8"
                return enc or "utf-8"
        except Exception:
            return "utf-8"

    def _detect_delimiter(self, fp: Path, encoding: str) -> str:
        if self.delimiter_mode != "auto":
            return self.delimiter_mode
        try:
            with open(fp, "r", encoding=encoding, errors="replace") as f:
                sample = f.read(8192)
                dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
                return dialect.delimiter
        except Exception:
            try:
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    line = f.readline()
                    counts = {
                        ",": line.count(","),
                        "\t": line.count("\t"),
                        ";": line.count(";"),
                        "|": line.count("|"),
                    }
                    return max(counts, key=counts.get) if any(counts.values()) else ","
            except Exception:
                return ","

    def _detect_header_for_table(self, table_name: str, fp: Path) -> None:
        """
        Detect the header row, D365 metadata, and row-index column for a CSV file.
        Populates _header_row_cache, _row_index_col_cache, _d365_entity_cache.
        """
        from app.utils.header_detector import detect_header_in_rows, MAX_HEADER_SCAN_ROWS

        # If explicitly configured, use that
        if self._explicit_header_row >= 0:
            self._header_row_cache[table_name] = self._explicit_header_row
            self._row_index_col_cache[table_name] = None
            self._d365_entity_cache[table_name] = None
            return

        # If has_header is False, no header detection needed
        if not self.has_header:
            self._header_row_cache[table_name] = None  # Will use header=None
            self._row_index_col_cache[table_name] = None
            self._d365_entity_cache[table_name] = None
            return

        enc = self._encoding_cache.get(table_name, "utf-8")
        delim = self._delimiter_cache.get(table_name, ",")

        try:
            df_raw = pd.read_csv(
                fp, delimiter=delim, encoding=enc,
                header=None, nrows=MAX_HEADER_SCAN_ROWS,
                encoding_errors="replace",
            )
            detection = detect_header_in_rows(df_raw)

            self._header_row_cache[table_name] = detection["header_row"]
            self._d365_entity_cache[table_name] = detection.get("d365_entity_name")

            # Detect row-index column name
            if detection.get("has_row_index_col"):
                header_row = detection["header_row"]
                if header_row < len(df_raw):
                    first_col_name = str(df_raw.iloc[header_row].iloc[0]).strip()
                    self._row_index_col_cache[table_name] = first_col_name
                else:
                    self._row_index_col_cache[table_name] = None
            else:
                self._row_index_col_cache[table_name] = None

            logger.info(
                f"CSV header detection for '{table_name}': "
                f"header_row={detection['header_row']}, "
                f"d365_entity={detection.get('d365_entity_name')}, "
                f"row_index_col={self._row_index_col_cache.get(table_name)}"
            )
        except Exception as e:
            logger.warning(f"CSV header detection failed for '{table_name}': {e}")
            self._header_row_cache[table_name] = 0
            self._row_index_col_cache[table_name] = None
            self._d365_entity_cache[table_name] = None

    def _count_rows(self, fp: Path, delimiter: str, encoding: str, header_row: int = 0) -> int:
        """Count data rows (rows after the header row)."""
        try:
            count = 0
            with open(fp, "r", encoding=encoding, errors="replace") as f:
                reader = csv.reader(f, delimiter=delimiter)
                for i, _ in enumerate(reader):
                    if i > header_row:
                        count += 1
            return count
        except Exception:
            return 0

    def _safe_read_csv(
        self, fp: Path, delimiter: str, encoding: str,
        nrows: Optional[int] = None, header_row: int = 0,
    ) -> pd.DataFrame:
        """Read CSV with encoding fallback. Supports header at any row."""
        for enc in [encoding, "utf-8", "latin-1", "cp1252"]:
            try:
                return pd.read_csv(
                    fp, delimiter=delimiter, encoding=enc,
                    nrows=nrows, header=header_row, keep_default_na=True,
                )
            except UnicodeDecodeError:
                continue
            except Exception:
                continue
        # Last resort
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            return pd.read_csv(f, delimiter=delimiter, nrows=nrows, header=header_row)

    def validate_config(self) -> list[str]:
        errors = []
        if self._single_file:
            if not Path(self._single_file).exists():
                errors.append(f"File does not exist: {self._single_file}")
        else:
            if not self.directory:
                errors.append("'directory' is required")
            elif not Path(self.directory).exists():
                errors.append(f"Directory does not exist: {self.directory}")
        return errors