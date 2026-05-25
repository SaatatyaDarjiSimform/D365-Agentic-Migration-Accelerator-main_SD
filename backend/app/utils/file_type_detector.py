"""
File type detector — called at upload time to decide which adapter to use.
Reads only the minimum bytes needed (header row for CSV, manifest for Excel).

IMPROVEMENT:
Also detects D365 HEAD-row pattern in CSVs to route correctly.
"""

import csv
import zipfile
from pathlib import Path
from typing import Optional

DISCRIMINATOR_CANDIDATES = [
    "table_name",
    "entity_type",
    "object_type",
    "module",
    "__table__",
    "record_type",
    "sheet_name",
    "entity",
]

EXCEL_EXTENSIONS = {".xlsx", ".xls", ".xlsm", ".xlsb"}
CSV_EXTENSIONS = {".csv", ".tsv", ".txt"}


def detect_encoding(fp: Path) -> str:
    try:
        import chardet
        with open(fp, "rb") as f:
            result = chardet.detect(f.read(10_000))
        enc = result.get("encoding", "utf-8")
        return enc if result.get("confidence", 0) >= 0.7 else "utf-8"
    except Exception:
        return "utf-8"


def detect_excel_sheets(fp: Path) -> list[str]:
    """
    Return sheet names from an Excel file without loading any cell data.
    """

    try:
        if fp.suffix.lower() in {".xlsx", ".xlsm"}:
            with zipfile.ZipFile(fp) as zf:
                import xml.etree.ElementTree as ET
                ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
                wb_xml = zf.read("xl/workbook.xml")
                root = ET.fromstring(wb_xml)
                sheets_el = root.find(f"{{{ns}}}sheets")
                if sheets_el is not None:
                    return [s.attrib.get("name", "") for s in sheets_el]

        import openpyxl
        wb = openpyxl.load_workbook(fp, read_only=True, data_only=True)
        names = wb.sheetnames
        wb.close()
        return names

    except Exception:
        return []


def detect_csv_d365_head(fp: Path, encoding: str = None, delimiter: str = None) -> dict:
    """
    Check if a CSV file starts with a D365 HEAD metadata row.

    Returns:
    {
        "is_d365": bool,
        "entity_name": str | None,
        "has_row_index_col": bool,
    }
    """

    if not encoding:
        encoding = detect_encoding(fp)

    if not delimiter:
        try:
            with open(fp, "r", encoding=encoding, errors="replace",) as f:
                sample = f.read(8_192)
            dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|",)
            delimiter = dialect.delimiter
        except Exception:
            delimiter = ","

    try:
        with open(fp, "r", encoding=encoding, errors="replace") as f:
            reader = csv.reader(f, delimiter=delimiter)
            rows = []

            for i, row in enumerate(reader):
                if i >= 3:
                    break
                rows.append(row)

        if not rows:
            return {
                "is_d365": False,
                "entity_name": None,
                "has_row_index_col": False,
            }

        from app.utils.header_detector import (
            is_d365_head_row,
            extract_d365_meta,
        )

        first_row = [v.strip() for v in rows[0]] if rows[0] else []

        if is_d365_head_row(first_row):
            name, _ = extract_d365_meta(first_row)

            # Check if header row has "0" as first value (row index)
            has_row_index = False

            if len(rows) >= 2 and rows[1]:
                first_val = str(rows[1][0]).strip()
                has_row_index = first_val == "0"

            return {
                "is_d365": True,
                "entity_name": name,
                "has_row_index_col": has_row_index,
            }

        # Could be D365 without explicit HEAD row
        if rows and rows[0]:
            first_val = str(rows[0][0]).strip()

            if first_val == "0" and len(rows[0]) > 3:
                return {
                    "is_d365": False,
                    "entity_name": None,
                    "has_row_index_col": True,
                }

    except Exception:
        pass

    return {
        "is_d365": False,
        "entity_name": None,
        "has_row_index_col": False,
    }


def detect_file_type(fp: Path) -> dict:
    """
    Returns:
    {
        "adapter_type": "csv" | "csv_multi" | "excel",
        "discriminator_column": str | None,
        "sheet_names": list[str],
        "sheet_count": int,
        "is_d365": bool,
        "d365_entity_name": str | None,
        "has_row_index_col": bool,
    }
    """

    suffix = fp.suffix.lower()

    # ==========================================================
    # Excel Detection
    # ==========================================================
    if suffix in EXCEL_EXTENSIONS:
        sheets = detect_excel_sheets(fp)

        is_d365 = False
        d365_entity = None
        has_row_index = False

        try:
            import pandas as pd

            from app.utils.header_detector import (
                is_d365_head_row,
                extract_d365_meta,
            )

            df_raw = pd.read_excel(
                fp,
                sheet_name=0,
                header=None,
                nrows=3,
            )

            if not df_raw.empty:
                first_row = df_raw.iloc[0].tolist()

                first_row_str = [
                    str(v).strip()
                    for v in first_row
                ]

                if is_d365_head_row(first_row_str):
                    is_d365 = True

                    name, _ = extract_d365_meta(first_row_str)

                    d365_entity = name

                    if len(df_raw) >= 2:
                        has_row_index = (
                            str(df_raw.iloc[1].iloc[0]).strip() == "0"
                        )

        except Exception:
            pass

        return {
            "adapter_type": "excel",
            "discriminator_column": None,
            "sheet_names": sheets,
            "sheet_count": len(sheets),
            "is_d365": is_d365,
            "d365_entity_name": d365_entity,
            "has_row_index_col": has_row_index,
        }

    # ==========================================================
    # CSV / TSV / TXT Detection
    # ==========================================================
    encoding = detect_encoding(fp)

    try:
        with open(
            fp,
            "r",
            encoding=encoding,
            errors="replace",
        ) as f:
            sample = f.read(8_192)

        dialect = csv.Sniffer().sniff(
            sample,
            delimiters=",\t;|",
        )

        delimiter = dialect.delimiter

    except Exception:
        delimiter = ","

    # D365 Detection
    d365_info = detect_csv_d365_head(
        fp,
        encoding,
        delimiter,
    )

    try:
        with open(
            fp,
            "r",
            encoding=encoding,
            errors="replace",
        ) as f:
            reader = csv.reader(f, delimiter=delimiter)

            raw_headers = next(reader, [])

            headers_lower = [
                h.strip().lower()
                for h in raw_headers
            ]

    except Exception:
        return {
            "adapter_type": "csv",
            "discriminator_column": None,
            "sheet_names": [],
            "sheet_count": 0,
            "is_d365": d365_info["is_d365"],
            "d365_entity_name": d365_info["entity_name"],
            "has_row_index_col": d365_info["has_row_index_col"],
        }

    # ==========================================================
    # Multi-entity CSV detection
    # ==========================================================
    for candidate in DISCRIMINATOR_CANDIDATES:
        if candidate in headers_lower:
            idx = headers_lower.index(candidate)

            original = raw_headers[idx].strip()

            return {
                "adapter_type": "csv_multi",
                "discriminator_column": original,
                "sheet_names": [],
                "sheet_count": 0,
                "is_d365": d365_info["is_d365"],
                "d365_entity_name": d365_info["entity_name"],
                "has_row_index_col": d365_info["has_row_index_col"],
            }

    return {
        "adapter_type": "csv",
        "discriminator_column": None,
        "sheet_names": [],
        "sheet_count": 0,
        "is_d365": d365_info["is_d365"],
        "d365_entity_name": d365_info["entity_name"],
        "has_row_index_col": d365_info["has_row_index_col"],
    }