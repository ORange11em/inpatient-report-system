"""Unit tests for refer subtypes, legacy compatibility, and productivity workload boost."""
import importlib.util
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from uuid import uuid4

from pydantic import ValidationError

from app.api import (
    apply_legacy_refer_defaults_for_form,
    sync_refer_totals_for_create,
    sync_refer_totals_for_patch,
)
from app.models import DailyEntry, REFER_SUBTYPE_FIELDS
from app.reports import (
    REFER_WORKLOAD_HOURS,
    closing_count,
    extra_refer_workload_hours,
    productivity_report,
)
from app.schemas import COUNTER_FIELDS, DailyEntryCreate, DailyEntryOut, DailyEntryPatch


class ReferSubtypesSchemaAndSyncTests(TestCase):
    def base_create_payload(self, **overrides):
        data = {
            "ward_id": uuid4(),
            "service_date": "2026-11-19",
            "shift_type_id": 1,
            "amount_bed": 20,
            "pt_on": 10,
            "pt_in": 2,
            "pt_move": 1,
            "nb_on": 4,
        }
        data.update(overrides)
        return data

    def test_create_sums_refer_subtypes_into_pt_and_nb_send_and_deducts_closing(self):
        payload = DailyEntryCreate(
            **self.base_create_payload(
                pt_send=0,
                pt_send_self=1,
                pt_send_ambulance=2,
                pt_send_intubated=1,
                nb_send=99,
                nb_send_self=0,
                nb_send_ambulance=1,
                nb_send_intubated=1,
            )
        )
        values = sync_refer_totals_for_create(payload.model_dump(exclude={"specialties", "pressure", "previous_pressure", "readmission", "previous_readmission"}), payload.model_fields_set)
        self.assertEqual(values["pt_send"], 4)
        self.assertEqual(values["nb_send"], 2)

        entry = SimpleNamespace(**values)
        # PT: 10 + 2 + 1 - 4 = 9, NB: 4 + 0 + 0 - 2 = 2
        self.assertEqual(closing_count(entry, "pt"), 9)
        self.assertEqual(closing_count(entry, "nb"), 2)

    def test_create_preserves_legacy_pt_send_when_subtypes_not_sent(self):
        payload = DailyEntryCreate(**self.base_create_payload(pt_send=3, nb_send=2))
        values = sync_refer_totals_for_create(payload.model_dump(exclude={"specialties", "pressure", "previous_pressure", "readmission", "previous_readmission"}), payload.model_fields_set)
        self.assertEqual(values["pt_send"], 3)
        self.assertEqual(values["nb_send"], 2)
        self.assertEqual(values["pt_send_self"], 0)
        self.assertEqual(values["pt_send_ambulance"], 0)
        self.assertEqual(values["pt_send_intubated"], 0)

    def test_patch_syncs_subtypes_and_preserves_legacy_send_only_patch(self):
        item = SimpleNamespace(
            pt_send=2,
            pt_send_self=1,
            pt_send_ambulance=1,
            pt_send_intubated=0,
            nb_send=1,
            nb_send_self=0,
            nb_send_ambulance=1,
            nb_send_intubated=0,
        )
        patch = DailyEntryPatch(expected_version=1, pt_send_intubated=2)
        changes = patch.model_dump(exclude_unset=True, exclude={"expected_version"})
        for name, value in changes.items():
            setattr(item, name, value)
        sync_refer_totals_for_patch(item, changes)
        self.assertEqual(item.pt_send, 4)
        self.assertEqual(item.nb_send, 1)

        legacy_item = SimpleNamespace(
            pt_send=2,
            pt_send_self=0,
            pt_send_ambulance=0,
            pt_send_intubated=0,
            nb_send=0,
            nb_send_self=0,
            nb_send_ambulance=0,
            nb_send_intubated=0,
        )
        legacy_patch = DailyEntryPatch(expected_version=1, pt_send=5)
        legacy_changes = legacy_patch.model_dump(exclude_unset=True, exclude={"expected_version"})
        for name, value in legacy_changes.items():
            setattr(legacy_item, name, value)
        sync_refer_totals_for_patch(legacy_item, legacy_changes)
        self.assertEqual(legacy_item.pt_send, 5)

    def test_schema_rejects_negative_boolean_null_and_unknown_refer_fields(self):
        with self.assertRaises(ValidationError):
            DailyEntryCreate(**self.base_create_payload(pt_send_intubated=-1))
        with self.assertRaises(ValidationError):
            DailyEntryCreate(**self.base_create_payload(pt_send_self=True))
        with self.assertRaises(ValidationError):
            DailyEntryCreate(**self.base_create_payload(pt_send_unknown=1))
        with self.assertRaises(ValidationError):
            DailyEntryPatch(expected_version=1, pt_send_ambulance=None)

    def test_entry_form_defaults_legacy_send_to_ambulance_and_flags_unclassified(self):
        now = datetime(2026, 11, 19, 8, 0, tzinfo=timezone.utc)
        base = dict.fromkeys(COUNTER_FIELDS, 0) | dict.fromkeys(REFER_SUBTYPE_FIELDS, 0)
        legacy_out = DailyEntryOut(
            id=uuid4(),
            ward_id=uuid4(),
            service_date=date(2026, 11, 19),
            shift_type_id=1,
            status="unconfirmed",
            version=1,
            amount_bed=20,
            **(base | {"pt_send": 3, "nb_send": 1}),
            created_at=now,
            updated_at=now,
        )
        unclassified = apply_legacy_refer_defaults_for_form(legacy_out)
        self.assertTrue(unclassified)
        self.assertEqual(legacy_out.pt_send_ambulance, 3)
        self.assertEqual(legacy_out.nb_send_ambulance, 1)
        self.assertEqual(legacy_out.pt_send, 3)

        classified_out = DailyEntryOut(
            id=uuid4(),
            ward_id=uuid4(),
            service_date=date(2026, 11, 19),
            shift_type_id=1,
            status="unconfirmed",
            version=1,
            amount_bed=20,
            **(base | {"pt_send": 2, "pt_send_intubated": 2}),
            created_at=now,
            updated_at=now,
        )
        self.assertFalse(apply_legacy_refer_defaults_for_form(classified_out))
        self.assertEqual(classified_out.pt_send_ambulance, 0)
        self.assertEqual(classified_out.pt_send_intubated, 2)

    def test_model_and_alembic_migration_define_six_refer_subtype_columns(self):
        table_cols = set(DailyEntry.__table__.columns.keys())
        for field in REFER_SUBTYPE_FIELDS:
            self.assertIn(field, table_cols)

        migration_path = Path(__file__).resolve().parents[1] / "alembic" / "versions" / "0012_refer_subtypes.py"
        spec = importlib.util.spec_from_file_location("m0012_refer_subtypes", migration_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.revision, "0012_refer_subtypes")
        self.assertEqual(module.down_revision, "0011_sql_import_progress")
        self.assertEqual(tuple(module.REFER_SUBTYPE_COLUMNS), REFER_SUBTYPE_FIELDS)


class ReferWorkloadProductivityTests(TestCase):
    start = date(2026, 11, 1)
    shifts = {i: SimpleNamespace(legacy_shift_id=i) for i in (1, 2, 3)}
    wards = {"10": SimpleNamespace(id="10", name="หอตัวอย่าง", legacy_code="10")}

    def make_entry(self, day=1, shift=1, **values):
        fields = dict.fromkeys(COUNTER_FIELDS, 0) | dict.fromkeys(REFER_SUBTYPE_FIELDS, 0)
        fields.update(values)
        return SimpleNamespace(
            ward_id="10",
            service_date=self.start.replace(day=day),
            shift_type_id=shift,
            amount_bed=20,
            **fields,
        )

    def test_refer_workload_constants_and_helper(self):
        self.assertEqual(
            REFER_WORKLOAD_HOURS,
            {"send_self": 0.0, "send_ambulance": 1.5, "send_intubated": 7.5},
        )
        counts = {"pt_send_self": 2, "pt_send_ambulance": 2, "pt_send_intubated": 1}
        self.assertEqual(extra_refer_workload_hours(counts), 10.5)

    def test_productivity_with_intubated_and_ambulance_refer_across_all_channels(self):
        # 1 shift: patient_type4=3 (weight 7.5 across all channels) => 22.5 / 3 = 7.5 nursing hrs
        # em_rn=2 => 14 staff hrs. Baseline = 7.5 / 14 * 100 = 53.57%
        baseline_entry = self.make_entry(patient_type4=3, em_rn=2)
        self_only_entry = self.make_entry(patient_type4=3, em_rn=2, pt_send=3, pt_send_self=3)
        intubated_entry = self.make_entry(patient_type4=3, em_rn=2, pt_send=1, pt_send_intubated=1)
        ambulance_entry = self.make_entry(patient_type4=3, em_rn=2, pt_send=2, pt_send_ambulance=2)

        for channel in ("screen", "print", "excel"):
            with self.subTest(channel=channel):
                base_row = productivity_report([baseline_entry], self.shifts, self.wards, self.start, channel)["rows"][0]
                self_row = productivity_report([self_only_entry], self.shifts, self.wards, self.start, channel)["rows"][0]
                intubated_row = productivity_report([intubated_entry], self.shifts, self.wards, self.start, channel)["rows"][0]
                ambulance_row = productivity_report([ambulance_entry], self.shifts, self.wards, self.start, channel)["rows"][0]

                # Zero-weight refer (send_self) must match baseline identically
                self.assertEqual((base_row[1], base_row[-1]), (53.57, 53.57))
                self.assertEqual(self_row, base_row)

                # Intubated refer (+7.5h): (7.5 + 7.5) / 14 * 100 = 107.14%
                self.assertEqual((intubated_row[1], intubated_row[-1]), (107.14, 107.14))

                # Ambulance refer (2 * 1.5h = +3.0h): (7.5 + 3.0) / 14 * 100 = 75.00%
                self.assertEqual((ambulance_row[1], ambulance_row[-1]), (75.0, 75.0))
