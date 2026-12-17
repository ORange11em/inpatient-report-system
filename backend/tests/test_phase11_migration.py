"""Synthetic staging contracts shared by the six operational tables."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.cli.import_legacy import check_local_development_target, load_source, parse_source_row
from app.cli.import_legacy_accounts import add_account_map_entries
from app.cli.import_legacy_confirmations import load_history, parse_optional_date, parse_optional_datetime
from app.cli.legacy_csv import load_account_map, read_csv
from app.config import Settings
from app.schemas import COUNTER_FIELDS


class MigrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "synthetic.csv"
        self.daily = dict.fromkeys(COUNTER_FIELDS, "0")
        self.daily.update(ward="0010", idate="2024-02-29", wage_type_id="03", amount_bed="")

    def test_utf8_bom_thai_multiline_and_original_checksum(self):
        raw = 'id,detail_news\r\n001,"ข่าว, ทดสอบ\r\nบรรทัดสอง"\r\n'.encode("utf-8-sig")
        self.path.write_bytes(raw)
        checksum, rows, _ = read_csv(self.path, {"id", "detail_news"})
        self.assertEqual(checksum, hashlib.sha256(raw).hexdigest())
        self.assertEqual(rows, [{"id": "001", "detail_news": "ข่าว, ทดสอบ\r\nบรรทัดสอง"}])
        self.assertEqual(self.path.read_bytes(), raw)

    def test_malformed_files_are_rejected_without_echo(self):
        for payload in [b"a,b\nprivate,\xff", b"a,b\nprivate,\0", b"a,a\nprivate,x",
                        b"a,b\nprivate", b"a,b\nprivate,x,y", b'a,b\nprivate,"bad', b"a,\nprivate,x"]:
            self.path.write_bytes(payload)
            with self.assertRaises(RuntimeError) as failure:
                read_csv(self.path, {"a"})
            self.assertNotIn("private", str(failure.exception))

    def test_ambiguous_php_and_normalized_names(self):
        self.path.write_text(",".join([*self.daily, "on_pt"]), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "duplicate_csv_header"):
            load_source(self.path)

    def test_null_is_not_zero_and_shift_is_bounded(self):
        for null in ("", "NULL", "null", r"\N"):
            ward, _, shift, fields = parse_source_row(dict(self.daily, amount_bed=null, i_status=null))
            self.assertEqual((ward, shift, fields["pt_on"], fields["amount_bed"]), ("0010", 3, 0, None))
            with self.assertRaisesRegex(ValueError, "blank_count_field"):
                parse_source_row(dict(self.daily, pt_on=null))
        for invalid in ("0", "32768", "9" * 5000):
            with self.assertRaisesRegex(ValueError, "invalid_legacy_shift_id"):
                parse_source_row(dict(self.daily, wage_type_id=invalid))

    def test_missing_vs_invalid_timestamp_and_iso_day(self):
        self.assertIsNone(parse_optional_datetime(r"\N"))
        for raw in ("20240229", "2024-W09-4", "2023-02-29"):
            with self.assertRaises(ValueError):
                parse_optional_date(raw)
        for raw in ("invalid", "2024-02-29", "2024-02-30 10:00:00"):
            with self.assertRaisesRegex(ValueError, "invalid_last_date"):
                parse_source_row(dict(self.daily, last_date=raw))
            with self.assertRaisesRegex(ValueError, "invalid_timestamp"):
                parse_optional_datetime(raw)

    def test_account_mapping_rejects_conflicts_and_credentials(self):
        with self.assertRaisesRegex(RuntimeError, "ambiguous_legacy"):
            add_account_map_entries({"42": "alpha"}, "42", "beta", "beta")
        for rows in ("a,b\na,c", ",b", "a,"):
            self.path.write_text("legacy_account_id,target_username\n" + rows, encoding="utf-8")
            with self.assertRaises(RuntimeError):
                load_account_map(self.path)
        self.path.write_text("ward,idate,wage_type_id,cdate,cuser, Password_Hash ", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "must_not_contain_credentials"):
            load_history(self.path)

    def test_non_loopback_or_overridden_target_refused_before_connection(self):
        for host in ("remote.invalid/db", "127.0.0.1/db?host=remote.invalid"):
            settings = Settings(app_env="test", database_url="postgresql://" + host)
            with patch("app.cli.import_legacy.get_settings", return_value=settings), self.assertRaises(RuntimeError):
                check_local_development_target()
