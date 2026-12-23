"""Unit tests for WardCapacityHistory standard bed resolution, auto-close, PATCH/DELETE, and fallback."""
from datetime import date
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError

from app import api
from app.schemas import CapacityPatch, EntryFormOut


class WardCapacityLogicTests(TestCase):
    def test_resolve_standard_bed_from_history(self):
        history = [
            SimpleNamespace(effective_from=date(2026, 1, 1), effective_to=date(2026, 6, 30), bed_count=30),
            SimpleNamespace(effective_from=date(2026, 7, 1), effective_to=None, bed_count=35),
        ]
        self.assertIsNone(api.resolve_standard_bed_from_history(history, date(2025, 12, 31)))
        self.assertEqual(api.resolve_standard_bed_from_history(history, date(2026, 1, 1)), 30)
        self.assertEqual(api.resolve_standard_bed_from_history(history, date(2026, 6, 30)), 30)
        self.assertEqual(api.resolve_standard_bed_from_history(history, date(2026, 7, 1)), 35)
        self.assertEqual(api.resolve_standard_bed_from_history(history, date(2027, 3, 15)), 35)
        self.assertIsNone(api.resolve_standard_bed_from_history([], date(2026, 7, 1)))

    def test_prepare_capacity_insert_auto_closes_open_ended_period(self):
        open_period = SimpleNamespace(effective_from=date(2026, 1, 1), effective_to=None, bed_count=30)
        closed = api.prepare_capacity_insert([open_period], date(2026, 4, 1), None)
        self.assertEqual(closed, [open_period])
        self.assertEqual(open_period.effective_to, date(2026, 3, 31))

    def test_prepare_capacity_insert_rejects_same_start_or_closed_overlap(self):
        same_start = SimpleNamespace(effective_from=date(2026, 1, 1), effective_to=None, bed_count=30)
        with self.assertRaises(HTTPException) as ctx:
            api.prepare_capacity_insert([same_start], date(2026, 1, 1), None)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(ctx.exception.detail, "capacity_period_overlap")

        closed_period = SimpleNamespace(effective_from=date(2026, 1, 1), effective_to=date(2026, 6, 30), bed_count=30)
        with self.assertRaises(HTTPException) as ctx2:
            api.prepare_capacity_insert([closed_period], date(2026, 5, 1), None)
        self.assertEqual(ctx2.exception.status_code, 409)

        with self.assertRaises(HTTPException) as ctx3:
            api.prepare_capacity_insert([], date(2026, 5, 10), date(2026, 5, 1))
        self.assertEqual(ctx3.exception.status_code, 422)

    def test_apply_standard_bed_fallback_preserves_existing_and_fills_none(self):
        ward_a = uuid4()
        ward_b = uuid4()
        capacities = {
            ward_a: [SimpleNamespace(effective_from=date(2026, 1, 1), effective_to=None, bed_count=30)],
        }
        entry_missing = SimpleNamespace(ward_id=ward_a, service_date=date(2026, 5, 1), amount_bed=None, pt_on=12)
        entry_explicit = SimpleNamespace(ward_id=ward_a, service_date=date(2026, 5, 2), amount_bed=25, pt_on=10)
        entry_no_history = SimpleNamespace(ward_id=ward_b, service_date=date(2026, 5, 1), amount_bed=None, pt_on=8)

        resolved = api.apply_standard_bed_fallback([entry_missing, entry_explicit, entry_no_history], capacities)
        self.assertEqual(resolved[0].amount_bed, 30)
        self.assertEqual(resolved[0].pt_on, 12)
        # Original ORM/entry object must not be mutated
        self.assertIsNone(entry_missing.amount_bed)
        # Existing bed count is preserved
        self.assertEqual(resolved[1].amount_bed, 25)
        # Ward without capacity history stays None
        self.assertIsNone(resolved[2].amount_bed)

    def test_capacity_patch_and_entry_form_schemas(self):
        patch_beds = CapacityPatch(bed_count=32)
        self.assertEqual(patch_beds.bed_count, 32)
        patch_open = CapacityPatch(effective_to=None)
        self.assertIn("effective_to", patch_open.model_fields_set)

        with self.assertRaises(ValidationError):
            CapacityPatch()
        with self.assertRaises(ValidationError):
            CapacityPatch(bed_count=None)
        with self.assertRaises(ValidationError):
            CapacityPatch(bed_count=True)
        with self.assertRaises(ValidationError):
            CapacityPatch(bed_count=30, extra_field=1)

        form = EntryFormOut(
            entry=None,
            pt_on=5,
            nb_on=0,
            amount_bed=30,
            standard_bed=30,
            source_date=None,
            source_shift_id=None,
            readmission=None,
            pressure=None,
        )
        self.assertEqual(form.standard_bed, 30)
        self.assertEqual(form.amount_bed, 30)

    def test_capacity_patch_and_delete_routes_require_admin_and_csrf(self):
        for method in ("PATCH", "DELETE"):
            matches = [
                r for r in api.router.routes
                if getattr(r, "path", None) == "/wards/{ward_id}/capacity/{effective_from}"
                and method in getattr(r, "methods", set())
            ]
            self.assertEqual(len(matches), 1)
            dep_calls = {d.call for d in matches[0].dependant.dependencies}
            self.assertIn(api.require_admin, dep_calls)
            self.assertIn(api.require_csrf, dep_calls)


class WardCapacityEndpointTests(IsolatedAsyncioTestCase):
    async def test_patch_and_delete_capacity_endpoints(self):
        ward_id = uuid4()
        admin_user = SimpleNamespace(id=uuid4())
        target = SimpleNamespace(ward_id=ward_id, effective_from=date(2026, 1, 1), effective_to=None, bed_count=30)

        db = AsyncMock()
        db.get.return_value = target
        exec_result = MagicMock()
        exec_result.scalars.return_value.all.return_value = [target]
        db.execute.return_value = exec_result

        with patch.object(api, "lock_active_ward_for_write", new=AsyncMock()):
            updated = await api.patch_capacity(
                ward_id=ward_id,
                effective_from=date(2026, 1, 1),
                payload=CapacityPatch(bed_count=34, effective_to=date(2026, 12, 31)),
                db=db,
                admin_user=admin_user,
            )
            self.assertEqual(updated.bed_count, 34)
            self.assertEqual(updated.effective_to, date(2026, 12, 31))
            db.commit.assert_awaited_once()

            resp = await api.delete_capacity(
                ward_id=ward_id,
                effective_from=date(2026, 1, 1),
                db=db,
                admin_user=admin_user,
            )
            self.assertEqual(resp.status_code, 204)
            db.delete.assert_awaited_once_with(target)

            db.get.return_value = None
            with self.assertRaises(HTTPException) as not_found:
                await api.delete_capacity(ward_id=ward_id, effective_from=date(2026, 2, 1), db=db, admin_user=admin_user)
            self.assertEqual(not_found.exception.status_code, 404)
