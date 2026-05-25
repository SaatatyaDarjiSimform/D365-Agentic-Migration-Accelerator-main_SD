"""
Adapter service — orchestrates adapter lifecycle for a migration.

Handles:
  - Mixed file types (csv, csv_multi, excel) in a single migration
  - Per-file adapter routing via source_config["uploaded_files"]
  - D365 entity name and metadata propagation
  - File de-duplication via SHA-256 content hashing
  - Filename collision handling (auto-suffix)
  - Delete uploaded file (removes from disk + config)
  - Delete extracted table (removes from DB)
"""

import uuid
import json
import hashlib
import shutil
from pathlib import Path
from typing import Optional
import logging
import pandas as pd

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.adapters.factory import AdapterFactory
from app.adapters.base import BaseAdapter
from app.models import Migration, SourceTable, SourceField
from app.models.source_field import DEFAULT_PROFILING_STATUS
from app.config import settings
from app.services.credential_service import CredentialService

logger = logging.getLogger(__name__)

_adapter_cache: dict[tuple[str, str], BaseAdapter] = {}

# Maximum sample value length before truncation (prevents DB overflow)
_MAX_SAMPLE_VAL_LEN = 200


class AdapterService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.credential_service = CredentialService()

    def _get_migration_upload_dir(self, migration_id: str) -> Path:
        d = Path(settings.upload_dir) / migration_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ─── File hashing & de-duplication ────────────────────────────

    @staticmethod
    def compute_file_hash(content: bytes) -> str:
        """Compute SHA-256 hash of file content."""
        return hashlib.sha256(content).hexdigest()

    async def check_duplicate_file(
        self, migration_id: str, file_hash: str, filename: str
    ) -> dict:
        """
        Check if a file with the same content hash (or same filename)
        has already been uploaded to this migration.

        Returns dict:
            is_duplicate: bool
            existing_filename: str | None   (matched by hash)
            existing_submodule: str | None  (submodule it was uploaded to)
            filename_conflict: bool          (same name, possibly different content)
        """
        migration = await self.db.get(Migration, migration_id)
        if not migration or not migration.source_config:
            return {
                "is_duplicate": False,
                "existing_filename": None,
                "existing_submodule": None,
                "filename_conflict": False,
            }

        config = json.loads(migration.source_config)
        uploaded_files: list[dict] = config.get("uploaded_files", [])

        hash_match = None
        name_match = None

        for entry in uploaded_files:
            # ── Content hash match (exact duplicate) ──
            if entry.get("file_hash") == file_hash:
                hash_match = entry
                break
            # ── Filename match (possible different content) ──
            entry_path = Path(entry.get("file_path", ""))
            if entry_path.name == filename:
                name_match = entry

        if hash_match:
            return {
                "is_duplicate": True,
                "existing_filename": Path(hash_match["file_path"]).name,
                "existing_submodule": hash_match.get("submodule"),
                "filename_conflict": False,
                "duplicate_type": "content",
            }

        if name_match:
            return {
                "is_duplicate": False,
                "existing_filename": filename,
                "existing_submodule": name_match.get("submodule"),
                "filename_conflict": True,
                "duplicate_type": "filename",
            }

        return {
            "is_duplicate": False,
            "existing_filename": None,
            "existing_submodule": None,
            "filename_conflict": False,
            "duplicate_type": None,
        }

    # ─── Adapter construction ──────────────────────────────────────

    def _build_adapter_for_file_entry(
        self, entry: dict, migration_id: str, base_config: dict
    ) -> BaseAdapter:
        file_path = entry["file_path"]
        adapter_type = entry.get("adapter_type", "csv")
        cache_key = (migration_id, file_path)

        if cache_key in _adapter_cache:
            cached = _adapter_cache[cache_key]
            if cached.is_connected:
                return cached
            del _adapter_cache[cache_key]

        resolved = self.credential_service.get_connection_credentials(adapter_type, base_config)

        if adapter_type == "csv_multi":
            resolved["file_path"] = file_path
            resolved["discriminator_column"] = entry.get("discriminator_column")
        elif adapter_type == "excel":
            resolved["file_path"] = file_path
            if entry.get("header_row") is not None:
                resolved["header_row"] = entry["header_row"]
        else:
            resolved["directory"] = str(self._get_migration_upload_dir(migration_id))
            resolved["single_file"] = file_path
            if entry.get("header_row") is not None:
                resolved["header_row"] = entry["header_row"]

        adapter = AdapterFactory.create(adapter_type, resolved)
        _adapter_cache[cache_key] = adapter
        return adapter

    async def connect_adapter(self, migration_id: str) -> dict:
        migration = await self.db.get(Migration, migration_id)
        if not migration:
            raise ValueError(f"Migration {migration_id} not found")

        config = json.loads(migration.source_config) if migration.source_config else {}
        uploaded_files = config.get("uploaded_files", [])

        if not uploaded_files:
            adapter = _adapter_cache.get((migration_id, "__legacy__"))
            if not adapter:
                adapter = await self._recreate_legacy_adapter(migration_id)
            result = adapter.connect()
            return {
                "success": result.success,
                "message": result.message,
                "tables_discovered": result.tables_discovered,
                "error": result.error,
            }

        total_tables = 0
        errors = []
        for entry in uploaded_files:
            try:
                adapter = self._build_adapter_for_file_entry(entry, migration_id, config)
                result = adapter.connect()
                if result.success:
                    total_tables += result.tables_discovered or 0
                else:
                    errors.append(f"{Path(entry['file_path']).name}: {result.error}")
            except Exception as e:
                errors.append(f"{Path(entry['file_path']).name}: {e}")

        return {
            "success": len(errors) == 0,
            "message": f"Connected {len(uploaded_files)} file(s), {total_tables} tables discovered.",
            "tables_discovered": total_tables,
            "error": "; ".join(errors) if errors else None,
        }

    # ─── Core extraction ───────────────────────────────────────────

    async def extract_and_store_schema(self, migration_id: str) -> dict:
        migration = await self.db.get(Migration, migration_id)
        if not migration:
            raise ValueError(f"Migration {migration_id} not found")

        config = json.loads(migration.source_config) if migration.source_config else {}
        uploaded_files: list[dict] = config.get("uploaded_files", [])

        if not uploaded_files:
            last = config.get("last_uploaded_file")
            if last:
                uploaded_files = [{
                    "file_path": last,
                    "adapter_type": config.get("detected_adapter_type", "csv"),
                    "discriminator_column": config.get("discriminator_column"),
                }]
            else:
                uploaded_files = [{
                    "file_path": None,
                    "adapter_type": "csv",
                    "discriminator_column": None,
                }]

        # Clean up previous extraction
        try:
            old_tables_stmt = select(SourceTable.id).where(SourceTable.migration_id == migration_id)
            old_table_ids = [r[0] for r in (await self.db.execute(old_tables_stmt)).all()]
            if old_table_ids:
                await self.db.execute(
                    SourceField.__table__.delete().where(
                        SourceField.source_table_id.in_(old_table_ids)
                    )
                )
                await self.db.execute(
                    SourceTable.__table__.delete().where(
                        SourceTable.migration_id == migration_id
                    )
                )
                logger.info(f"Cleaned up {len(old_table_ids)} old tables for re-extraction")
        except Exception as e:
            logger.warning(f"Cleanup failed (may be first extraction): {e}")

        results = {"tables_processed": 0, "fields_processed": 0, "errors": []}

        for entry in uploaded_files:
            file_path = entry.get("file_path")
            file_label = Path(file_path).name if file_path else "<dir>"
            try:
                adapter = self._build_adapter_for_file_entry(entry, migration_id, config)
                if not adapter.is_connected:
                    connect_result = adapter.connect()
                    if not connect_result.success:
                        results["errors"].append({
                            "file": file_label,
                            "error": connect_result.error,
                        })
                        continue

                tables = adapter.list_tables()
                logger.info(f"[{file_label}] Discovered {len(tables)} tables")

                for table_info in tables:
                    try:
                        display_name = table_info.name.replace("_", " ").title()
                        d365_entity = table_info.metadata.get("d365_entity_name")
                        if d365_entity:
                            display_name = d365_entity

                        # ── Resolve module/submodule ──
                        # Priority: 1) Explicitly assigned during upload step
                        #           2) Auto-detected from D365 taxonomy keywords
                        upload_module = entry.get("module")
                        upload_submodule = entry.get("submodule")
                        resolved_module = upload_module or table_info.module_hint
                        resolved_submodule = upload_submodule or table_info.submodule_hint

                        logger.info(
                            f"[{file_label}] Table '{table_info.name}': "
                            f"module={resolved_module} (upload={upload_module}, hint={table_info.module_hint}), "
                            f"submodule={resolved_submodule} (upload={upload_submodule}, hint={table_info.submodule_hint})"
                        )

                        source_table = SourceTable(
                            id=str(uuid.uuid4()),
                            migration_id=migration_id,
                            name=table_info.name,
                            display_name=(display_name or "")[:255],
                            module=resolved_module,
                            submodule=resolved_submodule,
                            row_count=table_info.row_count,
                            file_path=str(table_info.source_file) if table_info.source_file else None,
                            file_size_bytes=table_info.metadata.get("file_size_bytes"),
                            detected_delimiter=table_info.metadata.get("delimiter"),
                            detected_encoding=table_info.metadata.get("encoding"),
                        )
                        self.db.add(source_table)
                        await self.db.flush()

                        schema = adapter.get_schema(table_info.name)
                        sample_df = adapter.sample_rows(table_info.name, n=10)

                        for field_info in schema.fields:
                            sample_vals = []
                            if field_info.name in sample_df.columns:
                                sample_vals = (
                                    sample_df[field_info.name]
                                    .dropna()
                                    .head(10)
                                    .tolist()
                                )

                            sample_json = json.dumps(
                                [str(v)[:_MAX_SAMPLE_VAL_LEN] for v in sample_vals]
                            )

                            source_field = SourceField(
                                id=str(uuid.uuid4()),
                                source_table_id=source_table.id,
                                name=field_info.name,
                                inferred_type=field_info.inferred_type,
                                semantic_type=None,
                                semantic_confidence=None,
                                semantic_confirmed=False,
                                semantic_reason=None,
                                nullable=True,
                                is_pii=False,
                                pii_type=None,
                                pii_confidence=None,
                                pii_confirmed=False,
                                pii_reason=None,
                                unique_count=None,
                                null_count=None,
                                sample_values=sample_json,
                                is_primary_key_candidate=False,
                                is_foreign_key_hint=False,
                                fk_reference_table=None,
                                fk_reference_field=None,
                                fk_confidence=None,
                                fk_confirmed=False,
                                review_status="pending",
                                override_value=None,
                                reviewed_by_user=None,
                                llm_model_used=None,
                                profiling_status=DEFAULT_PROFILING_STATUS.copy(),
                            )
                            self.db.add(source_field)
                            results["fields_processed"] += 1
                        results["tables_processed"] += 1
                    except Exception as e:
                        await self.db.rollback()
                        logger.error(
                            f"[{file_label}] Failed table '{table_info.name}': {e}"
                        )
                        results["errors"].append({
                            "file": file_label,
                            "table": table_info.name,
                            "error": str(e)[:500],
                        })
            except Exception as e:
                logger.error(f"Failed to process file '{file_label}': {e}")
                results["errors"].append({"file": file_label, "error": str(e)[:500]})

        migration.status = "PROFILING"
        await self.db.commit()
        return results

    # ─── Sampling ──────────────────────────────────────────────────

    async def sample_rows(
        self, migration_id: str, table_name: str, n: int = 100
    ) -> dict:
        migration = await self.db.get(Migration, migration_id)
        config = (
            json.loads(migration.source_config)
            if migration and migration.source_config
            else {}
        )
        uploaded_files = config.get("uploaded_files", [])

        for entry in uploaded_files:
            try:
                adapter = self._build_adapter_for_file_entry(
                    entry, migration_id, config
                )
                if not adapter.is_connected:
                    adapter.connect()
                tables = adapter.list_tables()
                if any(t.name == table_name for t in tables):
                    df = adapter.sample_rows(table_name, n)
                    return {
                        "table": table_name,
                        "row_count": len(df),
                        "columns": list(df.columns),
                        "data": df.to_dict(orient="records"),
                    }
            except Exception:
                continue

        adapter = _adapter_cache.get((migration_id, "__legacy__"))
        if not adapter:
            adapter = await self._recreate_legacy_adapter(migration_id)
        df = adapter.sample_rows(table_name, n)
        return {
            "table": table_name,
            "row_count": len(df),
            "columns": list(df.columns),
            "data": df.to_dict(orient="records"),
        }

    # ─── Metadata updates ─────────────────────────────────────────

    async def update_table_module(
        self,
        migration_id: str,
        table_name: str,
        module: Optional[str] = None,
        submodule: Optional[str] = None,
        target_table: Optional[str] = None,
    ) -> None:
        stmt = (
            select(SourceTable)
            .where(SourceTable.migration_id == migration_id)
            .where(SourceTable.name == table_name)
        )
        result = await self.db.execute(stmt)
        st = result.scalar_one_or_none()
        if st:
            if module is not None:
                st.module = module
            if submodule is not None:
                st.submodule = submodule
            if target_table is not None:
                st.target_table = target_table
            await self.db.commit()

    # ─── Delete an extracted table from DB ─────────────────────────

    async def delete_table(self, migration_id: str, table_id: str) -> None:
        table = await self.db.get(SourceTable, table_id)
        if not table:
            raise ValueError(f"Table {table_id} not found")
        if table.migration_id != migration_id:
            raise ValueError(f"Table {table_id} does not belong to migration {migration_id}")
        await self.db.delete(table)
        await self.db.commit()
        logger.info(
            f"Deleted table '{table.name}' ({table_id}) from migration {migration_id}"
        )

    # ─── Delete an uploaded file (disk + config) ───────────────────

    async def delete_uploaded_file(self, migration_id: str, file_path: str) -> None:
        """Remove file from disk, from source_config, and from adapter cache."""
        fp = Path(file_path)
        if fp.exists():
            try:
                fp.unlink()
                logger.info(f"Deleted file from disk: {fp}")
            except Exception as e:
                logger.warning(f"Could not delete file {fp}: {e}")

        migration = await self.db.get(Migration, migration_id)
        if migration and migration.source_config:
            config = json.loads(migration.source_config)
            uploaded_files = config.get("uploaded_files", [])
            original_count = len(uploaded_files)
            config["uploaded_files"] = [
                entry
                for entry in uploaded_files
                if entry.get("file_path") != file_path
            ]
            if len(config["uploaded_files"]) < original_count:
                migration.source_config = json.dumps(config)
                await self.db.commit()
                logger.info(f"Removed file entry from config: {fp.name}")

        cache_key = (migration_id, file_path)
        if cache_key in _adapter_cache:
            del _adapter_cache[cache_key]

    # ─── Migration adapter type tracking ───────────────────────────

    async def update_migration_adapter_type(
        self,
        migration_id: str,
        adapter_type: str,
        discriminator_col: Optional[str],
        file_path: str,
        file_hash: Optional[str] = None,
        module: Optional[str] = None,
        submodule: Optional[str] = None,
    ) -> None:
        migration = await self.db.get(Migration, migration_id)
        if not migration:
            return

        config = json.loads(migration.source_config) if migration.source_config else {}
        uploaded_files: list[dict] = config.get("uploaded_files", [])

        new_entry = {
            "file_path": file_path,
            "adapter_type": adapter_type,
            "discriminator_column": discriminator_col,
            "file_hash": file_hash,  # NEW
            "module": module,        # NEW
            "submodule": submodule,  # NEW
        }

        replaced = False
        for i, entry in enumerate(uploaded_files):
            if entry.get("file_path") == file_path:
                uploaded_files[i] = new_entry
                replaced = True
                break
        if not replaced:
            uploaded_files.append(new_entry)

        config["uploaded_files"] = uploaded_files
        migration.source_config = json.dumps(config)
        await self.db.commit()

    # ─── File upload ───────────────────────────────────────────────

    async def save_uploaded_file(
        self, migration_id: str, filename: str, file_content: bytes
    ) -> Path:
        """
        Save uploaded file to disk. Handles filename collisions by
        appending a numeric suffix (e.g., 'data.csv' → 'data_2.csv').
        """
        upload_dir = self._get_migration_upload_dir(migration_id)
        safe_name = Path(filename).name
        file_path = upload_dir / safe_name

        # Handle filename collision — add suffix instead of overwriting
        if file_path.exists():
            stem = Path(safe_name).stem
            suffix = Path(safe_name).suffix
            counter = 2
            while file_path.exists():
                file_path = upload_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            logger.info(
                f"Filename collision: renamed '{safe_name}' → '{file_path.name}'"
            )

        with open(file_path, "wb") as f:
            f.write(file_content)
        logger.info(f"Saved uploaded file: {file_path}")
        return file_path

    # ─── Internal helpers ──────────────────────────────────────────

    async def _recreate_legacy_adapter(self, migration_id: str) -> BaseAdapter:
        migration = await self.db.get(Migration, migration_id)
        if not migration:
            raise ValueError(f"Migration {migration_id} not found")
        config = (
            json.loads(migration.source_config)
            if migration.source_config
            else {}
        )
        resolved = self.credential_service.get_connection_credentials(
            migration.source_adapter_type, config
        )
        if migration.source_adapter_type == "csv":
            resolved["directory"] = str(self._get_migration_upload_dir(migration_id))
        adapter = AdapterFactory.create(migration.source_adapter_type, resolved)
        adapter.connect()
        _adapter_cache[(migration_id, "__legacy__")] = adapter
        return adapter
