"""FastAPI router for Wave 3 — Web SQL Import & Staging (System Admin only)."""
from datetime import datetime
from typing import Annotated, Any, Callable
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.models import SqlImportBatch, SqlImportStagingRow, User
from app.sql_import_parser import (
    SUPPORTED_TABLES,
    TABLE_LABELS_TH,
    SqlParseError,
    get_editable_fields_for_table,
)
from app.sql_import_service import (
    build_error_report_csv,
    cancel_batch,
    commit_valid_rows,
    compare_duplicate_row,
    create_staging_batch_from_sql,
    edit_staging_row,
    get_batch_or_404,
    restore_skipped_rows,
    skip_all_error_rows,
    skip_rows,
    validate_batch,
)


class ImportBatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    file_checksum: str
    file_size_bytes: int
    status: str
    total_rows: int
    valid_rows: int
    error_rows: int
    duplicate_rows: int
    skipped_rows: int
    imported_rows: int
    ignored_tables: dict[str, Any] | None = None
    table_summary: dict[str, Any] | None = None
    migration_batch_id: UUID | None = None
    created_by: UUID
    created_by_username: str | None = None
    created_by_name: str | None = None
    created_at: datetime
    validated_at: datetime | None = None
    imported_at: datetime | None = None
    cancelled_at: datetime | None = None


class StagingRowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    batch_id: UUID
    row_index: int
    source_table: str
    table_label: str
    business_key: str | None = None
    status: str
    previous_status: str | None = None
    raw_data: dict[str, Any]
    edited_data: dict[str, Any]
    errors: list[dict[str, Any]]
    warnings: list[dict[str, Any]]
    duplicate_info: dict[str, Any] | None = None
    is_edited: bool
    updated_at: datetime
    editable_fields: list[dict[str, str]]


class ImportRowsPageOut(BaseModel):
    batch: ImportBatchOut
    items: list[StagingRowOut]
    total_filtered: int
    page: int
    page_size: int
    total_pages: int


class EditRowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    edited_data: dict[str, Any]


class EditRowResponse(BaseModel):
    batch: ImportBatchOut
    row: StagingRowOut


class RowIdsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    row_ids: list[UUID] = Field(min_length=1, max_length=5000)


class RestoreRowsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    row_ids: list[UUID] | None = Field(default=None, max_length=5000)
    restore_all: bool = False


class BatchActionResponse(BaseModel):
    batch: ImportBatchOut
    affected_rows: int


class CommitImportResponse(BaseModel):
    batch: ImportBatchOut
    imported_count: int
    imported_by_table: dict[str, int]
    migration_batch_id: str


class CompareFieldOut(BaseModel):
    field: str
    label: str
    staged_value: str
    existing_value: str
    is_different: bool


class DuplicateCompareOut(BaseModel):
    row_id: str
    row_index: int
    source_table: str
    table_label: str
    business_key: str | None = None
    status: str
    conflict_type: str
    summary: str
    existing_id: str | None = None
    existing_row_index: int | None = None
    diff_count: int
    fields: list[CompareFieldOut]


async def _serialize_batch(db: AsyncSession, batch: SqlImportBatch, users_cache: dict[UUID, User] | None = None) -> ImportBatchOut:
    creator = users_cache.get(batch.created_by) if users_cache is not None else await db.get(User, batch.created_by)
    return ImportBatchOut(
        id=batch.id,
        filename=batch.filename,
        file_checksum=batch.file_checksum,
        file_size_bytes=batch.file_size_bytes,
        status=batch.status,
        total_rows=batch.total_rows,
        valid_rows=batch.valid_rows,
        error_rows=batch.error_rows,
        duplicate_rows=batch.duplicate_rows,
        skipped_rows=batch.skipped_rows,
        imported_rows=batch.imported_rows,
        ignored_tables=batch.ignored_tables,
        table_summary=batch.table_summary,
        migration_batch_id=batch.migration_batch_id,
        created_by=batch.created_by,
        created_by_username=creator.username if creator else None,
        created_by_name=(creator.full_name or creator.username) if creator else None,
        created_at=batch.created_at,
        validated_at=batch.validated_at,
        imported_at=batch.imported_at,
        cancelled_at=batch.cancelled_at,
    )


def _serialize_row(row: SqlImportStagingRow) -> StagingRowOut:
    return StagingRowOut(
        id=row.id,
        batch_id=row.batch_id,
        row_index=row.row_index,
        source_table=row.source_table,
        table_label=TABLE_LABELS_TH.get(row.source_table, row.source_table),
        business_key=row.business_key,
        status=row.status,
        previous_status=row.previous_status,
        raw_data=row.raw_data or {},
        edited_data=row.edited_data or {},
        errors=row.errors or [],
        warnings=row.warnings or [],
        duplicate_info=row.duplicate_info,
        is_edited=row.is_edited,
        updated_at=row.updated_at,
        editable_fields=get_editable_fields_for_table(row.source_table),
    )


def build_import_router(require_admin_dep: Callable, require_csrf_dep: Callable) -> APIRouter:
    router = APIRouter(prefix="/admin/import", tags=["admin-import"])

    @router.post("/upload", response_model=ImportBatchOut, status_code=201, dependencies=[Depends(require_csrf_dep)])
    async def upload_sql_file(
        file: Annotated[UploadFile, File(...)],
        db: Annotated[AsyncSession, Depends(get_db_session)],
        admin_user: Annotated[User, Depends(require_admin_dep)],
    ):
        filename = (file.filename or "").strip()
        if not filename.lower().endswith(".sql"):
            raise HTTPException(status_code=422, detail="invalid_sql_file_extension")
        raw_bytes = await file.read()
        try:
            batch = await create_staging_batch_from_sql(
                db,
                filename=filename,
                raw_bytes=raw_bytes,
                actor=admin_user,
            )
        except SqlParseError as exc:
            raise HTTPException(status_code=422, detail={"code": exc.code, "message": exc.message})
        return await _serialize_batch(db, batch)

    @router.get("/batches", response_model=list[ImportBatchOut])
    async def list_import_batches(
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
        limit: int = Query(default=50, ge=1, le=200),
    ):
        batches = (
            await db.scalars(
                select(SqlImportBatch).order_by(SqlImportBatch.created_at.desc()).limit(limit)
            )
        ).all()
        user_ids = {b.created_by for b in batches}
        users_map: dict[UUID, User] = {}
        if user_ids:
            users = (await db.scalars(select(User).where(User.id.in_(user_ids)))).all()
            users_map = {u.id: u for u in users}
        return [await _serialize_batch(db, b, users_map) for b in batches]

    @router.get("/batches/{batch_id}", response_model=ImportBatchOut)
    async def get_import_batch(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch = await get_batch_or_404(db, batch_id)
        return await _serialize_batch(db, batch)

    @router.get("/batches/{batch_id}/rows", response_model=ImportRowsPageOut)
    async def list_staging_rows(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
        row_status: str = Query(default="all", alias="status", pattern="^(all|valid|error|duplicate|skipped|imported|pending)$"),
        source_table: str | None = Query(default=None),
        search: str | None = Query(default=None, max_length=120),
        page: int = Query(default=1, ge=1, le=5000),
        page_size: int = Query(default=25, ge=1, le=200),
    ):
        batch = await get_batch_or_404(db, batch_id)
        filters = [SqlImportStagingRow.batch_id == batch.id]
        if row_status != "all":
            filters.append(SqlImportStagingRow.status == row_status)
        if source_table and source_table != "all":
            if source_table not in SUPPORTED_TABLES:
                raise HTTPException(status_code=422, detail="unsupported_source_table")
            filters.append(SqlImportStagingRow.source_table == source_table)
        if search and search.strip():
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    SqlImportStagingRow.business_key.ilike(term),
                    SqlImportStagingRow.source_table.ilike(term),
                )
            )

        total_filtered = int(
            await db.scalar(select(func.count(SqlImportStagingRow.id)).where(*filters)) or 0
        )
        total_pages = max(1, (total_filtered + page_size - 1) // page_size)
        offset = (page - 1) * page_size
        rows = (
            await db.scalars(
                select(SqlImportStagingRow)
                .where(*filters)
                .order_by(SqlImportStagingRow.row_index)
                .offset(offset)
                .limit(page_size)
            )
        ).all()

        return ImportRowsPageOut(
            batch=await _serialize_batch(db, batch),
            items=[_serialize_row(r) for r in rows],
            total_filtered=total_filtered,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    @router.post("/batches/{batch_id}/validate", response_model=ImportBatchOut, dependencies=[Depends(require_csrf_dep)])
    async def revalidate_import_batch(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch = await get_batch_or_404(db, batch_id)
        await validate_batch(db, batch)
        await db.commit()
        await db.refresh(batch)
        return await _serialize_batch(db, batch)

    @router.patch("/batches/{batch_id}/rows/{row_id}", response_model=EditRowResponse, dependencies=[Depends(require_csrf_dep)])
    async def patch_staging_row(
        batch_id: UUID,
        row_id: UUID,
        payload: EditRowRequest,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch, row = await edit_staging_row(db, batch_id, row_id, payload.edited_data)
        return EditRowResponse(batch=await _serialize_batch(db, batch), row=_serialize_row(row))

    @router.get("/batches/{batch_id}/rows/{row_id}/compare", response_model=DuplicateCompareOut)
    async def get_duplicate_comparison(
        batch_id: UUID,
        row_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        result = await compare_duplicate_row(db, batch_id, row_id)
        return DuplicateCompareOut(**result)

    @router.post("/batches/{batch_id}/rows/skip", response_model=BatchActionResponse, dependencies=[Depends(require_csrf_dep)])
    async def skip_selected_rows(
        batch_id: UUID,
        payload: RowIdsRequest,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch, affected = await skip_rows(db, batch_id, payload.row_ids)
        return BatchActionResponse(batch=await _serialize_batch(db, batch), affected_rows=affected)

    @router.post("/batches/{batch_id}/rows/skip-errors", response_model=BatchActionResponse, dependencies=[Depends(require_csrf_dep)])
    async def skip_all_errors(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch, affected = await skip_all_error_rows(db, batch_id)
        return BatchActionResponse(batch=await _serialize_batch(db, batch), affected_rows=affected)

    @router.post("/batches/{batch_id}/rows/restore", response_model=BatchActionResponse, dependencies=[Depends(require_csrf_dep)])
    async def restore_rows(
        batch_id: UUID,
        payload: RestoreRowsRequest,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch, affected = await restore_skipped_rows(
            db,
            batch_id,
            row_ids=payload.row_ids,
            restore_all=payload.restore_all,
        )
        return BatchActionResponse(batch=await _serialize_batch(db, batch), affected_rows=affected)

    @router.post("/batches/{batch_id}/commit", response_model=CommitImportResponse, dependencies=[Depends(require_csrf_dep)])
    async def commit_import_batch(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        admin_user: Annotated[User, Depends(require_admin_dep)],
    ):
        batch, summary = await commit_valid_rows(db, batch_id, admin_user)
        return CommitImportResponse(
            batch=await _serialize_batch(db, batch),
            imported_count=summary["imported_count"],
            imported_by_table=summary["imported_by_table"],
            migration_batch_id=summary["migration_batch_id"],
        )

    @router.post("/batches/{batch_id}/cancel", response_model=ImportBatchOut, dependencies=[Depends(require_csrf_dep)])
    async def cancel_import_batch(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        batch = await cancel_batch(db, batch_id)
        return await _serialize_batch(db, batch)

    @router.get("/batches/{batch_id}/errors/download")
    async def download_error_report(
        batch_id: UUID,
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        filename, payload_bytes = await build_error_report_csv(db, batch_id)
        return Response(
            content=payload_bytes,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )

    return router
