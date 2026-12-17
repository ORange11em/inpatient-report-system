"""Phase 2 checks against a new PostgreSQL cluster and synthetic CSV exports."""
import argparse
import asyncio
import csv
import hashlib
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

import asyncpg
from sqlalchemy import func, select

from app.cli.import_legacy import load_account_map, perform as import_daily
from app.cli.import_legacy_accounts import perform as import_accounts
from app.cli.import_legacy_confirmations import run as import_confirmations
from app.cli.import_legacy_supplements import (
    SPLIT_FIELDS, composite_target_uuid, perform_table, supplement_business_key_hash,
)
from app.cli.reconcile_legacy import reconcile
from app.cli.reconcile_legacy_supplements import reconcile_table
from app.db import get_session_factory
from app.models import (
    Announcement, DailyEntry, LegacyConfirmationRecord, LegacyImportIssue, PressureDaily,
    ReadmissionMonthly, ShiftType, SpecialtyCount, User, UserGlobalRole, UserWardRole,
)
from app.schemas import AnnouncementInput, COUNTER_FIELDS, ReadmissionUpdate
from tests.run_legacy_confirmation_rehearsal import seed

BACKEND = Path(__file__).resolve().parents[1]
ACTOR = "phase5_admin"


def csv_source(work, name, rows):
    path = work / (name + ".csv")
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


async def create_databases(admin_url):
    con = await asyncpg.connect(admin_url)
    try:
        await con.execute("CREATE DATABASE rea_fresh")
        await con.execute("CREATE DATABASE rea_upgrade")
    finally:
        await con.close()


async def seed_0008(url, work, actor_id, ward_id):
    """Create 0008-era values before either provenance column exists."""
    con = await asyncpg.connect(url)
    try:
        old_news = uuid4()
        await con.execute(
            "INSERT INTO announcements(id,title,body,published,version) VALUES($1,$2,'synthetic',false,1)",
            old_news, "ท" * 240,
        )
        batch_id = uuid4()
        source = csv_source(work, "pre_0009_readmit", [
            dict(ward="10", month1="2027-12", idate="2027-12-14", readmit_amount="1", discharge_amount="20"),
        ])
        await con.execute(
            "INSERT INTO migration_batches(id,source_system,source_checksum,state,created_by)"
            " VALUES($1,'legacy_inpatient',$2,'completed',$3)",
            batch_id, hashlib.sha256(source.read_bytes()).hexdigest(), actor_id,
        )
        await con.execute(
            "INSERT INTO readmission_monthly(ward_id,reporting_month,readmit_count,discharge_count,updated_by,updated_at)"
            " VALUES($1,DATE '2027-12-01',1,20,$2,TIMESTAMPTZ '2027-12-14 00:00+00')",
            ward_id, actor_id,
        )
        await con.execute(
            "INSERT INTO legacy_key_map(id,source_system,source_table,source_key_hash,target_table,target_id,migration_batch_id)"
            " VALUES($1,'legacy_inpatient','readmit',$2,'readmission_monthly',$3,$4)",
            uuid4(), supplement_business_key_hash("readmit", "10", "2027-12-01"),
            composite_target_uuid("readmission_monthly", ward_id, date(2027, 12, 1)), batch_id,
        )
    finally:
        await con.close()
    return old_news, source, batch_id


async def assert_constraints(factory, entry_id, ward_id, actor_id):
    from sqlalchemy.exc import IntegrityError

    for item, sqlstate in [
        (SpecialtyCount(entry_id=uuid4(), specialty_code="med", category_code="n", count_value=0), "23503"),
        (SpecialtyCount(entry_id=entry_id, specialty_code="med", category_code="n", count_value=0), "23505"),
        (SpecialtyCount(entry_id=entry_id, specialty_code="med", category_code="z", count_value=0), "23514"),
        (PressureDaily(ward_id=ward_id, service_date=date(2028, 3, 3), updated_by=actor_id,
                       stage2_4_cases=-1, at_risk_patient_days=0), "23514"),
        (ReadmissionMonthly(ward_id=ward_id, reporting_month=date(2028, 3, 2), updated_by=actor_id,
                            readmit_count=0, discharge_count=0), "23514"),
    ]:
        async with factory() as db:
            db.add(item)
            try:
                await db.flush()
            except IntegrityError as exc:
                assert exc.orig.sqlstate == sqlstate
            else:
                raise AssertionError(f"Expected PostgreSQL constraint {sqlstate}")


async def check_account_mapping(factory, work, ward_id):
    source = csv_source(work, "phase2_accounts", [
        dict(id="12", user_login="legacy_author", user_name="ผู้บันทึกสมมติ", ward="10"),
        dict(id="13", user_login="legacy_supervisor", user_name="ผู้ดูแลสมมติ", ward="00"),
        dict(id="14", user_login="legacy_unknown_ward", user_name="", ward="9999"),
    ])
    account_map = work / "account_map.csv"
    dry = await import_accounts(source, False, None)
    assert (dry["rows_would_import"], dry["rows_failed"]) == (2, 1)
    async with factory() as db:
        assert await db.scalar(select(func.count()).select_from(User)) == 1
    applied = await import_accounts(source, True, ACTOR, account_map)
    assert (applied["rows_imported"], applied["rows_failed"], applied["account_map_entries"]) == (2, 1, 4)
    assert load_account_map(account_map)["12"] == "legacy_author"
    repeat = await import_accounts(source, True, ACTOR)
    assert (repeat["rows_imported"], repeat["rows_skipped"], repeat["rows_failed"]) == (0, 2, 1)
    async with factory() as db:
        author = await db.scalar(select(User).where(User.username_normalized == "legacy_author"))
        supervisor = await db.scalar(select(User).where(User.username_normalized == "legacy_supervisor"))
        assert author.full_name == "ผู้บันทึกสมมติ"
        assert await db.get(UserWardRole, (author.id, ward_id, "ward_recorder"))
        assert await db.get(UserGlobalRole, (supervisor.id, "system_admin"))
        return account_map, author.id


async def check_mapping(work, actor_id, ward_id, pre_0009):
    from app.api import save_counts

    factory = get_session_factory()
    old_news, old_readmit_csv, old_batch = pre_0009
    old_verification = await reconcile_table("readmit", old_readmit_csv, old_batch)
    assert old_verification["match_status"] == "match"
    assert old_verification["legacy_idate_fallback_matches"] == 1
    async with factory() as db:
        assert (await db.get(Announcement, old_news)).title == "ท" * 240
        old = await db.get(ReadmissionMonthly, (ward_id, date(2027, 12, 1)))
        assert (old.readmit_count, old.discharge_count, old.legacy_service_date) == (1, 20, None)

    account_map, author_id = await check_account_mapping(factory, work, ward_id)
    counts = {field: n for n, field in enumerate(COUNTER_FIELDS)}
    counts["em_aid"] = 2147483647
    leap = date(2028, 2, 29)
    row = dict(ward="10", idate=leap.isoformat(), wage_type_id="3", amount_bed="", i_status="1",
               last_date="2028-03-01 08:15:00", user_update="12", **counts)
    daily_csv = csv_source(work, "phase2_daily", [row])
    assert (await import_daily(daily_csv, False, None, account_map))["rows_would_import"] == 1
    daily = await import_daily(daily_csv, True, ACTOR, account_map)
    assert daily["rows_imported"] == 1
    assert (await reconcile(daily_csv, UUID(daily["migration_batch_id"])))["match_status"] == "match"
    repeat = await import_daily(daily_csv, True, ACTOR, account_map)
    assert (repeat["rows_imported"], repeat["rows_skipped"]) == (0, 1)
    invalid_csv = csv_source(work, "invalid_daily", [
        dict(row, idate="2028-02-27", nb_move=""), dict(row, idate="2028-02-30"),
        dict(row, idate="2028-02-26", amount_bed="0"), dict(row, idate="2028-02-25", ward="9999"),
        dict(row, idate="2028-02-24", wage_type_id="98"),
        dict(row, idate="2028-02-23"), dict(row, idate="2028-02-23", pt_on="100"),
    ])
    bad = await import_daily(invalid_csv, False, None)
    assert bad["rows_would_import"] == 0
    assert bad["error_reasons"] == {
        "blank_count_field": 1, "invalid_calendar_date": 1, "invalid_amount_bed": 1,
        "ward_mapping_missing_or_inactive": 1, "shift_mapping_missing_or_inactive": 1,
        "duplicate_source_business_key": 2,
    }

    async with factory() as db:
        entry = await db.scalar(select(DailyEntry).where(DailyEntry.service_date == leap))
        shift = await db.get(ShiftType, entry.shift_type_id)
        assert shift.legacy_shift_id == 3 and shift.id != 3
        assert entry.ward_id == ward_id and entry.status == "confirmed" and entry.amount_bed is None
        assert {field: getattr(entry, field) for field in COUNTER_FIELDS} == counts
        assert entry.legacy_updated_at == datetime(2028, 3, 1, 1, 15, tzinfo=timezone.utc)
        assert entry.updated_by == author_id
        entry.updated_at = datetime(2028, 3, 2, tzinfo=timezone.utc)
        entry_id = entry.id
        await db.commit()
    async with factory() as db:
        entry = await db.get(DailyEntry, entry_id)
        assert entry.legacy_updated_at == datetime(2028, 3, 1, 1, 15, tzinfo=timezone.utc)

    event = dict(ward="10", idate=leap.isoformat(), wage_type_id="3",
                 cdate="2028-02-29 08:15:00", cuser="legacy_author")
    history = csv_source(work, "phase2_history", [
        event, dict(event, cdate=" " + event["cdate"] + " "),
        dict(event, cdate="", cuser="unmapped"), dict(event, idate="2028-03-01", cuser=""),
        dict(event, cdate="invalid", cuser=""), dict(event, ward="9999"),
    ])
    dry_history = await import_confirmations(history, account_map, False, None)
    assert dry_history["counts"]["rows_would_import"] == 4
    assert dry_history["exception_counts"]["invalid_confirmation_timestamp"] == 1
    assert dry_history["exception_counts"]["ward_mapping_missing"] == 1
    applied = await import_confirmations(history, account_map, True, ACTOR)
    assert (applied["counts"]["rows_imported"], applied["counts"]["rows_failed"]) == (4, 2)
    repeat_history = await import_confirmations(history, account_map, True, ACTOR)
    assert (repeat_history["counts"]["rows_imported"], repeat_history["counts"]["rows_skipped"]) == (0, 4)
    async with factory() as db:
        events = (await db.scalars(select(LegacyConfirmationRecord))).all()
        linked = [event for event in events if event.entry_id == entry_id]
        assert len(linked) == 3
        assert {event.confirmed_at for event in linked} == {None, datetime(2028, 2, 29, 1, 15, tzinfo=timezone.utc)}
        assert sum(event.actor_id == author_id for event in linked) == 2
        assert sum(event.entry_id is None for event in events) == 1
        assert (await db.get(DailyEntry, entry_id)).status == "confirmed"

    specialty = {field: str(i) for i, field in enumerate(SPLIT_FIELDS)}
    report_month = leap.replace(day=1)
    files = {
        "data_split_patient": csv_source(work, "phase2_specialties", [dict(ward="10", idate=leap.isoformat(), **specialty)]),
        "pressure": csv_source(work, "phase2_pressure", [dict(ward="10", idate=leap.isoformat(), do_pressure="0", risk_pressure="0")]),
        "readmit": csv_source(work, "phase2_readmit", [dict(ward="10", month1="2028-02", idate=leap.isoformat(), readmit_amount="0", discharge_amount="40")]),
        "tb_news": csv_source(work, "phase2_news", [dict(id="1", title_news="ท" * 255, detail_news="ข้อมูลสมมติ",
                                                       status_news="1", date_news=leap.isoformat(), time_news="08:15:00", user_update="12")]),
    }
    for name, path in files.items():
        mapping = account_map if name == "tb_news" else None
        assert (await perform_table(name, path, False, None, mapping))["rows_would_import"] == 1
        result = await perform_table(name, path, True, ACTOR, mapping)
        assert result["rows_imported"] == 1
        report = await reconcile_table(name, path, UUID(result["migration_batch_id"]), mapping)
        assert report["match_status"] == "match", (name, report["mismatch_field_counts"])
        repeat = await perform_table(name, path, True, ACTOR, mapping)
        assert (repeat["rows_imported"], repeat["rows_skipped"]) == (0, 1)
        if name == "readmit":
            readmit_batch = UUID(result["migration_batch_id"])
            assert report["legacy_idate_fallback_matches"] == 0

    assert len(AnnouncementInput(title="ท" * 255, body="ข้อมูลสมมติ").title) == 255
    async with factory() as db:
        actual = (await db.scalars(select(SpecialtyCount).where(SpecialtyCount.entry_id == entry_id))).all()
        assert {f"{item.specialty_code}_{item.category_code}": str(item.count_value) for item in actual} == specialty
        pressure = await db.get(PressureDaily, (ward_id, leap))
        assert (pressure.stage2_4_cases, pressure.at_risk_patient_days) == (0, 0)
        assert await db.get(PressureDaily, (ward_id, date(2028, 2, 28))) is None
        assert await db.scalar(select(func.count()).select_from(Announcement)) == 2
        await save_counts(db, ReadmissionMonthly, dict(ward_id=ward_id, reporting_month=report_month),
                          ReadmissionUpdate(readmit_count=0, discharge_count=41), actor_id)
        await db.commit()
    row_check = await reconcile_table("readmit", files["readmit"], readmit_batch)
    assert row_check["mismatch_field_counts"] == {"discharge_count": 1}
    assert row_check["target_field_totals_for_matched_rows"]["provenance_idate_rows"] == 1
    async with factory() as db:
        updated = await db.get(ReadmissionMonthly, (ward_id, report_month))
        assert updated.legacy_service_date == leap and updated.discharge_count == 41

    no_afternoon = csv_source(work, "orphan_specialty", [dict(ward="10", idate="2028-02-28", **specialty)])
    assert (await perform_table("data_split_patient", no_afternoon, True, ACTOR))["rows_failed"] == 1
    dropped = await perform_table("pressure", csv_source(work, "null_pressure", [
        dict(ward="10", idate="2028-02-28", do_pressure="NULL", risk_pressure="0"),
    ]), True, ACTOR)
    assert dropped["error_reasons"] == {"blank_pressure_field": 1}
    async with factory() as db:
        assert await db.get(PressureDaily, (ward_id, date(2028, 2, 28))) is None
        assert await db.scalar(select(func.count()).select_from(LegacyImportIssue)) >= 5
    await assert_constraints(factory, entry_id, ward_id, actor_id)
    await factory.kw["bind"].dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", type=Path, required=True)
    args = parser.parse_args()
    bin_dir = args.pg_bin.resolve()
    extension = ".exe" if os.name == "nt" else ""
    initdb, pg_ctl = [bin_dir / (name + extension) for name in ("initdb", "pg_ctl")]
    with tempfile.TemporaryDirectory(prefix="inpatient-phase2-") as temp:
        work = Path(temp)
        port = free_port()
        token = secrets.token_urlsafe(24)
        base = f"postgresql://rea_qa:{token}@127.0.0.1:{port}/"
        pw = work / "pw"
        pw.write_text(token, encoding="utf-8")
        pw.chmod(0o600)
        env = {**os.environ, "APP_ENV": "test", "DATABASE_SSL_REQUIRED": "false"}
        env.pop("DB_SSL_CA_FILE", None)
        log_path = work / "private.log"
        with log_path.open("w+", encoding="utf-8") as log:
            def call(*command, expected=0):
                result = subprocess.run(command, cwd=BACKEND, env=env, stdout=log, stderr=log)
                if (result.returncode == 0) != (expected == 0):
                    raise AssertionError(f"Unexpected subprocess status from {Path(command[0]).name}: {result.returncode}")

            def alembic(*command, expected=0):
                call(sys.executable, "-m", "alembic", *command, expected=expected)

            data = work / "data"
            call(initdb, "-D", data, "-U", "rea_qa", "--pwfile", pw, "--auth=scram-sha-256", "--encoding=UTF8", "--locale=C")
            call(pg_ctl, "-D", data, "-l", work / "postgres.log", "-o", f'-h 127.0.0.1 -p {port} -k "{work}"', "-w", "start")
            try:
                asyncio.run(create_databases(base + "postgres"))
                env["DATABASE_URL"] = base + "rea_fresh"
                alembic("upgrade", "head")
                alembic("heads")
                alembic("history")
                alembic("current")
                alembic("check")
                print("PASS fresh PostgreSQL upgrade, single head and Alembic metadata check", flush=True)

                url = base + "rea_upgrade"
                env["DATABASE_URL"] = url
                alembic("upgrade", "head")
                alembic("downgrade", "0008_user_and_ward_names")
                actor_id, ward_id = map(UUID, asyncio.run(seed(url)))
                existing = asyncio.run(seed_0008(url, work, actor_id, ward_id))
                alembic("upgrade", "head")
                alembic("check")
                os.environ.update(DATABASE_URL=url, APP_ENV="test", DATABASE_SSL_REQUIRED="false")
                os.environ.pop("DB_SSL_CA_FILE", None)

                async def prepare_and_check():
                    async with get_session_factory()() as db:
                        shift = await db.scalar(select(ShiftType).where(ShiftType.legacy_shift_id == 3))
                        shift.id = 73
                        await db.commit()
                    await check_mapping(work, actor_id, ward_id, existing)

                asyncio.run(prepare_and_check())
                print("PASS 0008 records, account mapping, 28 counters, 26 specialties, reconciliation and PostgreSQL constraints", flush=True)
                alembic("downgrade", "0008_user_and_ward_names", expected=1)
                log.flush()
                assert "Downgrade would lose legacy source dates or long titles" in log_path.read_text(encoding="utf-8")
                alembic("current")
                alembic("check")
                print("PASS reversible empty upgrade and guarded downgrade with preserved data", flush=True)
            finally:
                call(pg_ctl, "-D", data, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    main()
