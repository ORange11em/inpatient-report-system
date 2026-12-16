"""Unit tests for Backend Backup Service, Backup API Router, and Restore CLI."""
from __future__ import annotations

import gzip
import io
import json
import tempfile
from contextlib import redirect_stdout
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI

from app import api
from app.backup_api import build_backup_router
from app.backup_service import (
    BACKUP_FORMAT,
    EXCLUDED_TABLES,
    SUMMARY_TABLES,
    build_backup_payload,
    compress_backup_payload,
    deserialize_row,
    export_backup_gzip,
    get_backup_summary,
    get_backup_tables,
    make_backup_filename,
    serialize_row,
    verify_and_parse_backup_bytes,
)
from app.cli import restore_backup
from app.db import get_db_session
from app.models import Base, DailyEntry
from app.security import token_hash


class BackupServiceUnitTests(TestCase):
    def test_excluded_tables_not_in_backup_tables(self):
        table_names = [table.name for table in get_backup_tables()]
        self.assertNotIn("auth_sessions", table_names)
        self.assertNotIn("sql_import_staging_rows", table_names)
        self.assertEqual(EXCLUDED_TABLES, frozenset({"auth_sessions", "sql_import_staging_rows"}))
        # Core domain tables must be included in dependency order
        for required in SUMMARY_TABLES:
            self.assertIn(required, table_names)
        self.assertLess(table_names.index("wards"), table_names.index("daily_entries"))
        self.assertLess(table_names.index("users"), table_names.index("daily_entries"))
        self.assertLess(table_names.index("shift_types"), table_names.index("daily_entries"))

    def test_payload_compress_and_verify_roundtrip(self):
        tables_data = {
            "wards": [{"id": str(uuid4()), "code": "W01", "name": "หอผู้ป่วย 1", "is_active": True}],
            "shift_types": [{"id": 1, "code": "night", "display_name": "ดึก"}],
        }
        payload = build_backup_payload(
            tables_data,
            actor_username="admin_test",
            table_order=["wards", "shift_types"],
            created_at=datetime(2026, 12, 16, 10, 0, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(payload["format"], BACKUP_FORMAT)
        self.assertEqual(payload["created_by"], "admin_test")
        self.assertEqual(payload["table_order"], ["wards", "shift_types"])
        self.assertEqual(payload["row_counts"], {"wards": 1, "shift_types": 1})

        gz_bytes = compress_backup_payload(payload)
        self.assertEqual(gz_bytes[:2], b"\x1f\x8b")

        verified = verify_and_parse_backup_bytes(gz_bytes)
        self.assertEqual(verified["checksum_sha256"], payload["checksum_sha256"])
        self.assertEqual(verified["tables"], tables_data)

    def test_verify_rejects_tampered_data(self):
        tables_data = {"wards": [{"id": str(uuid4()), "code": "W01", "name": "หอ 1"}]}
        payload = build_backup_payload(tables_data, actor_username="admin_test")
        # Tamper with table contents without updating checksum
        payload["tables"]["wards"][0]["name"] = "หอปลอม"
        tampered_gz = compress_backup_payload(payload)

        with self.assertRaises(ValueError) as ctx:
            verify_and_parse_backup_bytes(tampered_gz)
        self.assertEqual(str(ctx.exception), "backup_checksum_mismatch")

    def test_verify_rejects_unsupported_format(self):
        payload = build_backup_payload({"wards": []}, actor_username="admin_test")
        payload["format"] = "inpatient-backup-v999"
        bad_gz = gzip.compress(json.dumps(payload).encode("utf-8"), mtime=0)

        with self.assertRaises(ValueError) as ctx:
            verify_and_parse_backup_bytes(bad_gz)
        self.assertEqual(str(ctx.exception), "unsupported_backup_format")

    def test_roundtrip_uuid_date_datetime_types(self):
        entry_id = uuid4()
        ward_id = uuid4()
        user_id = uuid4()
        svc_date = date(2026, 11, 15)
        created_ts = datetime(2026, 11, 15, 8, 30, 45, 123456, tzinfo=timezone.utc)
        updated_ts = datetime(2026, 11, 15, 9, 0, 0, tzinfo=timezone.utc)

        original = {
            "id": entry_id,
            "ward_id": ward_id,
            "service_date": svc_date,
            "shift_type_id": 1,
            "status": "confirmed",
            "version": 2,
            "amount_bed": 24,
            "created_by": user_id,
            "updated_by": user_id,
            "created_at": created_ts,
            "updated_at": updated_ts,
            "legacy_updated_at": None,
        }

        serialized = serialize_row(original)
        self.assertIsInstance(serialized["id"], str)
        self.assertIsInstance(serialized["service_date"], str)
        self.assertIsInstance(serialized["created_at"], str)
        self.assertEqual(serialized["id"], str(entry_id))
        self.assertEqual(serialized["service_date"], "2026-11-15")
        self.assertEqual(serialized["created_at"], created_ts.isoformat())

        restored = deserialize_row(DailyEntry.__table__, serialized)
        self.assertIsInstance(restored["id"], UUID)
        self.assertIsInstance(restored["ward_id"], UUID)
        self.assertIsInstance(restored["service_date"], date)
        self.assertNotIsInstance(restored["service_date"], datetime)
        self.assertIsInstance(restored["created_at"], datetime)
        self.assertEqual(restored["id"], entry_id)
        self.assertEqual(restored["ward_id"], ward_id)
        self.assertEqual(restored["service_date"], svc_date)
        self.assertEqual(restored["created_at"], created_ts)
        self.assertEqual(restored["updated_at"], updated_ts)
        self.assertIsNone(restored["legacy_updated_at"])

    def test_make_backup_filename_uses_bangkok_time(self):
        # 2026-12-16 18:30:05 UTC -> 2026-12-17 01:30:05 UTC+7
        ts_utc = datetime(2026, 12, 16, 18, 30, 5, tzinfo=timezone.utc)
        filename = make_backup_filename(ts_utc)
        self.assertEqual(filename, "inpatient-backup-20261217-013005.json.gz")


class BackupServiceAsyncTests(IsolatedAsyncioTestCase):
    async def test_get_backup_summary_returns_counts_and_metadata(self):
        db = AsyncMock()
        db.scalar = AsyncMock(side_effect=[5, 3, 10, 100, 12, 6, 2, 200])

        summary = await get_backup_summary(db)
        self.assertEqual(summary["total_tables"], len(get_backup_tables()))
        self.assertIn("checked_at", summary)
        self.assertEqual(
            summary["tables"],
            {
                "wards": 5,
                "shift_types": 3,
                "users": 10,
                "daily_entries": 100,
                "pressure_daily": 12,
                "readmission_monthly": 6,
                "announcements": 2,
                "submission_events": 200,
            },
        )

    async def test_export_backup_gzip_sets_repeatable_read_on_postgres(self):
        executed_sql: list[str] = []

        async def fake_execute(stmt):
            executed_sql.append(str(stmt))
            result = MagicMock()
            result.mappings.return_value.all.return_value = []
            return result

        db = MagicMock()
        db.get_bind.return_value = NS(dialect=NS(name="postgresql"))
        db.in_transaction.return_value = True
        db.rollback = AsyncMock()
        db.execute = AsyncMock(side_effect=fake_execute)

        gz_bytes, filename, payload = await export_backup_gzip(db, actor_username="admin_pg")

        db.rollback.assert_awaited_once()
        self.assertTrue(
            executed_sql[0].startswith("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        )
        self.assertTrue(filename.startswith("inpatient-backup-"))
        self.assertTrue(filename.endswith(".json.gz"))
        self.assertNotIn("auth_sessions", payload["table_order"])
        self.assertNotIn("sql_import_staging_rows", payload["table_order"])
        verified = verify_and_parse_backup_bytes(gz_bytes)
        self.assertEqual(verified["created_by"], "admin_pg")


class BackupRouterAuthTests(IsolatedAsyncioTestCase):
    def _build_test_app(self, *, is_admin: bool, csrf_token: str = "valid-csrf-token"):
        test_app = FastAPI()
        test_app.include_router(build_backup_router(api.require_admin, api.require_csrf), prefix="/api/v1")

        fake_user = NS(id=uuid4(), username="test_actor", is_active=True)
        fake_session = NS(csrf_token_hash=token_hash(csrf_token))
        fake_db = MagicMock()
        fake_db.scalar = AsyncMock(return_value=0)
        fake_db.get_bind.return_value = NS(dialect=NS(name="sqlite"))

        async def fake_execute(*_args, **_kwargs):
            res = MagicMock()
            res.mappings.return_value.all.return_value = []
            return res

        fake_db.execute = AsyncMock(side_effect=fake_execute)

        async def override_db():
            yield fake_db

        async def override_current():
            return fake_user, fake_session

        test_app.dependency_overrides[get_db_session] = override_db
        test_app.dependency_overrides[api.get_current] = override_current
        return test_app, fake_db

    async def test_routes_registered_on_main_api_app(self):
        paths = set(api.api_app.openapi()["paths"].keys())
        self.assertIn("/api/v1/admin/backup/summary", paths)
        self.assertIn("/api/v1/admin/backup/export", paths)
        self.assertIn("/api/v1/admin/backup/restore/preview", paths)
        self.assertIn("/api/v1/admin/backup/restore", paths)

    async def test_restore_preview_and_apply_endpoints(self):
        test_app, fake_db = self._build_test_app(is_admin=True, csrf_token="valid-csrf-token")
        admin_id = str(uuid4())
        payload = build_backup_payload(
            {
                "users": [
                    {
                        "id": admin_id,
                        "username": "admin_restore",
                        "username_normalized": "admin_restore",
                        "password_hash": "$argon2id$do-not-expose",
                        "is_active": True,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                ],
                "user_global_roles": [
                    {"user_id": admin_id, "role_code": "system_admin"}
                ],
            },
            actor_username="admin_restore",
            table_order=["users", "user_global_roles"],
        )
        gz_bytes = compress_backup_payload(payload)
        raw_json = json.dumps(payload).encode("utf-8")

        class _FakeBegin:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

        fake_db.in_transaction = MagicMock(return_value=False)
        fake_db.begin = MagicMock(return_value=_FakeBegin())

        transport = httpx.ASGITransport(app=test_app)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=True)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                # Reject invalid extension
                bad_ext = await client.post(
                    "/api/v1/admin/backup/restore/preview",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                    files={"file": ("dump.sql", b"SELECT 1;", "application/sql")},
                )
                self.assertEqual(bad_ext.status_code, 422)
                self.assertEqual(bad_ext.json()["detail"], "invalid_backup_file_extension")

                # Preview .json works and never exposes password hashes
                res_json = await client.post(
                    "/api/v1/admin/backup/restore/preview",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                    files={"file": ("backup.json", raw_json, "application/json")},
                )
                self.assertEqual(res_json.status_code, 200)
                body = res_json.json()
                self.assertEqual(body["checksum_sha256"], payload["checksum_sha256"])
                self.assertEqual(body["tables"]["users"], 1)
                self.assertNotIn("do-not-expose", res_json.text)

                # Apply rejects mismatched checksum
                res_mismatch = await client.post(
                    "/api/v1/admin/backup/restore",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                    files={"file": ("backup.json.gz", gz_bytes, "application/gzip")},
                    data={"expected_checksum": "0" * 64},
                )
                self.assertEqual(res_mismatch.status_code, 409)
                self.assertEqual(res_mismatch.json()["detail"], "backup_checksum_mismatch")

                # Apply succeeds with matching checksum
                res_apply = await client.post(
                    "/api/v1/admin/backup/restore",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                    files={"file": ("backup.json.gz", gz_bytes, "application/gzip")},
                    data={"expected_checksum": payload["checksum_sha256"]},
                )
                self.assertEqual(res_apply.status_code, 200)
                apply_body = res_apply.json()
                self.assertTrue(apply_body["restored"])
                self.assertTrue(apply_body["requires_relogin"])
                self.assertEqual(apply_body["total_rows"], 2)

                # Preview rejects backup without an active system_admin
                no_admin_payload = build_backup_payload(
                    {"users": [], "user_global_roles": []},
                    actor_username="nobody",
                    table_order=["users", "user_global_roles"],
                )
                res_no_admin = await client.post(
                    "/api/v1/admin/backup/restore/preview",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                    files={
                        "file": (
                            "no-admin.json.gz",
                            compress_backup_payload(no_admin_payload),
                            "application/gzip",
                        )
                    },
                )
                self.assertEqual(res_no_admin.status_code, 422)
                self.assertEqual(res_no_admin.json()["detail"], "backup_missing_active_admin")

    async def test_non_admin_denied_with_403(self):
        test_app, _ = self._build_test_app(is_admin=False)
        transport = httpx.ASGITransport(app=test_app)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=False)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                res_summary = await client.get("/api/v1/admin/backup/summary")
                self.assertEqual(res_summary.status_code, 403)
                self.assertEqual(res_summary.json()["detail"], "system_admin_required")

                res_export = await client.post(
                    "/api/v1/admin/backup/export",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                )
                self.assertEqual(res_export.status_code, 403)
                self.assertEqual(res_export.json()["detail"], "system_admin_required")

    async def test_post_export_denied_without_csrf_token(self):
        test_app, _ = self._build_test_app(is_admin=True)
        transport = httpx.ASGITransport(app=test_app)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=True)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                res_no_csrf = await client.post("/api/v1/admin/backup/export")
                self.assertEqual(res_no_csrf.status_code, 403)
                self.assertEqual(res_no_csrf.json()["detail"], "csrf_validation_failed")

                res_bad_csrf = await client.post(
                    "/api/v1/admin/backup/export",
                    headers={"X-CSRF-Token": "wrong-token"},
                )
                self.assertEqual(res_bad_csrf.status_code, 403)
                self.assertEqual(res_bad_csrf.json()["detail"], "csrf_validation_failed")

    async def test_admin_with_csrf_can_get_summary_and_export_gzip(self):
        test_app, _ = self._build_test_app(is_admin=True, csrf_token="valid-csrf-token")
        transport = httpx.ASGITransport(app=test_app)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=True)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                res_summary = await client.get("/api/v1/admin/backup/summary")
                self.assertEqual(res_summary.status_code, 200)
                body = res_summary.json()
                self.assertIn("tables", body)
                self.assertEqual(body["total_tables"], len(get_backup_tables()))

                res_export = await client.post(
                    "/api/v1/admin/backup/export",
                    headers={"X-CSRF-Token": "valid-csrf-token"},
                )
                self.assertEqual(res_export.status_code, 200)
                self.assertEqual(res_export.headers["content-type"], "application/gzip")
                self.assertEqual(res_export.headers["cache-control"], "no-store")
                self.assertRegex(
                    res_export.headers["content-disposition"],
                    r'^attachment; filename="inpatient-backup-\d{8}-\d{6}\.json\.gz"$',
                )
                parsed = verify_and_parse_backup_bytes(res_export.content)
                self.assertEqual(parsed["format"], BACKUP_FORMAT)
                self.assertEqual(parsed["created_by"], "test_actor")


class RestoreBackupCliTests(IsolatedAsyncioTestCase):
    async def test_dry_run_verifies_without_leaking_row_values(self):
        secret_hash = "$argon2id$secret-password-hash-do-not-print"
        payload = build_backup_payload(
            {
                "users": [
                    {
                        "id": str(uuid4()),
                        "username": "secret_user",
                        "username_normalized": "secret_user",
                        "password_hash": secret_hash,
                        "is_active": True,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                ]
            },
            actor_username="admin_test",
            table_order=["users"],
        )
        gz_bytes = compress_backup_payload(payload)

        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = Path(tmpdir) / "test-backup.json.gz"
            file_path.write_bytes(gz_bytes)

            buf = io.StringIO()
            with redirect_stdout(buf):
                exit_code = await restore_backup.run_cli(["--file", str(file_path)])

        output = buf.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("Dry-run completed", output)
        self.assertIn("users: 1 rows", output)
        self.assertNotIn(secret_hash, output)
        self.assertNotIn("secret_user", output)

    async def test_apply_aborts_if_target_database_not_empty(self):
        payload = build_backup_payload({"users": []}, actor_username="admin_test", table_order=["users"])
        gz_bytes = compress_backup_payload(payload)

        class _FakeBegin:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

        class _FakeSession:
            def begin(self):
                return _FakeBegin()

            async def scalar(self, _stmt):
                return 3  # non-empty!

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = Path(tmpdir) / "test-backup.json.gz"
            file_path.write_bytes(gz_bytes)

            with patch.object(restore_backup, "get_session_factory", return_value=lambda: _FakeSession()):
                exit_code = await restore_backup.run_cli(["--file", str(file_path), "--apply"])

        self.assertEqual(exit_code, 1)
