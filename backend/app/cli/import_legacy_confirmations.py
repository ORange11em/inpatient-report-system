"""Import data_confirm history without fabricating an actor or timestamp."""
import argparse
import asyncio
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from sqlalchemy import select

from app.cli.import_legacy import BANGKOK_TZ, SOURCE_SYSTEM, check_local_development_target, find_actor
from app.cli.legacy_csv import NULLS, load_account_map, parse_timestamp, read_csv
from app.db import get_session_factory
from app.models import DailyEntry, LegacyConfirmationRecord, LegacyImportIssue, MigrationBatch, ShiftType, User, Ward

SOURCE_TABLE = "data_confirm"
HEADERS = {"ward", "idate", "wage_type_id", "cdate", "cuser"}


def parse_args():
    parser = argparse.ArgumentParser(description="Dry-run or import normalized data_confirm.csv history.")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--account-map", type=Path, help="CSV columns: legacy_account_id,target_username")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--actor-username", help="Existing system-admin import operator; not treated as confirmer")
    return parser.parse_args()


def parse_optional_date(raw):
    value = (raw or "").strip()
    if value in NULLS:
        return None
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("invalid_ward_date_or_shift")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid_ward_date_or_shift") from None


parse_optional_datetime = parse_timestamp


def safe_row_hash(row, ordinal):
    canonical = json.dumps({k: (row.get(k) or "").strip() for k in sorted(row)}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(f"data_confirm|{canonical}|{ordinal}".encode()).hexdigest()


def load_history(path):
    checksum, rows, headers = read_csv(path, HEADERS)
    # Additional fields would silently change the occurrence identity of an event.
    if headers != HEADERS:
        raise RuntimeError("unexpected_confirmation_columns")
    return checksum, rows


async def prepare_history(db, rows, actor_map):
    wards = {w.legacy_code: w for w in await db.scalars(select(Ward))}
    shifts = {s.legacy_shift_id: s for s in await db.scalars(select(ShiftType))}
    users = {u.username_normalized: u.id for u in await db.scalars(select(User).where(User.is_active.is_(True)))}
    prepared, issues, dates = {}, [], []
    ordinals = Counter()
    for row in rows:
        key = safe_row_hash(row, 1)
        ordinals[key] += 1
        row_hash = safe_row_hash(row, ordinals[key])
        try:
            day = parse_optional_date(row["idate"])
            code = row["ward"].strip()
            raw_shift = row["wage_type_id"].strip().lstrip("0")
            if not day or code in NULLS or not re.fullmatch("[0-9]{1,5}", raw_shift) or int(raw_shift) > 32767:
                raise ValueError("invalid_ward_date_or_shift")
            dates.append(day)
            ward, shift = wards.get(code), shifts.get(int(raw_shift))
            if not ward or not ward.is_active:
                raise ValueError("ward_mapping_missing")
            if not shift or not shift.is_active:
                raise ValueError("shift_mapping_missing")
            raw_user = row["cuser"].strip()
            if len(raw_user) > 80:
                raise ValueError("invalid_confirmation_account")
            try:
                stamp = parse_optional_datetime(row["cdate"])
            except ValueError:
                raise ValueError("invalid_confirmation_timestamp") from None
        except ValueError as exc:
            issues.append((row_hash, str(exc)))
            continue

        ref = None if raw_user in NULLS else raw_user
        actor = users.get(actor_map.get(ref)) if ref else None
        entry = await db.scalar(select(DailyEntry.id).where(
            DailyEntry.ward_id == ward.id, DailyEntry.service_date == day, DailyEntry.shift_type_id == shift.id,
        ))
        if stamp is None:
            issues.append((row_hash, "confirmation_time_missing"))
        elif stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=BANGKOK_TZ)
        if ref and not actor:
            issues.append((row_hash, "target_account_missing_or_inactive" if ref in actor_map else "legacy_account_unmapped"))
        if entry is None:
            issues.append((row_hash, "daily_entry_not_found"))
        prepared[row_hash] = dict(entry_id=entry, ward_id=ward.id, service_date=day, legacy_shift_id=int(raw_shift),
                                  legacy_account_ref=ref, actor_id=actor, confirmed_at=stamp)
    return prepared, issues, dates


async def run(source_path, map_path, apply, operator_username):
    check_local_development_target()
    checksum, rows = load_history(source_path)
    actor_map = load_account_map(map_path)
    factory = get_session_factory()
    async with factory() as db:
        operator = await find_actor(db, operator_username)
        if apply and not operator:
            raise RuntimeError("--apply requires an active existing --actor-username")
        prepared, issues, dates = await prepare_history(db, rows, actor_map)
        invalid = len(rows) - len(prepared)
        counts = Counter(rows_seen=len(rows), rows_imported=0, rows_skipped=0, rows_would_import=0,
                         rows_invalid=invalid, rows_failed=invalid)
        batch = None
        if apply:
            batch = MigrationBatch(source_system=SOURCE_SYSTEM, source_checksum=checksum, state="running",
                                   rows_seen=len(rows), created_by=operator.id)
            db.add(batch)
            await db.flush()
        for key, values in prepared.items():
            prior = await db.scalar(select(LegacyConfirmationRecord.id).where(LegacyConfirmationRecord.source_row_hash == key))
            if prior:
                counts["rows_skipped"] += 1
                continue
            if values["legacy_account_ref"]:
                counts["account_mapped" if values["actor_id"] else "account_unmapped"] += 1
            counts["timestamp_missing"] += values["confirmed_at"] is None
            counts["entry_missing"] += values["entry_id"] is None
            if apply:
                db.add(LegacyConfirmationRecord(source_row_hash=key, migration_batch_id=batch.id, **values))
                counts["rows_imported"] += 1
            else:
                counts["rows_would_import"] += 1
        if apply:
            for key, reason in issues:
                found = await db.scalar(select(LegacyImportIssue.id).where(
                    LegacyImportIssue.source_table == SOURCE_TABLE, LegacyImportIssue.source_row_hash == key,
                    LegacyImportIssue.reason_code == reason,
                ))
                if not found:
                    db.add(LegacyImportIssue(migration_batch_id=batch.id, source_table=SOURCE_TABLE,
                                             source_row_hash=key, reason_code=reason))
            batch.rows_imported = counts["rows_imported"]
            batch.rows_skipped = counts["rows_skipped"]
            batch.rows_failed = batch.rows_rejected = invalid
            batch.table_results = {SOURCE_TABLE: dict(counts)}
            batch.state = "completed_with_errors" if issues else "completed"
            await db.commit()
        else:
            await db.rollback()

    return {"mode": "apply" if apply else "dry_run", "source_table": SOURCE_TABLE, "checksum_sha256": checksum,
            "source_date_range": {"min": min(dates).isoformat() if dates else None,
                                  "max": max(dates).isoformat() if dates else None},
            "migration_batch_id": str(batch.id) if batch else None, "counts": dict(counts),
            "exception_counts": dict(Counter(reason for _, reason in issues))}


async def main():
    args = parse_args()
    try:
        result = await run(args.source, args.account_map, args.apply, args.actor_username)
    except RuntimeError as exc:
        print(json.dumps({"status": "aborted", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2) from None
    except Exception:
        print(json.dumps({"status": "aborted", "reason": "database_or_source_error_details_suppressed"}), file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    if result["counts"]["rows_failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
