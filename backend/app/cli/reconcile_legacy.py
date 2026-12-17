"""Read-only, aggregate reconciliation for one legacy data_all import batch."""
import argparse
import asyncio
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.cli.legacy_csv import key_counts, row_key
from app.db import get_session_factory
from app.models import DailyEntry, LegacyKeyMap, MigrationBatch, ShiftType, User, Ward
from app.schemas import COUNTER_FIELDS
from app.cli.import_legacy import (
    DAILY_KEY,
    SOURCE_SYSTEM,
    SOURCE_TABLE,
    business_key_hash,
    check_local_development_target,
    load_account_map,
    load_source,
    parse_last_date,
    resolve_entry_actor_id,
    parse_source_row,
)


def parse_args():
    parser = argparse.ArgumentParser(description="Read-only count and total comparison for one import batch.")
    parser.add_argument("--source", required=True, type=Path, help="Same normalized CSV copy used for import")
    parser.add_argument("--batch-id", required=True, type=UUID, help="migration_batch_id reported by importer")
    parser.add_argument("--account-map", type=Path, help="Same account mapping as import")
    return parser.parse_args()


ensure_local_dev_database = check_local_development_target


async def verified_batch(db, batch_id, checksum, table):
    batch = await db.get(MigrationBatch, batch_id)
    if not batch or batch.source_system != SOURCE_SYSTEM or batch.state not in {"completed", "completed_with_errors"}:
        raise RuntimeError("completed import batch was not found")
    if batch.source_checksum != checksum:
        raise RuntimeError("source checksum differs from the selected import batch")
    if batch.table_results and table not in batch.table_results:
        raise RuntimeError("source table differs from the selected import batch")
    return batch


async def reconcile(source_path: Path, batch_id: UUID, account_map_path: Path | None = None):
    ensure_local_dev_database()
    source_checksum, rows = load_source(source_path)
    actors = load_account_map(account_map_path)
    factory = get_session_factory()
    async with factory() as db:
        batch = await verified_batch(db, batch_id, source_checksum, SOURCE_TABLE)
        resolved = {}
        if actors:
            active = {u.username_normalized: u for u in await db.scalars(select(User).where(User.is_active.is_(True)))}
            resolved = {key: active.get(name) for key, name in actors.items()}

        batch_maps = (
            await db.execute(
                select(LegacyKeyMap).where(
                    LegacyKeyMap.migration_batch_id == batch_id,
                    LegacyKeyMap.source_system == SOURCE_SYSTEM,
                    LegacyKeyMap.source_table == SOURCE_TABLE,
                    LegacyKeyMap.target_table == "daily_entries",
                )
            )
        ).scalars().all()
        maps_by_hash = {item.source_key_hash: item for item in batch_maps}
        actor_digest = hashlib.sha256()
        expected_digest = (batch.table_results or {}).get(SOURCE_TABLE, {}).get("actor_digest")
        used_hashes = set()
        errors = Counter()
        if batch.table_results and (batch.rows_seen != len(rows) or batch.rows_imported != len(batch_maps)):
            errors["batch_count_mismatch"] += 1
        skips = Counter()
        occurrences = key_counts(rows, *DAILY_KEY)
        parsed_rows = []

        for row in rows:
            try:
                ward_code, service_date, legacy_shift_id, values = parse_source_row(row)
                source_hash = business_key_hash(ward_code, service_date, legacy_shift_id)
                source_status = "confirmed" if (row.get("i_status") or "").strip() == "1" else "unconfirmed"
                parsed_rows.append((source_hash, ward_code, service_date, legacy_shift_id, values, source_status, row))
            except ValueError as exc:
                errors[str(exc)] += 1

        source_totals = {field: 0 for field in (*COUNTER_FIELDS, "amount_bed")}
        target_totals = {field: 0 for field in (*COUNTER_FIELDS, "amount_bed")}
        comparable_source_rows = 0
        matched_rows = 0
        mismatched_rows = 0
        mismatch_fields = Counter()
        source_only = 0
        target_only_or_stale = 0

        for source_hash, ward_code, service_date, legacy_shift_id, values, source_status, row in parsed_rows:
            if occurrences[row_key(row, *DAILY_KEY)] > 1:
                errors["duplicate_source_business_key"] += 1
                continue
            comparable_source_rows += 1
            for field in COUNTER_FIELDS:
                source_totals[field] += int(values[field])
            if values["amount_bed"] is not None:
                source_totals["amount_bed"] += int(values["amount_bed"])

            crosswalk = maps_by_hash.get(source_hash)
            if not crosswalk:
                source_only += 1
                skips["source_key_not_in_batch_crosswalk"] += 1
                continue
            used_hashes.add(source_hash)
            ward = await db.scalar(select(Ward).where(Ward.legacy_code == ward_code))
            shift = await db.scalar(select(ShiftType).where(ShiftType.legacy_shift_id == legacy_shift_id))
            if not ward or not shift:
                errors["source_mapping_missing_during_reconciliation"] += 1
                continue
            target = await db.get(DailyEntry, crosswalk.target_id)
            if not target:
                errors["crosswalk_target_missing"] += 1
                continue

            matched_rows += 1
            expected = dict(status=source_status, ward_id=ward.id, shift_type_id=shift.id,
                            service_date=service_date, legacy_updated_at=parse_last_date(row.get("last_date")))
            actor_digest.update(source_hash.encode() + target.created_by.bytes + target.updated_by.bytes)
            if account_map_path or not row.get("user_update", "").strip():
                actor_id = resolve_entry_actor_id(row, resolved, batch.created_by)
                expected.update(created_by=actor_id, updated_by=actor_id)
            elif not expected_digest:
                errors["actor_not_checked_without_account_map"] += 1
            diff = [key for key, value in expected.items() if getattr(target, key) != value]
            mismatch_fields.update(diff)
            row_mismatch = bool(diff)
            for field in COUNTER_FIELDS:
                source_value = int(values[field])
                target_value = int(getattr(target, field))
                target_totals[field] += target_value
                if source_value != target_value:
                    mismatch_fields[field] += 1
                    row_mismatch = True
            source_beds = values["amount_bed"]
            target_beds = target.amount_bed
            if source_beds is not None:
                target_totals["amount_bed"] += int(target_beds or 0)
                if int(source_beds) != int(target_beds or 0):
                    mismatch_fields["amount_bed"] += 1
                    row_mismatch = True
            elif target_beds is not None:
                target_totals["amount_bed"] += int(target_beds)
                mismatch_fields["amount_bed"] += 1
                row_mismatch = True
            if row_mismatch:
                mismatched_rows += 1

        if expected_digest and actor_digest.hexdigest() != expected_digest:
            errors["batch_actor_digest_mismatch"] += 1
        target_only_or_stale = len(set(maps_by_hash) - used_hashes)
        summary = {
            "mode": "read_only_reconciliation",
            "migration_batch_id": str(batch_id),
            "source_checksum_sha256": source_checksum,
            "source_rows_seen": len(rows),
            "source_rows_comparable": comparable_source_rows,
            "target_rows_matched_by_crosswalk": matched_rows,
            "source_rows_without_batch_target": source_only,
            "batch_targets_without_current_source_row": target_only_or_stale,
            "rows_with_field_mismatch": mismatched_rows,
            "mismatch_field_counts": dict(mismatch_fields),
            "source_field_totals": source_totals,
            "target_field_totals_for_matched_rows": target_totals,
            "validation_error_counts": dict(errors),
            "skip_counts": dict(skips),
            "occupancy": {
                "status": "not_comparable",
                "reason": "batch_reconciliation_compares_source_fields_only",
            },
            "personal_data_in_report": False,
            "match_status": "match" if not (source_only or target_only_or_stale or mismatched_rows or errors) else "mismatch_or_unresolved",
        }
        await db.rollback()
        return summary


async def main():
    args = parse_args()
    try:
        summary = await reconcile(args.source, args.batch_id, args.account_map)
    except RuntimeError as exc:
        print(json.dumps({"status": "aborted", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2) from None
    except Exception:
        # Suppress database-driver details, which can include credentials or host information.
        print(json.dumps({"status": "aborted", "reason": "database_or_internal_error_details_suppressed"}), file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    if summary["match_status"] != "match":
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
