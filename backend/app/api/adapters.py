"""Adapter API endpoints — M1's REST interface."""

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.services.adapter_service import AdapterService
from app.schemas.source import (
    CSVUploadResponse, ConnectionResponse, SchemaExtractionResult,
    ModuleUpdateRequest, AdapterTypeResponse, SampleRowsResponse,
    ERPModuleResponse, D365SubmoduleResponse,
)
from app.adapters.factory import AdapterFactory
from app.adapters.csv_adapter import CSVAdapter
from app.adapters.excel_adapter import ExcelAdapter
from app.adapters.multi_csv_adapter import MultiTableCSVAdapter
from app.utils.file_type_detector import detect_file_type
from app.utils.d365_taxonomy import get_taxonomy_for_frontend

router = APIRouter(prefix="/api/adapters", tags=["adapters"])

ACCEPTED_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".xlsm", ".xlsb"}


@router.get("/types", response_model=list[AdapterTypeResponse])
async def get_adapter_types():
    labels = {
        "csv": "Custom ERP (CSV / Excel)",
        "csv_multi": "Multi-Table CSV",
        "excel": "Excel Workbook",
        "sap": "SAP",
        "odbc": "ODBC",
        "rest": "REST API",
        "tally": "Tally",
    }
    statuses = {
        "csv": "Ready", "csv_multi": "Ready", "excel": "Ready",
        "sap": "Coming Soon", "odbc": "Coming Soon", "rest": "Coming Soon",
        "tally": "Coming Soon",
    }
    types = AdapterFactory.get_supported_types()
    return [
        AdapterTypeResponse(
            type=t,
            label=labels.get(t, t),
            status=statuses.get(t, "Unknown"),
            config_schema=AdapterFactory.get_config_schema(t),
        )
        for t in types
    ]


@router.get("/erp-modules", response_model=list[ERPModuleResponse])
async def get_erp_modules():
    raw = get_taxonomy_for_frontend()
    result = []
    for mod in raw:
        submodules = [
            D365SubmoduleResponse(name=sub["name"], tables=sub["tables"])
            for sub in mod["submodules"]
        ]
        result.append(ERPModuleResponse(name=mod["name"], submodules=submodules))
    return result


@router.post("/migrations/{migration_id}/upload-csv", response_model=CSVUploadResponse)
async def upload_csv_file(
    migration_id: str,
    file: UploadFile = File(...),
    module: Optional[str] = None,
    submodule: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    suffix = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if suffix not in ACCEPTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {suffix}. Accepted: {', '.join(sorted(ACCEPTED_EXTENSIONS))}",
        )

    service = AdapterService(db)
    content = await file.read()

    # ── Compute SHA-256 hash for de-duplication ──
    file_hash = service.compute_file_hash(content)

    # ── Check for duplicate content ──
    dup_check = await service.check_duplicate_file(migration_id, file_hash, file.filename)

    if dup_check["is_duplicate"]:
        existing_name = dup_check["existing_filename"]
        existing_sub = dup_check.get("existing_submodule")
        location = f" under '{existing_sub}'" if existing_sub else ""
        raise HTTPException(
            status_code=409,
            detail=(
                f"Duplicate file detected. This file has exactly the same content as "
                f"'{existing_name}' which is already uploaded{location}. "
                f"Please remove the existing file first if you want to replace it."
            ),
        )

    # ── Save file (handles filename collisions with auto-suffix) ──
    file_path = await service.save_uploaded_file(migration_id, file.filename, content)

    detection = detect_file_type(file_path)
    adapter_type = detection["adapter_type"]
    discriminator_col = detection["discriminator_column"]
    sheet_names = detection.get("sheet_names", [])
    sheet_count = detection.get("sheet_count", 0)

    await service.update_migration_adapter_type(
        migration_id, adapter_type, discriminator_col, str(file_path),
        file_hash=file_hash,
        module=module,
        submodule=submodule,
    )

    row_count, col_count, delimiter, encoding = 0, 0, ",", "utf-8"
    try:
        if adapter_type == "excel":
            temp = ExcelAdapter({"file_path": str(file_path)})
            temp.connect()
            tables = temp.list_tables()
            row_count = sum(t.row_count for t in tables)
            if tables:
                schema = temp.get_schema(tables[0].name)
                col_count = len(schema.fields)
            temp.disconnect()
        elif adapter_type == "csv_multi":
            temp = MultiTableCSVAdapter({
                "file_path": str(file_path),
                "discriminator_column": discriminator_col,
            })
            temp.connect()
            tables = temp.list_tables()
            row_count = sum(t.row_count for t in tables)
            if tables:
                schema = temp.get_schema(tables[0].name)
                col_count = len(schema.fields)
            temp.disconnect()
        else:
            temp = CSVAdapter({
                "directory": str(file_path.parent),
                "single_file": str(file_path),
            })
            temp.connect()
            table_name = file_path.stem.lower()
            matching = [t for t in temp.list_tables() if t.name == table_name]
            if matching:
                row_count = matching[0].row_count
                schema = temp.get_schema(table_name)
                col_count = len(schema.fields)
                delimiter = matching[0].metadata.get("delimiter", ",")
                encoding = matching[0].metadata.get("encoding", "utf-8")
            temp.disconnect()
    except Exception:
        pass

    return CSVUploadResponse(
        filename=file.filename,
        table_name=file_path.stem.lower(),
        row_count=row_count,
        column_count=col_count,
        file_size_bytes=len(content),
        detected_delimiter=delimiter,
        detected_encoding=encoding,
        detected_adapter_type=adapter_type,
        discriminator_column=discriminator_col,
        sheet_names=sheet_names,
        sheet_count=sheet_count,
        file_path=str(file_path),
        file_hash=file_hash,
    )


@router.post("/migrations/{migration_id}/connect", response_model=ConnectionResponse)
async def connect_adapter(migration_id: str, db: AsyncSession = Depends(get_db)):
    service = AdapterService(db)
    result = await service.connect_adapter(migration_id)
    return ConnectionResponse(**result)


@router.post("/migrations/{migration_id}/extract-schema", response_model=SchemaExtractionResult)
async def extract_schema(migration_id: str, db: AsyncSession = Depends(get_db)):
    service = AdapterService(db)
    result = await service.extract_and_store_schema(migration_id)
    return SchemaExtractionResult(**result)


@router.get("/migrations/{migration_id}/tables/{table_name}/sample", response_model=SampleRowsResponse)
async def get_sample_rows(
    migration_id: str, table_name: str,
    n: int = Query(default=100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    service = AdapterService(db)
    result = await service.sample_rows(migration_id, table_name, n)
    return SampleRowsResponse(**result)


@router.put("/migrations/{migration_id}/tables/{table_name}/module")
async def update_table_module(
    migration_id: str, table_name: str, request: ModuleUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AdapterService(db)
    await service.update_table_module(
        migration_id, table_name,
        module=request.module,
        submodule=request.submodule,
        target_table=request.target_table,
    )
    return {"status": "updated", "table": table_name}


@router.delete("/migrations/{migration_id}/tables/{table_id}")
async def delete_source_table(
    migration_id: str, table_id: str,
    db: AsyncSession = Depends(get_db),
):
    service = AdapterService(db)
    await service.delete_table(migration_id, table_id)
    return {"status": "deleted", "table_id": table_id}


@router.delete("/migrations/{migration_id}/files")
async def delete_uploaded_file(
    migration_id: str,
    file_path: str = Query(..., description="Absolute path of the uploaded file to delete"),
    db: AsyncSession = Depends(get_db),
):
    service = AdapterService(db)
    await service.delete_uploaded_file(migration_id, file_path)
    return {"status": "deleted", "file_path": file_path}