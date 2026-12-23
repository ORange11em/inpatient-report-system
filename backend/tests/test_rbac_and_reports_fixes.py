"""Unit tests for RBAC and empty-report fixes (BUG-01..BUG-05)."""
from datetime import date
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import HTTPException

from app import api, reports
from app.schemas import COUNTER_FIELDS, CapacityCreate, OccupancyMonthOut, OccupancyReportOut, OccupancyTotalOut, OccupancyYearSummaryOut


SHIFTS = {71: NS(legacy_shift_id=1, display_name="ดึก"),
          72: NS(legacy_shift_id=2, display_name="เช้า"),
          73: NS(legacy_shift_id=3, display_name="บ่าย")}
WARDS = {"a": NS(id="a", name="หอสมมติ A", report_group=1, legacy_code="10")}


def make_entry(day="2026-11-01", shift=71, ward="a", beds=20, **values):
    counts = dict.fromkeys(COUNTER_FIELDS, 0)
    counts.update(values)
    return NS(service_date=date.fromisoformat(day), ward_id=ward,
              shift_type_id=shift, amount_bed=beds, status="unconfirmed", **counts)


class ReportHasDataTests(TestCase):
    def test_fiscal_report_with_zero_wards_has_no_total_row_and_has_data_false(self):
        for kind in ("skill-mix", "nursing-hours", "turnover", "los", "pressure", "readmission"):
            with self.subTest(kind=kind):
                result = reports.fiscal_report(kind, [], SHIFTS, {}, 2027)
                self.assertEqual(result["rows"], [])
                self.assertFalse(result["has_data"])
                if kind in reports.INDICATOR_FIELDS:
                    self.assertEqual(result["indicator_rows"], [])

    def test_fiscal_report_with_wards_and_no_records_sets_has_data_false(self):
        for kind in ("skill-mix", "nursing-hours", "turnover", "los", "pressure", "readmission"):
            with self.subTest(kind=kind):
                result = reports.fiscal_report(kind, [], SHIFTS, WARDS, 2027)
                self.assertFalse(result["has_data"])

    def test_fiscal_report_with_records_sets_has_data_true(self):
        entry = make_entry("2026-11-01", pt_on=5, pt_home=1, em_rn=2)
        for kind in ("skill-mix", "nursing-hours", "turnover", "los"):
            with self.subTest(kind=kind):
                result = reports.fiscal_report(kind, [entry], SHIFTS, WARDS, 2027)
                self.assertTrue(result["has_data"])
        # Turnover also displays prior fiscal year data.
        prior_only = make_entry("2026-09-30", pt_home=3)
        self.assertTrue(reports.fiscal_report("turnover", [prior_only], SHIFTS, WARDS, 2027)["has_data"])
        self.assertFalse(reports.fiscal_report("skill-mix", [prior_only], SHIFTS, WARDS, 2027)["has_data"])

    def test_productivity_report_has_data_flag(self):
        start = date(2026, 11, 1)
        self.assertFalse(reports.productivity_report([], SHIFTS, {}, start)["has_data"])
        self.assertFalse(reports.productivity_report([], SHIFTS, WARDS, start)["has_data"])
        entry = make_entry("2026-11-01", em_rn=2, patient_type3=4)
        self.assertTrue(reports.productivity_report([entry], SHIFTS, WARDS, start)["has_data"])

    def test_occupancy_schema_includes_has_data(self):
        summary = OccupancyYearSummaryOut(num_month=0, sum_record=0, sum_all_record=0, complete=False, average=None)
        report = OccupancyReportOut(
            fiscal_year_end=2027,
            fiscal_year_start=2026,
            formula_id="test",
            formula_note="note",
            status_filter="all",
            night_shift=None,
            months=[],
            wards=[],
            total=OccupancyTotalOut(months=[], fiscal_year=summary, previous_fiscal_year=summary),
            has_data=False,
        )
        self.assertFalse(report.has_data)


class RbacEndpointUnitTests(IsolatedAsyncioTestCase):
    async def test_serialize_user_sets_is_admin_flag(self):
        user = NS(id=uuid4(), username="admin_test", full_name="Admin", is_active=True)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=True)):
            out = await api.serialize_user(AsyncMock(), user)
            self.assertTrue(out.is_admin)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=False)):
            out = await api.serialize_user(AsyncMock(), user)
            self.assertFalse(out.is_admin)

    async def test_add_capacity_requires_admin_dependency(self):
        route = next(
            r for r in api.router.routes
            if getattr(r, "path", None) == "/wards/{ward_id}/capacity" and "POST" in getattr(r, "methods", set())
        )
        dep_calls = [dep.call for dep in route.dependant.dependencies]
        self.assertIn(api.require_admin, dep_calls)

    async def test_confirm_all_denies_reader_without_ward_id(self):
        user = NS(id=uuid4())
        db = AsyncMock()
        db.scalar = AsyncMock(return_value=None)
        with patch.object(api, "is_system_admin", new=AsyncMock(return_value=False)):
            with self.assertRaises(HTTPException) as ctx:
                await api.confirm_all_entries(db=db, current=(user, NS()), snapshot=None, ward_id=None)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.detail, "ward_write_denied")

    async def test_confirm_all_denies_reader_with_specific_ward_id(self):
        user = NS(id=uuid4())
        ward_id = uuid4()
        db = AsyncMock()
        with (
            patch.object(api, "is_system_admin", new=AsyncMock(return_value=False)),
            patch.object(api, "ensure_ward_write", new=AsyncMock(side_effect=HTTPException(status_code=403, detail="ward_write_denied"))),
        ):
            with self.assertRaises(HTTPException) as ctx:
                await api.confirm_all_entries(db=db, current=(user, NS()), snapshot=None, ward_id=ward_id)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.detail, "ward_write_denied")
