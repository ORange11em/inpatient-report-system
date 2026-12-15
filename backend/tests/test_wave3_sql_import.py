"""Automated tests for Wave 3 — Web SQL Import & Staging (Parser, API, RBAC, Staging DB, Commit, Cancel)."""
from __future__ import annotations

import asyncio
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from uuid import uuid4

import httpx
from sqlalchemy import delete, func, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api import api_app  # noqa: E402
from app.db import get_session_factory  # noqa: E402
from app.models import (  # noqa: E402
    Announcement,
    AuthSession,
    DailyEntry,
    LegacyKeyMap,
    MigrationBatch,
    PressureDaily,
    ReadmissionMonthly,
    ShiftType,
    SpecialtyCount,
    SqlImportBatch,
    SqlImportStagingRow,
    User,
    UserGlobalRole,
    UserWardRole,
    Ward,
)
from app.security import hash_password, normalize_username  # noqa: E402
from app.sql_import_parser import SqlParseError, parse_sql_dump  # noqa: E402
from app.sql_import_service import classify_import_exception  # noqa: E402
from sqlalchemy.exc import OperationalError, ProgrammingError  # noqa: E402


async def _wait_for_batch_ready(client: httpx.AsyncClient, batch_id: str, timeout_s: float = 60.0) -> dict:
    deadline = asyncio.get_running_loop().time() + timeout_s
    last = None
    while asyncio.get_running_loop().time() < deadline:
        resp = await client.get(f"/api/v1/admin/import/batches/{batch_id}/status")
        assert resp.status_code == 200, resp.text
        last = resp.json()
        if last["status"] not in ("queued", "processing"):
            full = await client.get(f"/api/v1/admin/import/batches/{batch_id}")
            assert full.status_code == 200
            return full.json()
        await asyncio.sleep(0.08)
    raise AssertionError(f"Batch {batch_id} did not finish within {timeout_s}s; last={last}")


class SqlDumpParserUnitTests(unittest.TestCase):
    def test_parses_legacy_tables_and_strips_credentials_without_executing(self):
        sql = """
        -- Simulated legacy MySQL dump (synthetic test data only)
        DROP TABLE IF EXISTS `wards`;
        DELETE FROM `users`;
        CREATE TABLE `data_all` (ward varchar(4));

        INSERT INTO `account` (`id`, `user_login`, `pass_login`, `user_name`, `ward`) VALUES
        (1, 'legacy_admin', 'SUPER_SECRET_PASSWORD', 'ผู้ดูแลระบบเก่า', '00');

        INSERT INTO `data_all` VALUES
        ('10','2025-11-01',1,12,0,2,0,0,0,1,0,0,0,0,0,0,0,0,0,1,0,0,1,2,5,5,24,1,2,0,1,1,1,'2025-11-01 08:00:00','legacy_admin');

        INSERT IGNORE INTO `pressure` (`ward`, `idate`, `do_pressure`, `risk_pressure`) VALUES
        ('10', '2025-11-01', 1, 14);
        """
        parsed = parse_sql_dump(sql.encode("utf-8"))
        self.assertEqual(len(parsed.rows), 2)
        self.assertEqual(parsed.rows[0].source_table, "data_all")
        self.assertEqual(parsed.rows[0].data["ward"], "10")
        self.assertEqual(parsed.rows[0].data["pt_on"], "12")
        self.assertEqual(parsed.rows[0].data["amount_bed"], "24")
        self.assertNotIn("pass_login", parsed.rows[0].data)
        self.assertEqual(parsed.rows[1].source_table, "pressure")
        self.assertIn("account", parsed.ignored_tables)
        self.assertEqual(parsed.ignored_tables["account"]["rows"], 1)
        self.assertGreaterEqual(parsed.skipped_statements, 3)

    def test_supports_cp874_thai_encoding(self):
        sql = "INSERT INTO `tb_news` (`id`,`title_news`,`detail_news`,`status_news`,`date_news`,`time_news`,`user_update`) VALUES (101,'ประกาศทดสอบ','รายละเอียดภาษาไทย','1','2025-11-01','09:30:00','admin');"
        parsed = parse_sql_dump(sql.encode("cp874"))
        self.assertEqual(len(parsed.rows), 1)
        self.assertEqual(parsed.rows[0].data["title_news"], "ประกาศทดสอบ")
        self.assertEqual(parsed.encoding_detected, "cp874")

    def test_rejects_empty_and_binary_files(self):
        with self.assertRaises(SqlParseError) as empty_ctx:
            parse_sql_dump(b"")
        self.assertEqual(empty_ctx.exception.code, "empty_sql_file")

        with self.assertRaises(SqlParseError) as bin_ctx:
            parse_sql_dump(b"INSERT INTO data_all VALUES ('10'\x00);")
        self.assertEqual(bin_ctx.exception.code, "invalid_binary_file")

    def test_error_classification_produces_safe_thai_messages_and_ref_ids(self):
        status_t, code_t, msg_t, ref_t = classify_import_exception(
            ProgrammingError("SELECT * FROM sql_import_batches", {}, Exception('relation "sql_import_batches" does not exist')),
        )
        self.assertEqual(status_t, 503)
        self.assertEqual(code_t, "staging_tables_missing")
        self.assertIn("ตารางพักข้อมูล", msg_t)
        self.assertTrue(ref_t.startswith("IMP-"))

        status_c, code_c, msg_c, ref_c = classify_import_exception(
            OperationalError("SELECT 1", {}, Exception("connection refused postgresql://secret@127.0.0.1")),
        )
        self.assertEqual(status_c, 503)
        self.assertEqual(code_c, "database_connection_failed")
        self.assertNotIn("secret", msg_c)
        self.assertTrue(ref_c.startswith("IMP-"))

        status_m, code_m, msg_m, _ = classify_import_exception(MemoryError())
        self.assertEqual(status_m, 507)
        self.assertEqual(code_m, "out_of_memory")
        self.assertIn("หน่วยความจำ", msg_m)

        status_to, code_to, msg_to, _ = classify_import_exception(TimeoutError())
        self.assertEqual(status_to, 504)
        self.assertEqual(code_to, "processing_timeout")
        self.assertIn("เกินเวลา", msg_to)


class Wave3ImportApiIntegrationTests(unittest.TestCase):
    """End-to-end tests against a real local PostgreSQL database."""

    def test_full_wave3_staging_workflow_and_rbac(self):
        if not os.environ.get("DATABASE_URL"):
            self.skipTest("DATABASE_URL is required for PostgreSQL integration test")
        asyncio.run(self._run_full_workflow())

    async def _run_full_workflow(self):
        factory = get_session_factory()
        suffix = uuid4().hex[:8]
        admin_username = f"imp_admin_{suffix}"
        nurse_username = f"imp_nurse_{suffix}"
        password = f"Wave3!Test{suffix}"

        # Seed test admin, non-admin ward_recorder, and one existing entry for duplicate comparison
        async with factory() as db:
            ward10 = await db.scalar(select(Ward).where(Ward.legacy_code == "10"))
            shift1 = await db.scalar(select(ShiftType).where(ShiftType.legacy_shift_id == 1))
            shift3 = await db.scalar(select(ShiftType).where(ShiftType.legacy_shift_id == 3))
            self.assertIsNotNone(ward10, "Seeded ward legacy_code=10 is required")
            self.assertIsNotNone(shift1, "Seeded shift legacy_shift_id=1 is required")
            self.assertIsNotNone(shift3, "Seeded shift legacy_shift_id=3 is required")

            admin_user = User(
                username=admin_username,
                username_normalized=normalize_username(admin_username),
                full_name="ผู้ดูแลทดสอบ Wave 3",
                password_hash=hash_password(password),
                is_active=True,
            )
            nurse_user = User(
                username=nurse_username,
                username_normalized=normalize_username(nurse_username),
                full_name="พยาบาลทดสอบ Wave 3",
                password_hash=hash_password(password),
                is_active=True,
            )
            db.add_all([admin_user, nurse_user])
            await db.flush()
            db.add(UserGlobalRole(user_id=admin_user.id, role_code="system_admin"))
            db.add(UserWardRole(user_id=nurse_user.id, ward_id=ward10.id, role_code="ward_recorder"))

            # Existing entry on 2024-02-10 night shift to trigger existing_in_db duplicate detection
            existing_date = date(2024, 2, 10)
            await db.execute(
                delete(DailyEntry).where(
                    DailyEntry.ward_id == ward10.id,
                    DailyEntry.service_date.in_([existing_date, date(2024, 2, 11), date(2024, 2, 12)]),
                )
            )
            await db.execute(
                delete(PressureDaily).where(
                    PressureDaily.ward_id == ward10.id,
                    PressureDaily.service_date == date(2024, 2, 11),
                )
            )
            await db.execute(
                delete(ReadmissionMonthly).where(
                    ReadmissionMonthly.ward_id == ward10.id,
                    ReadmissionMonthly.reporting_month == date(2024, 2, 1),
                )
            )
            await db.execute(
                delete(LegacyKeyMap).where(LegacyKeyMap.source_table.in_(["data_all", "data_split_patient", "pressure", "readmit", "tb_news"]))
            )
            existing_entry = DailyEntry(
                ward_id=ward10.id,
                service_date=existing_date,
                shift_type_id=shift1.id,
                status="confirmed",
                version=1,
                amount_bed=24,
                pt_on=10,
                pt_in=2,
                pt_move=0,
                pt_home=1,
                pt_move_b=0,
                pt_send=0,
                pt_dead=0,
                pt_non_voluntary=0,
                pt_ad=0,
                nb_on=0,
                nb_in=0,
                nb_move=0,
                nb_home=0,
                nb_move_b=0,
                nb_send=0,
                nb_dead=0,
                nb_non_voluntary=0,
                nb_ad=0,
                patient_type1=3,
                patient_type2=4,
                patient_type3=2,
                patient_type4=1,
                patient_type5=1,
                em_hn=1,
                em_rn=2,
                em_tn=0,
                em_pn=1,
                em_aid=1,
                created_by=admin_user.id,
                updated_by=admin_user.id,
            )
            db.add(existing_entry)
            await db.commit()

        created_batch_ids: list[str] = []
        created_migration_ids: list[str] = []
        try:
            transport = httpx.ASGITransport(app=api_app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                # 1. Verify non-admin gets 403 system_admin_required
                login_nurse = await client.post("/api/v1/auth/login", json={"username": nurse_username, "password": password})
                self.assertEqual(login_nurse.status_code, 200)
                nurse_csrf = login_nurse.headers["X-CSRF-Token"]
                denied_list = await client.get("/api/v1/admin/import/batches")
                self.assertEqual(denied_list.status_code, 403)
                self.assertEqual(denied_list.json()["detail"], "system_admin_required")
                denied_upload = await client.post(
                    "/api/v1/admin/import/upload",
                    headers={"X-CSRF-Token": nurse_csrf},
                    files={"file": ("test.sql", b"INSERT INTO pressure VALUES ('10','2024-02-11',0,10);", "application/sql")},
                )
                self.assertEqual(denied_upload.status_code, 403)

                # 2. Login as system_admin
                login_admin = await client.post("/api/v1/auth/login", json={"username": admin_username, "password": password})
                self.assertEqual(login_admin.status_code, 200)
                csrf = login_admin.headers["X-CSRF-Token"]

                # Verify CSRF is enforced
                no_csrf = await client.post(
                    "/api/v1/admin/import/upload",
                    files={"file": ("test.sql", b"INSERT INTO pressure VALUES ('10','2024-02-11',0,10);", "application/sql")},
                )
                self.assertEqual(no_csrf.status_code, 403)

                # 3. Upload rich synthetic .sql file with valid, error, duplicate_in_db, duplicate_in_file, and ignored account table
                sql_payload = f"""
                DROP TABLE IF EXISTS `daily_entries`;
                INSERT INTO `account` (`id`,`user_login`,`pass_login`,`user_name`,`ward`) VALUES (9,'u1','SECRET123','Old User','10');

                -- Row 1: Valid afternoon entry on 2024-02-11
                INSERT INTO `data_all` VALUES
                ('10','2024-02-11',3,11,0,3,0,0,0,2,0,0,0,0,0,0,0,0,0,1,0,1,2,3,4,2,24,1,3,0,1,1,1,'2024-02-11 23:30:00','u1'),
                -- Row 2: Duplicate with existing DB row (2024-02-10 shift 1) with different pt_on=15 vs 10
                ('10','2024-02-10',1,15,0,2,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,1,1,2,4,3,24,1,2,0,1,1,1,'2024-02-10 08:00:00','u1'),
                -- Row 3: Error row (Buddhist year 2567 and unknown ward 999)
                ('999','2567-02-12',2,8,0,1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,1,2,3,2,24,1,2,0,1,1,0,'2024-02-12 16:00:00','u1'),
                -- Row 4: Error row (negative counter & amount_bed=0)
                ('10','2024-02-12',1,-5,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,2,0,1,1,0,'2024-02-12 08:00:00','u1');

                -- Row 5: Valid split_patient referencing staged afternoon entry Row 1
                INSERT INTO `data_split_patient` VALUES
                ('10','2024-02-11',0,0,0,0,10,0,0,0,0,0,0,0,0,0,0,0,0,2,0,0,0,0,0,0,0,0);

                -- Row 6: Valid pressure
                INSERT INTO `pressure` (`ward`,`idate`,`do_pressure`,`risk_pressure`) VALUES ('10','2024-02-11',1,12);

                -- Row 7: Duplicate in-file pressure
                INSERT INTO `pressure` (`ward`,`idate`,`do_pressure`,`risk_pressure`) VALUES ('10','2024-02-11',2,15);

                -- Row 8: Valid readmit
                INSERT INTO `readmit` (`ward`,`month1`,`idate`,`readmit_amount`,`discharge_amount`) VALUES ('10','2024-02','2024-02-28',2,45);

                -- Row 9: Valid announcement
                INSERT INTO `tb_news` (`id`,`title_news`,`detail_news`,`status_news`,`date_news`,`time_news`,`user_update`) VALUES
                (9001,'ข่าวทดสอบนำเข้า {suffix}','เนื้อหาข่าวทดสอบ Wave 3','1','2024-02-11','10:00:00','u1');
                """
                upload_resp = await client.post(
                    "/api/v1/admin/import/upload",
                    headers={"X-CSRF-Token": csrf},
                    files={"file": (f"legacy_sample_{suffix}.sql", sql_payload.encode("utf-8"), "application/sql")},
                )
                self.assertEqual(upload_resp.status_code, 202, upload_resp.text)
                batch_id = upload_resp.json()["id"]
                created_batch_ids.append(batch_id)

                # Poll real progress until background job reaches validated
                batch = await _wait_for_batch_ready(client, batch_id)
                self.assertEqual(batch["status"], "validated")
                self.assertEqual(batch["progress_percent"], 100)
                self.assertEqual(batch["progress_stage"], "completed")

                self.assertEqual(batch["total_rows"], 9)
                self.assertEqual(batch["valid_rows"], 5)       # rows 1, 5, 6, 8, 9
                self.assertEqual(batch["error_rows"], 2)       # rows 3, 4
                self.assertEqual(batch["duplicate_rows"], 2)   # rows 2, 7
                self.assertEqual(batch["skipped_rows"], 0)
                self.assertEqual(batch["imported_rows"], 0)
                self.assertIn("account", batch["ignored_tables"]["tables"])

                # 4. List rows & test duplicate comparison
                rows_resp = await client.get(f"/api/v1/admin/import/batches/{batch_id}/rows?page_size=50")
                self.assertEqual(rows_resp.status_code, 200)
                rows_by_index = {item["row_index"]: item for item in rows_resp.json()["items"]}
                self.assertEqual(rows_by_index[2]["status"], "duplicate")
                self.assertEqual(rows_by_index[3]["status"], "error")
                self.assertEqual(rows_by_index[4]["status"], "error")
                self.assertEqual(rows_by_index[7]["status"], "duplicate")

                cmp_resp = await client.get(
                    f"/api/v1/admin/import/batches/{batch_id}/rows/{rows_by_index[2]['id']}/compare"
                )
                self.assertEqual(cmp_resp.status_code, 200)
                cmp_data = cmp_resp.json()
                self.assertEqual(cmp_data["conflict_type"], "existing_in_db")
                pt_on_field = next(f for f in cmp_data["fields"] if f["field"] == "pt_on")
                self.assertEqual(pt_on_field["staged_value"], "15")
                self.assertEqual(pt_on_field["existing_value"], "10")
                self.assertTrue(pt_on_field["is_different"])

                # 5. Inline edit Row 3 (fix ward 999 -> 10, date 2567-02-12 -> 2024-02-12)
                fixed_data = dict(rows_by_index[3]["edited_data"])
                fixed_data["ward"] = "10"
                fixed_data["idate"] = "2024-02-12"
                edit_resp = await client.patch(
                    f"/api/v1/admin/import/batches/{batch_id}/rows/{rows_by_index[3]['id']}",
                    headers={"X-CSRF-Token": csrf},
                    json={"edited_data": fixed_data},
                )
                self.assertEqual(edit_resp.status_code, 200, edit_resp.text)
                self.assertEqual(edit_resp.json()["row"]["status"], "valid")
                self.assertTrue(edit_resp.json()["row"]["is_edited"])
                self.assertEqual(edit_resp.json()["batch"]["valid_rows"], 6)
                self.assertEqual(edit_resp.json()["batch"]["error_rows"], 1)

                # 6. Skip selected duplicate row (Row 7)
                skip_sel = await client.post(
                    f"/api/v1/admin/import/batches/{batch_id}/rows/skip",
                    headers={"X-CSRF-Token": csrf},
                    json={"row_ids": [rows_by_index[7]["id"]]},
                )
                self.assertEqual(skip_sel.status_code, 200)
                self.assertEqual(skip_sel.json()["affected_rows"], 1)
                self.assertEqual(skip_sel.json()["batch"]["skipped_rows"], 1)

                # 7. Skip all remaining errors (Row 4)
                skip_errs = await client.post(
                    f"/api/v1/admin/import/batches/{batch_id}/rows/skip-errors",
                    headers={"X-CSRF-Token": csrf},
                )
                self.assertEqual(skip_errs.status_code, 200)
                self.assertEqual(skip_errs.json()["affected_rows"], 1)
                self.assertEqual(skip_errs.json()["batch"]["error_rows"], 0)
                self.assertEqual(skip_errs.json()["batch"]["skipped_rows"], 2)

                # 8. Restore skipped Row 4 and verify it re-validates back to 'error'
                restore_one = await client.post(
                    f"/api/v1/admin/import/batches/{batch_id}/rows/restore",
                    headers={"X-CSRF-Token": csrf},
                    json={"row_ids": [rows_by_index[4]["id"]], "restore_all": False},
                )
                self.assertEqual(restore_one.status_code, 200)
                self.assertEqual(restore_one.json()["affected_rows"], 1)
                self.assertEqual(restore_one.json()["batch"]["error_rows"], 1)
                self.assertEqual(restore_one.json()["batch"]["skipped_rows"], 1)

                # 9. Re-validate button endpoint
                reval = await client.post(
                    f"/api/v1/admin/import/batches/{batch_id}/validate",
                    headers={"X-CSRF-Token": csrf},
                )
                self.assertEqual(reval.status_code, 200)
                self.assertEqual(reval.json()["valid_rows"], 6)

                # 10. Download CSV error report
                csv_resp = await client.get(f"/api/v1/admin/import/batches/{batch_id}/errors/download")
                self.assertEqual(csv_resp.status_code, 200)
                self.assertIn("text/csv", csv_resp.headers["content-type"])
                csv_text = csv_resp.content.decode("utf-8-sig")
                self.assertIn("invalid_amount_bed", csv_text)
                self.assertNotIn("SECRET123", csv_text)

                # 11. Commit valid rows only
                commit_resp = await client.post(
                    f"/api/v1/admin/import/batches/{batch_id}/commit",
                    headers={"X-CSRF-Token": csrf},
                )
                self.assertEqual(commit_resp.status_code, 200, commit_resp.text)
                commit_data = commit_resp.json()
                created_migration_ids.append(commit_data["migration_batch_id"])
                self.assertEqual(commit_data["imported_count"], 6)
                self.assertEqual(commit_data["batch"]["imported_rows"], 6)
                self.assertEqual(commit_data["batch"]["valid_rows"], 0)
                self.assertEqual(commit_data["batch"]["status"], "completed_with_issues")

                # Verify production DB received ONLY valid rows and existing duplicate was NOT overwritten
                async with factory() as db:
                    still_existing = await db.scalar(
                        select(DailyEntry).where(
                            DailyEntry.ward_id == ward10.id,
                            DailyEntry.service_date == existing_date,
                            DailyEntry.shift_type_id == shift1.id,
                        )
                    )
                    self.assertEqual(still_existing.pt_on, 10)  # NOT overwritten by duplicate row (15)

                    imported_afternoon = await db.scalar(
                        select(DailyEntry).where(
                            DailyEntry.ward_id == ward10.id,
                            DailyEntry.service_date == date(2024, 2, 11),
                            DailyEntry.shift_type_id == shift3.id,
                        )
                    )
                    self.assertIsNotNone(imported_afternoon)
                    spec_count = await db.scalar(
                        select(func.count(SpecialtyCount.specialty_code)).where(SpecialtyCount.entry_id == imported_afternoon.id)
                    )
                    self.assertEqual(spec_count, 26)

                # 12. Upload a second batch and test Cancel All (clears staging, never writes to production)
                cancel_upload = await client.post(
                    "/api/v1/admin/import/upload",
                    headers={"X-CSRF-Token": csrf},
                    files={"file": (f"cancel_test_{suffix}.sql", b"INSERT INTO pressure VALUES ('10','2024-02-15',0,5);", "application/sql")},
                )
                self.assertEqual(cancel_upload.status_code, 202)
                cancel_batch_id = cancel_upload.json()["id"]
                created_batch_ids.append(cancel_batch_id)
                await _wait_for_batch_ready(client, cancel_batch_id)

                cancel_resp = await client.post(
                    f"/api/v1/admin/import/batches/{cancel_batch_id}/cancel",
                    headers={"X-CSRF-Token": csrf},
                )
                self.assertEqual(cancel_resp.status_code, 200)
                self.assertEqual(cancel_resp.json()["status"], "cancelled")

                async with factory() as db:
                    leftover_rows = await db.scalar(
                        select(func.count(SqlImportStagingRow.id)).where(SqlImportStagingRow.batch_id == cancel_batch_id)
                    )
                    self.assertEqual(leftover_rows, 0)
                    not_written = await db.scalar(
                        select(PressureDaily).where(
                            PressureDaily.ward_id == ward10.id,
                            PressureDaily.service_date == date(2024, 2, 15),
                        )
                    )
                    self.assertIsNone(not_written)

                # 13. History endpoint lists both batches
                hist_resp = await client.get("/api/v1/admin/import/batches")
                self.assertEqual(hist_resp.status_code, 200)
                hist_ids = {item["id"] for item in hist_resp.json()}
                self.assertIn(batch_id, hist_ids)
                self.assertIn(cancel_batch_id, hist_ids)
        finally:
            # Clean up synthetic test data
            async with factory() as db:
                if created_batch_ids:
                    await db.execute(delete(SqlImportBatch).where(SqlImportBatch.id.in_(created_batch_ids)))
                if created_migration_ids:
                    await db.execute(delete(LegacyKeyMap).where(LegacyKeyMap.migration_batch_id.in_(created_migration_ids)))
                    await db.execute(delete(MigrationBatch).where(MigrationBatch.id.in_(created_migration_ids)))
                ward10 = await db.scalar(select(Ward).where(Ward.legacy_code == "10"))
                if ward10:
                    await db.execute(
                        delete(DailyEntry).where(
                            DailyEntry.ward_id == ward10.id,
                            DailyEntry.service_date.in_([date(2024, 2, 10), date(2024, 2, 11), date(2024, 2, 12)]),
                        )
                    )
                    await db.execute(
                        delete(PressureDaily).where(
                            PressureDaily.ward_id == ward10.id,
                            PressureDaily.service_date == date(2024, 2, 11),
                        )
                    )
                    await db.execute(
                        delete(ReadmissionMonthly).where(
                            ReadmissionMonthly.ward_id == ward10.id,
                            ReadmissionMonthly.reporting_month == date(2024, 2, 1),
                        )
                    )
                await db.execute(delete(Announcement).where(Announcement.title == f"ข่าวทดสอบนำเข้า {suffix}"))
                test_users = (
                    await db.scalars(
                        select(User).where(User.username_normalized.in_([normalize_username(admin_username), normalize_username(nurse_username)]))
                    )
                ).all()
                for u in test_users:
                    await db.execute(delete(AuthSession).where(AuthSession.user_id == u.id))
                    await db.delete(u)
                await db.commit()


if __name__ == "__main__":
    unittest.main()
