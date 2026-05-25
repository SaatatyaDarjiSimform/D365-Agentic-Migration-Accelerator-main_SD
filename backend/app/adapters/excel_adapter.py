"""
ExcelAdapter — handles .xlsx / .xls files.
Each worksheet becomes a virtual table.

IMPROVEMENTS:
  1. Robust D365 F&O / BC HEAD-row detection via header_detector utility
  2. Row-index column (0, 1, 2…) auto-detected and dropped
  3. Entity name extracted from HEAD row for cleaner table naming
  4. Row counting via pandas (usecols=[0]) — reliable even for 180+ column sheets
  5. Generic header detection for non-D365 files where headers may not be in row 0
"""

import logging
from pathlib import Path
from typing import Generator, Optional

import pandas as pd

from app.adapters.base import (
    BaseAdapter, ConnectionResult, FieldInfo, SchemaInfo, TableInfo,
)
from app.utils.d365_taxonomy import classify_module

logger = logging.getLogger(__name__)

_SAMPLE_ROWS = 200
_EXTRACT_CHUNK = 10_000


class ExcelAdapter(BaseAdapter):
    adapter_type = "excel"
    SUPPORTED_EXTENSIONS = {".xlsx", ".xls", ".xlsm", ".xlsb"}

    def __init__(self, connection_config: dict):
        super().__init__(connection_config)
        raw = connection_config.get("file_path", "")
        self.file_path = Path(raw) if raw else None
        self._header_row: int = int(connection_config.get("header_row", -1))  # -1 = auto-detect
        self._skip_sheets: set[str] = set(connection_config.get("skip_sheets", []))
        self._sheet_meta: dict[str, dict] = {}

    # ─── Lifecycle ───

    def connect(self) -> ConnectionResult:
        if not self.file_path or not self.file_path.exists():
            return ConnectionResult(
                success=False,
                message=f"File not found: {self.file_path}",
                error="FILE_NOT_FOUND",
            )
        if self.file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            return ConnectionResult(
                success=False,
                message=f"Unsupported extension: {self.file_path.suffix}",
                error="UNSUPPORTED_FILE_TYPE",
            )

        try:
            import openpyxl
            wb = openpyxl.load_workbook(self.file_path, read_only=True, data_only=True)
            sheet_names = [s for s in wb.sheetnames if s not in self._skip_sheets]
            wb.close()

            if not sheet_names:
                return ConnectionResult(
                    success=False, message="No usable sheets found.", error="NO_SHEETS"
                )

            for sheet_name in sheet_names:
                try:
                    # ── Detect header row and D365 metadata ──
                    detection = self._detect_sheet_header(sheet_name)
                    header_row = detection["header_row"]

                    # ── Read column headers ──
                    df_head = pd.read_excel(
                        self.file_path,
                        sheet_name=sheet_name,
                        header=header_row,
                        nrows=0,
                    )
                    all_columns = list(df_head.columns)

                    # ── Handle row-index column ──
                    row_index_col = None
                    data_columns = list(all_columns)
                    if detection["has_row_index_col"] and all_columns:
                        first_col = all_columns[0]
                        first_str = str(first_col).strip()
                        # D365: first header is "0"; also catch Unnamed from blank cells
                        if first_str in ("0", "Unnamed: 0", "") or first_str.isdigit():
                            row_index_col = first_col
                            data_columns = all_columns[1:]

                    # ── Row count ──
                    row_count = self._count_sheet_rows(sheet_name, header_row)

                    # ── Entity name from D365 HEAD row (cleaner than sheet name) ──
                    entity_name = detection.get("d365_entity_name") or sheet_name

                    # ── Build table key ──
                    key = self._normalise(entity_name)

                    self._sheet_meta[key] = {
                        "original_name": sheet_name,
                        "row_count": row_count,
                        "columns": data_columns,
                        "all_columns": all_columns,
                        "header_row": header_row,
                        "d365_entity_name": detection.get("d365_entity_name"),
                        "d365_table_id": detection.get("d365_table_id"),
                        "d365_head_row": detection.get("d365_head_row", False),
                        "has_row_index_col": detection["has_row_index_col"],
                        "row_index_col": row_index_col,
                    }
                    logger.info(
                        f"Sheet '{sheet_name}': header_row={header_row}, "
                        f"cols={len(data_columns)}, rows={row_count}, "
                        f"d365_entity={detection.get('d365_entity_name')}, "
                        f"row_index_col={row_index_col}"
                    )
                except Exception as e:
                    logger.warning(f"Skipping sheet '{sheet_name}': {e}")

            # Deduplicate keys (rare: two sheets with same entity name)
            seen = {}
            for key, meta in self._sheet_meta.items():
                if key in seen:
                    suffix = 2
                    while f"{key}_{suffix}" in seen:
                        suffix += 1
                    new_key = f"{key}_{suffix}"
                    self._sheet_meta[new_key] = self._sheet_meta.pop(key)
                    seen[new_key] = True
                else:
                    seen[key] = True

            self._connected = True
            return ConnectionResult(
                success=True,
                message=f"Found {len(self._sheet_meta)} sheet(s) in '{self.file_path.name}'.",
                tables_discovered=len(self._sheet_meta),
            )
        except Exception as e:
            logger.error(f"ExcelAdapter connect failed: {e}", exc_info=True)
            return ConnectionResult(success=False, message=str(e), error=str(e))

    def disconnect(self) -> None:
        self._sheet_meta.clear()
        self._connected = False

    # ─── Table / Schema / Sampling ───

    def list_tables(self) -> list[TableInfo]:
        self._require_connected()
        tables = []
        for key, meta in sorted(self._sheet_meta.items()):
            module_hint, submodule_hint = classify_module(key)
            tables.append(
                TableInfo(
                    name=key,
                    row_count=meta["row_count"],
                    module_hint=module_hint,
                    submodule_hint=submodule_hint,
                    source_file=self.file_path.name if self.file_path else None,
                    metadata={
                        "original_sheet_name": meta["original_name"],
                        "source_file": str(self.file_path) if self.file_path else None,
                        "is_excel_sheet": True,
                        "file_size_bytes": self.file_path.stat().st_size
                        if self.file_path
                        else None,
                        "header_row": meta.get("header_row", 0),
                        "d365_entity_name": meta.get("d365_entity_name"),
                        "d365_table_id": meta.get("d365_table_id"),
                        "has_row_index_col": meta.get("has_row_index_col", False),
                    },
                )
            )
        return tables

    def get_schema(self, table_name: str) -> SchemaInfo:
        self._require_connected()
        meta = self._get_meta(table_name)
        header_row = meta.get("header_row", 0)
        sample_df = self._read_sheet(meta["original_name"], header_row, nrows=_SAMPLE_ROWS)
        fields = [
            FieldInfo(
                name=col,
                inferred_type=self._infer_type(sample_df[col]),
                nullable=True,
                is_pii=False,
            )
            for col in sample_df.columns
            if col in meta["columns"]  # Only data columns, not row-index
        ]
        return SchemaInfo(
            table_name=table_name,
            fields=fields,
            primary_key_candidates=[],
            foreign_key_hints=[],
        )

    def sample_rows(self, table_name: str, n: int = 100) -> pd.DataFrame:
        self._require_connected()
        meta = self._get_meta(table_name)
        header_row = meta.get("header_row", 0)
        return self._read_sheet(meta["original_name"], header_row, nrows=n)

    def full_extract(
        self, table_name: str, batch_size: int = _EXTRACT_CHUNK
    ) -> Generator[pd.DataFrame, None, None]:
        self._require_connected()
        meta = self._get_meta(table_name)
        header_row = meta.get("header_row", 0)
        row_index_col = meta.get("row_index_col")

        total = 0
        chunks = pd.read_excel(
            self.file_path,
            sheet_name=meta["original_name"],
            header=header_row,
            chunksize=batch_size,
            dtype=str,
        )
        if isinstance(chunks, pd.DataFrame):
            # Single-chunk (small file)
            if row_index_col and row_index_col in chunks.columns:
                chunks = chunks.drop(columns=[row_index_col])
            total += len(chunks)
            yield chunks
        else:
            for chunk in chunks:
                if row_index_col and row_index_col in chunk.columns:
                    chunk = chunk.drop(columns=[row_index_col])
                total += len(chunk)
                yield chunk
        logger.info(f"full_extract '{table_name}': {total} rows")

    def validate_config(self) -> list[str]:
        errors = []
        if not self.file_path:
            errors.append("'file_path' is required")
        elif not self.file_path.exists():
            errors.append(f"File does not exist: {self.file_path}")
        elif self.file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            errors.append(f"Unsupported file type: {self.file_path.suffix}")
        return errors

    # ─── Internal helpers ───

    def _require_connected(self):
        if not self._connected:
            raise RuntimeError("ExcelAdapter not connected. Call connect() first.")

    def _get_meta(self, table_name: str) -> dict:
        if table_name not in self._sheet_meta:
            raise ValueError(
                f"Sheet '{table_name}' not found. Available: {sorted(self._sheet_meta)}"
            )
        return self._sheet_meta[table_name]

    def _read_sheet(
        self,
        sheet_name: str,
        header_row: int = 0,
        nrows: Optional[int] = None,
    ) -> pd.DataFrame:
        """Read a sheet, automatically dropping the row-index column if present."""
        df = pd.read_excel(
            self.file_path,
            sheet_name=sheet_name,
            header=header_row,
            nrows=nrows,
            dtype=str,
        )
        # Drop row-index column for the matching sheet meta
        for meta in self._sheet_meta.values():
            if meta["original_name"] == sheet_name and meta.get("row_index_col"):
                col = meta["row_index_col"]
                if col in df.columns:
                    df = df.drop(columns=[col])
                break
        return df

    def _detect_sheet_header(self, sheet_name: str) -> dict:
        """
        Detect header row for a sheet using the header_detector utility.
        Handles D365 HEAD rows, generic header scoring, and row-index columns.
        """
        from app.utils.header_detector import detect_header_in_rows, MAX_HEADER_SCAN_ROWS

        # If explicitly configured, use that
        if self._header_row >= 0:
            return {
                "header_row": self._header_row,
                "d365_head_row": False,
                "d365_entity_name": None,
                "d365_table_id": None,
                "has_row_index_col": False,
            }

        try:
            df_raw = pd.read_excel(
                self.file_path,
                sheet_name=sheet_name,
                header=None,
                nrows=MAX_HEADER_SCAN_ROWS,
            )
            return detect_header_in_rows(df_raw)
        except Exception as e:
            logger.warning(f"Header detection failed for '{sheet_name}': {e}")
            return {
                "header_row": 0,
                "d365_head_row": False,
                "d365_entity_name": None,
                "d365_table_id": None,
                "has_row_index_col": False,
            }

    def _count_sheet_rows(self, sheet_name: str, header_row: int = 0) -> int:
        """
        Count data rows using pandas with usecols=[0] for speed.
        Works reliably even for 180+ column D365 exports.
        """
        try:
            df = pd.read_excel(
                self.file_path,
                sheet_name=sheet_name,
                header=header_row,
                usecols=[0],
            )
            count = len(df)
            logger.info(
                f"Row count for sheet '{sheet_name}': {count} (header_row={header_row})"
            )
            return count
        except Exception as e:
            logger.warning(f"Pandas row count failed for '{sheet_name}': {e}")
            try:
                import openpyxl

                wb = openpyxl.load_workbook(self.file_path, data_only=True)
                ws = wb[sheet_name]
                count = max(0, (ws.max_row or 1) - header_row - 1)
                wb.close()
                return count
            except Exception:
                return 0

    @staticmethod
    def _normalise(sheet_name: str) -> str:
        name = str(sheet_name).strip().lower()
        # Strip leading number prefix common in D365 sheet names: "27 Item" → "item"
        import re
        name = re.sub(r"^\d+\s+", "", name)
        for ch in (" ", "-", "/", "\\", "(", ")", "&"):
            name = name.replace(ch, "_")
        while "__" in name:
            name = name.replace("__", "_")
        return name.strip("_") or "sheet"

    @staticmethod
    def _infer_type(series: pd.Series) -> str:
        non_null = series.dropna().replace("", pd.NA).dropna()
        if non_null.empty:
            return "string"
        try:
            pd.to_numeric(non_null)
            return "float" if non_null.str.contains(r"\.").any() else "integer"
        except (ValueError, AttributeError):
            pass
        try:
            pd.to_datetime(non_null, infer_datetime_format=True)
            return "date"
        except (ValueError, TypeError):
            pass
        return "string"