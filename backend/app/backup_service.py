"""Database backup export, verification, and serialization helpers."""
from __future__ import annotations

import gzip
import hashlib
import hmac
import json
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import Date, DateTime, Table, Uuid, func, select, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Base

BACKUP_FORMAT = "inpatient-backup-v1"
EXCLUDED_TABLES: frozenset[str] = frozenset({"auth_sessions", "sql_import_staging_rows"})
SUMMARY_TABLES: tuple[str, ...] = (
    "wards",
    "shift_types",
    "users",
    "daily_entries",
    "pressure_daily",
    "readmission_monthly",
    "announcements",
    "submission_events",
)
BANGKOK_TZ = timezone(timedelta(hours=7))


def get_backup_tables() -> list[Table]:
    """Return all tables eligible for backup in FK-safe dependency order."""
    return [table for table in Base.metadata.sorted_tables if table.name not in EXCLUDED_TABLES]


def serialize_value(value: Any) -> Any:
    """Convert non-JSON-native column values (UUID, date, datetime) into JSON-safe values."""
    if value is None:
        return None
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize_value(item) for item in value]
    return value


def serialize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Serialize a single table row mapping into JSON-safe values."""
    return {key: serialize_value(val) for key, val in row.items()}


def deserialize_row(table: Table, raw_row: dict[str, Any]) -> dict[str, Any]:
    """Convert serialized JSON values back to Python/SQLAlchemy types for a given table."""
    parsed: dict[str, Any] = {}
    for col in table.columns:
        if col.name not in raw_row:
            continue
        val = raw_row[col.name]
        if val is None:
            parsed[col.name] = None
            continue
        col_type = col.type
        if isinstance(col_type, (PGUUID, Uuid)):
            parsed[col.name] = val if isinstance(val, UUID) else UUID(str(val))
        elif isinstance(col_type, DateTime):
            parsed[col.name] = val if isinstance(val, datetime) else datetime.fromisoformat(str(val))
        elif isinstance(col_type, Date):
            if isinstance(val, datetime):
                parsed[col.name] = val.date()
            elif isinstance(val, date):
                parsed[col.name] = val
            else:
                parsed[col.name] = date.fromisoformat(str(val))
        else:
            parsed[col.name] = val
    return parsed


def compute_tables_checksum(tables_data: dict[str, list[dict[str, Any]]]) -> str:
    """Compute SHA-256 hex digest over canonical JSON of all backed-up table data."""
    canonical = json.dumps(
        tables_data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_backup_payload(
    tables_data: dict[str, list[dict[str, Any]]],
    actor_username: str,
    *,
    table_order: list[str] | None = None,
    created_at: datetime | None = None,
) -> dict[str, Any]:
    """Wrap serialized table rows into the versioned inpatient-backup-v1 envelope."""
    now_utc = created_at or datetime.now(timezone.utc)
    order = table_order if table_order is not None else list(tables_data.keys())
    ordered_tables = {name: tables_data.get(name, []) for name in order}
    row_counts = {name: len(ordered_tables[name]) for name in order}
    checksum = compute_tables_checksum(ordered_tables)
    return {
        "format": BACKUP_FORMAT,
        "created_at": now_utc.isoformat(),
        "created_by": actor_username,
        "table_order": order,
        "row_counts": row_counts,
        "checksum_sha256": checksum,
        "tables": ordered_tables,
    }


def compress_backup_payload(payload: dict[str, Any]) -> bytes:
    """Encode backup payload to UTF-8 JSON and compress deterministically with gzip."""
    raw_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return gzip.compress(raw_json, mtime=0)


def make_backup_filename(now_utc: datetime | None = None) -> str:
    """Build backup filename using Asia/Bangkok (UTC+7) timestamp."""
    ts = (now_utc or datetime.now(timezone.utc)).astimezone(BANGKOK_TZ)
    return f"inpatient-backup-{ts.strftime('%Y%m%d-%H%M%S')}.json.gz"


def verify_and_parse_backup_bytes(raw_bytes: bytes) -> dict[str, Any]:
    """Decompress (if gzip), parse JSON, validate format, and verify SHA-256 checksum."""
    if not raw_bytes:
        raise ValueError("empty_backup_file")

    if raw_bytes[:2] == b"\x1f\x8b":
        try:
            json_bytes = gzip.decompress(raw_bytes)
        except OSError as exc:
            raise ValueError("invalid_backup_gzip") from exc
    else:
        json_bytes = raw_bytes

    try:
        payload = json.loads(json_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid_backup_json") from exc

    if not isinstance(payload, dict):
        raise ValueError("invalid_backup_payload")

    if payload.get("format") != BACKUP_FORMAT:
        raise ValueError("unsupported_backup_format")

    tables_data = payload.get("tables")
    expected_checksum = payload.get("checksum_sha256")
    if not isinstance(tables_data, dict) or not isinstance(expected_checksum, str):
        raise ValueError("invalid_backup_structure")

    actual_checksum = compute_tables_checksum(tables_data)
    if not hmac.compare_digest(actual_checksum, expected_checksum):
        raise ValueError("backup_checksum_mismatch")

    return payload


async def get_backup_summary(db: AsyncSession) -> dict[str, Any]:
    """Return current row counts for key tables, total backup table count, and UTC timestamp."""
    backup_tables = get_backup_tables()
    counts: dict[str, int] = {}
    for table_name in SUMMARY_TABLES:
        table = Base.metadata.tables[table_name]
        count = await db.scalar(select(func.count()).select_from(table))
        counts[table_name] = int(count or 0)
    return {
        "tables": counts,
        "total_tables": len(backup_tables),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


async def export_backup_gzip(db: AsyncSession, actor_username: str) -> tuple[bytes, str, dict[str, Any]]:
    """Export all eligible database tables as a consistent, checksummed .json.gz archive."""
    bind = db.get_bind() if hasattr(db, "get_bind") else None
    dialect_name = getattr(getattr(bind, "dialect", None), "name", "")
    if dialect_name == "postgresql":
        # Close any prior read-only transaction (e.g. from auth dependencies) before setting isolation level.
        if hasattr(db, "in_transaction") and db.in_transaction():
            await db.rollback()
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))

    backup_tables = get_backup_tables()
    table_order = [table.name for table in backup_tables]
    tables_data: dict[str, list[dict[str, Any]]] = {}

    for table in backup_tables:
        pk_cols = list(table.primary_key.columns)
        stmt = select(table)
        if pk_cols:
            stmt = stmt.order_by(*pk_cols)
        result = await db.execute(stmt)
        tables_data[table.name] = [serialize_row(dict(row)) for row in result.mappings().all()]

    now_utc = datetime.now(timezone.utc)
    payload = build_backup_payload(
        tables_data,
        actor_username=actor_username,
        table_order=table_order,
        created_at=now_utc,
    )
    gz_bytes = compress_backup_payload(payload)
    filename = make_backup_filename(now_utc)
    return gz_bytes, filename, payload


MAX_BACKUP_UPLOAD_BYTES = 50 * 1024 * 1024
INSERT_BATCH_SIZE = 500
RESET_SHIFT_TYPES_SEQ_SQL = (
    "SELECT setval("
    "pg_get_serial_sequence('shift_types', 'id'), "
    "COALESCE((SELECT MAX(id) FROM shift_types), 1), "
    "(SELECT COUNT(*) > 0 FROM shift_types)"
    ")"
)


def validate_backup_has_active_admin(payload: dict[str, Any]) -> None:
    """Ensure the backup contains at least one active system_admin so restore cannot lock out admins."""
    tables_data = payload.get("tables") or {}
    users = tables_data.get("users") or []
    global_roles = tables_data.get("user_global_roles") or []
    active_user_ids = {
        str(row.get("id"))
        for row in users
        if isinstance(row, dict) and row.get("id") and row.get("is_active", True)
    }
    has_active_admin = any(
        isinstance(role, dict)
        and role.get("role_code") == "system_admin"
        and str(role.get("user_id")) in active_user_ids
        for role in global_roles
    )
    if not has_active_admin:
        raise ValueError("backup_missing_active_admin")


def summarize_backup_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Return safe, non-sensitive summary metadata for a verified backup payload."""
    tables_data: dict[str, list[dict[str, Any]]] = payload.get("tables") or {}
    backup_table_names = [table.name for table in get_backup_tables()]
    row_counts = {name: len(tables_data.get(name, [])) for name in backup_table_names}
    summary_counts = {name: row_counts.get(name, 0) for name in SUMMARY_TABLES}
    return {
        "format": payload.get("format"),
        "created_at": payload.get("created_at"),
        "created_by": payload.get("created_by"),
        "checksum_sha256": payload.get("checksum_sha256"),
        "total_tables": len(backup_table_names),
        "total_rows": sum(row_counts.values()),
        "tables": summary_counts,
        "row_counts": row_counts,
    }


async def restore_backup_replace_all(db: AsyncSession, payload: dict[str, Any]) -> dict[str, Any]:
    """Atomically replace all database contents with a verified backup payload."""
    validate_backup_has_active_admin(payload)

    tables_data: dict[str, list[dict[str, Any]]] = payload["tables"]
    backup_tables = get_backup_tables()
    restored_counts: dict[str, int] = {}

    if hasattr(db, "in_transaction") and db.in_transaction():
        await db.rollback()

    bind = db.get_bind() if hasattr(db, "get_bind") else None
    dialect_name = getattr(getattr(bind, "dialect", None), "name", "")

    async with db.begin():
        for table in reversed(Base.metadata.sorted_tables):
            await db.execute(table.delete())

        for table in backup_tables:
            raw_rows = tables_data.get(table.name, [])
            if raw_rows:
                deserialized = [deserialize_row(table, row) for row in raw_rows]
                for start in range(0, len(deserialized), INSERT_BATCH_SIZE):
                    batch = deserialized[start : start + INSERT_BATCH_SIZE]
                    await db.execute(table.insert(), batch)
            restored_counts[table.name] = len(raw_rows)

        if dialect_name == "postgresql":
            await db.execute(text(RESET_SHIFT_TYPES_SEQ_SQL))

    return {
        "restored": True,
        "total_tables": len(restored_counts),
        "total_rows": sum(restored_counts.values()),
        "row_counts": restored_counts,
        "checksum_sha256": payload["checksum_sha256"],
        "requires_relogin": True,
    }
