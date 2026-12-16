"""FastAPI router for Admin Database Backup (System Admin only)."""
from typing import Annotated, Callable

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.backup_service import export_backup_gzip, get_backup_summary
from app.db import get_db_session
from app.models import User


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

    return router
