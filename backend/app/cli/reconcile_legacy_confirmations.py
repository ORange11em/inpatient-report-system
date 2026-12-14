"""Read-only comparison of one data_confirm batch, including repeated events."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
import sys
from uuid import UUID

from sqlalchemy import select

from app.cli.import_legacy_confirmations import SOURCE_TABLE, load_history, prepare_history
from app.cli.legacy_csv import load_account_map
from app.cli.reconcile_legacy import ensure_local_dev_database, verified_batch
from app.db import get_session_factory
from app.models import LegacyConfirmationRecord, LegacyImportIssue


async def reconcile(source_path: Path, batch_id: UUID, account_map_path: Path | None = None):
    ensure_local_dev_database()
    checksum, rows = load_history(source_path)
    actor_map = load_account_map(account_map_path)
    factory = get_session_factory()
    async with factory() as db:
        batch = await verified_batch(db, batch_id, checksum, SOURCE_TABLE)
        expected, issues, _ = await prepare_history(db, rows, actor_map)
        targets = {item.source_row_hash: item for item in await db.scalars(
            select(LegacyConfirmationRecord).where(LegacyConfirmationRecord.migration_batch_id == batch_id)
        )}
        recorded = set(await db.execute(select(LegacyImportIssue.source_row_hash, LegacyImportIssue.reason_code)
                                        .where(LegacyImportIssue.migration_batch_id == batch_id,
                                               LegacyImportIssue.source_table == SOURCE_TABLE)))
        fields = Counter()
        changed = 0
        for key in expected.keys() & targets.keys():
            diff = [name for name, value in expected[key].items() if getattr(targets[key], name) != value]
            fields.update(diff)
            changed += bool(diff)
        missing = len(expected.keys() - targets.keys())
        extra = len(targets.keys() - expected.keys())
        invalid = len(rows) - len(expected)
        issue_diff = len(recorded.symmetric_difference(issues))
        batch_diff = batch.rows_seen != len(rows) or batch.rows_imported != len(targets)
        await db.rollback()
    return {
        "mode": "read_only_reconciliation", "source_table": SOURCE_TABLE, "migration_batch_id": str(batch_id),
        "source_checksum_sha256": checksum, "source_rows_seen": len(rows), "invalid_rows": invalid,
        "events_matched": len(expected) - missing, "missing_events": missing, "extra_events": extra,
        "rows_with_field_mismatch": changed, "mismatch_field_counts": dict(fields),
        "exception_counts": dict(Counter(reason for _, reason in issues)), "issue_mismatches": issue_diff,
        "batch_count_mismatch": batch_diff, "personal_data_in_report": False,
        "match_status": "mismatch_or_unresolved" if any((changed, missing, extra, invalid, issue_diff, batch_diff)) else "match",
    }


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--account-map", type=Path)
    parser.add_argument("--batch-id", required=True, type=UUID)
    args = parser.parse_args()
    try:
        result = await reconcile(args.source, args.batch_id, args.account_map)
    except RuntimeError as exc:
        print(json.dumps({"status": "aborted", "reason": str(exc)}), file=sys.stderr)
        raise SystemExit(2) from None
    except Exception:
        print(json.dumps({"status": "aborted", "reason": "database_or_internal_error_details_suppressed"}), file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(result, sort_keys=True))
    if result["match_status"] != "match":
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
