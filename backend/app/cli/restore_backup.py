"""CLI to verify (dry-run by default) and restore an inpatient-backup-v1 archive."""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.backup_service import (
    deserialize_row,
    get_backup_tables,
    verify_and_parse_backup_bytes,
)
from app.db import get_session_factory
from app.models import Base

GUARD_TABLES: tuple[str, ...] = ("users", "wards", "daily_entries")
INSERT_BATCH_SIZE = 500
RESET_SHIFT_TYPES_SEQ_SQL = (
    "SELECT setval("
    "pg_get_serial_sequence('shift_types', 'id'), "
    "COALESCE((SELECT MAX(id) FROM shift_types), 1), "
    "(SELECT COUNT(*) > 0 FROM shift_types)"
    ")"
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify and restore an inpatient-backup-v1 .json.gz backup archive (dry-run by default)."
    )
    parser.add_argument(
        "--file",
        required=True,
        dest="file_path",
        help="Path to the backup .json.gz file.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Actually restore data into an empty target database. Without this flag, only dry-run verification runs.",
    )
    return parser.parse_args(argv)


def load_and_verify_backup_file(path: Path) -> dict[str, Any]:
    raw_bytes = path.read_bytes()
    return verify_and_parse_backup_bytes(raw_bytes)


def format_backup_summary(payload: dict[str, Any]) -> str:
    tables_data: dict[str, list[dict[str, Any]]] = payload.get("tables", {})
    table_order: list[str] = payload.get("table_order") or list(tables_data.keys())
    total_rows = sum(len(tables_data.get(name, [])) for name in table_order)
    lines = [
        f"Format      : {payload.get('format')}",
        f"Created at  : {payload.get('created_at')}",
        f"Created by  : {payload.get('created_by')}",
        f"Checksum OK : {payload.get('checksum_sha256')}",
        f"Tables ({len(table_order)}), Total rows ({total_rows}):",
    ]
    for name in table_order:
        count = len(tables_data.get(name, []))
        lines.append(f"  - {name}: {count} rows")
    return "\n".join(lines)


async def restore_payload_to_db(db: AsyncSession, payload: dict[str, Any]) -> dict[str, int]:
    """Restore verified backup payload into an empty target database within a single transaction."""
    tables_data: dict[str, list[dict[str, Any]]] = payload["tables"]
    backup_tables = get_backup_tables()
    restored_counts: dict[str, int] = {}

    async with db.begin():
        non_empty: dict[str, int] = {}
        for guard_name in GUARD_TABLES:
            table = Base.metadata.tables[guard_name]
            count = int(await db.scalar(select(func.count()).select_from(table)) or 0)
            if count > 0:
                non_empty[guard_name] = count
        if non_empty:
            details = ", ".join(f"{name}={cnt}" for name, cnt in non_empty.items())
            raise RuntimeError(f"target_database_not_empty: {details}")

        for table in backup_tables:
            raw_rows = tables_data.get(table.name, [])
            if raw_rows:
                deserialized = [deserialize_row(table, row) for row in raw_rows]
                for start in range(0, len(deserialized), INSERT_BATCH_SIZE):
                    batch = deserialized[start : start + INSERT_BATCH_SIZE]
                    await db.execute(table.insert(), batch)
            restored_counts[table.name] = len(raw_rows)

        await db.execute(text(RESET_SHIFT_TYPES_SEQ_SQL))

    return restored_counts


async def run_cli(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    backup_path = Path(args.file_path)

    if not backup_path.is_file():
        print(f"Error: backup file not found: {backup_path}", file=sys.stderr)
        return 1

    try:
        payload = load_and_verify_backup_file(backup_path)
    except (OSError, ValueError) as exc:
        print(f"Error: backup verification failed ({exc})", file=sys.stderr)
        return 1

    print(format_backup_summary(payload))

    if not args.apply:
        print("\nDry-run completed. No database changes were made. Pass --apply to restore.")
        return 0

    factory = get_session_factory()
    async with factory() as db:
        try:
            restored_counts = await restore_payload_to_db(db, payload)
        except RuntimeError as exc:
            print(f"Error: restore aborted ({exc})", file=sys.stderr)
            return 1

    total_restored = sum(restored_counts.values())
    print(f"\nRestore completed successfully: {len(restored_counts)} tables, {total_restored} rows restored.")
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(run_cli()))


if __name__ == "__main__":
    main()
