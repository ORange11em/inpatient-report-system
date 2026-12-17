"""FastAPI router for Admin Database Backup & Restore (System Admin only)."""
import hmac
from typing import Annotated, Callable

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.backup_service import (
    MAX_BACKUP_UPLOAD_BYTES,
    export_backup_gzip,
    get_backup_summary,
    restore_backup_replace_all,
    summarize_backup_payload,
    validate_backup_has_active_admin,
    verify_and_parse_backup_bytes,
)
from app.db import get_db_session
from app.models import User


async def _read_and_verify_upload(file: UploadFile) -> dict:
    filename = (file.filename or "").strip().lower()
    if not (filename.endswith(".json.gz") or filename.endswith(".json")):
        raise HTTPException(status_code=422, detail="invalid_backup_file_extension")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=422, detail="empty_backup_file")
    if len(raw_bytes) > MAX_BACKUP_UPLOAD_BYTES:
        raise HTTPException(status_code=422, detail="backup_file_too_large")

    try:
        payload = verify_and_parse_backup_bytes(raw_bytes)
        validate_backup_has_active_admin(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return payload


def build_backup_router(require_admin_dep: Callable, require_csrf_dep: Callable) -> APIRouter:
    router = APIRouter(prefix="/admin/backup", tags=["admin-backup"])

    @router.get("/summary")
    async def backup_summary(
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        return await get_backup_summary(db)

    @router.post("/export", dependencies=[Depends(require_csrf_dep)])
    async def backup_export(
        db: Annotated[AsyncSession, Depends(get_db_session)],
        admin_user: Annotated[User, Depends(require_admin_dep)],
    ):
        gz_bytes, filename, _payload = await export_backup_gzip(db, actor_username=admin_user.username)
        return Response(
            content=gz_bytes,
            media_type="application/gzip",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )

    @router.post("/restore/preview", dependencies=[Depends(require_csrf_dep)])
    async def backup_restore_preview(
        file: Annotated[UploadFile, File(...)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        payload = await _read_and_verify_upload(file)
        return summarize_backup_payload(payload)

    @router.post("/restore", dependencies=[Depends(require_csrf_dep)])
    async def backup_restore_apply(
        file: Annotated[UploadFile, File(...)],
        expected_checksum: Annotated[str, Form(...)],
        db: Annotated[AsyncSession, Depends(get_db_session)],
        _: Annotated[User, Depends(require_admin_dep)],
    ):
        payload = await _read_and_verify_upload(file)
        if not hmac.compare_digest(payload["checksum_sha256"], expected_checksum.strip()):
            raise HTTPException(status_code=409, detail="backup_checksum_mismatch")
        try:
            return await restore_backup_replace_all(db, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="backup_restore_failed") from exc

    return router
