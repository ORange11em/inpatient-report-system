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
    refer_report,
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


class ReferReportTests(TestCase):
    wards = {
        "w1": SimpleNamespace(id="w1", name="หอสมมติ ก", legacy_code="10"),
        "w2": SimpleNamespace(id="w2", name="หอสมมติ ข", legacy_code="11"),
    }

    def make_entry(self, ward_id="w1", service_date=date(2026, 11, 1), shift=1, **values):
        fields = dict.fromkeys(COUNTER_FIELDS, 0) | dict.fromkeys(REFER_SUBTYPE_FIELDS, 0)
        fields.update(values)
        return SimpleNamespace(
            ward_id=ward_id,
            service_date=service_date,
            shift_type_id=shift,
            amount_bed=20,
            **fields,
        )

    def test_single_month_daily_breakdown_and_ward_total(self):
        entries = [
            self.make_entry(
                "w1", date(2026, 11, 2), shift=1,
                pt_send=3, pt_send_self=1, pt_send_ambulance=1, pt_send_intubated=1,
                nb_send=1, nb_send_ambulance=1,
            ),
            self.make_entry(
                "w1", date(2026, 11, 2), shift=2,
                pt_send=1, pt_send_ambulance=1,
            ),
            self.make_entry(
                "w1", date(2026, 11, 5), shift=1,
                pt_send=0, nb_send=0,
            ),
        ]
        result = refer_report(entries, {"w1": self.wards["w1"]}, date(2026, 11, 1), date(2026, 11, 30))
        self.assertTrue(result["has_data"])
        self.assertEqual(
            result["columns"],
            [
                "หอผู้ป่วย", "ช่วงข้อมูล",
                "ไปเอง PT", "รถ รพ. PT", "ใส่ท่อ (วิกฤต) PT", "ยังไม่จำแนก PT", "รวมส่งต่อ PT",
                "ไปเอง NB", "รถ รพ. NB", "ใส่ท่อ (วิกฤต) NB", "ยังไม่จำแนก NB", "รวมส่งต่อ NB",
                "ชม. ภาระงานส่งต่อเพิ่ม",
            ],
        )
        # 2 recorded dates + 1 ward total row (no grand total since single ward)
        self.assertEqual(len(result["rows"]), 3)
        # 2026-11-02: PT self=1, amb=2, intub=1, unclass=0, total=4; NB amb=1, total=1; extra=2*1.5 + 1*7.5 = 10.5
        self.assertEqual(result["rows"][0], ["หอสมมติ ก", "2026-11-02", 1, 2, 1, 0, 4, 0, 1, 0, 0, 1, 10.5])
        self.assertEqual(result["rows"][1], ["หอสมมติ ก", "2026-11-05", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0])
        self.assertEqual(result["rows"][2], ["หอสมมติ ก", "รวม", 1, 2, 1, 0, 4, 0, 1, 0, 0, 1, 10.5])

    def test_multi_month_multi_ward_and_grand_total(self):
        entries = [
            self.make_entry("w1", date(2026, 10, 10), pt_send=2, pt_send_ambulance=2),
            self.make_entry("w1", date(2026, 11, 12), pt_send=1, pt_send_intubated=1),
            self.make_entry("w2", date(2026, 11, 3), pt_send=2, pt_send_self=1, pt_send_ambulance=1, nb_send=1, nb_send_intubated=1),
        ]
        result = refer_report(entries, self.wards, date(2026, 10, 1), date(2026, 11, 30))
        self.assertTrue(result["has_data"])
        self.assertEqual(
            result["rows"],
            [
                ["หอสมมติ ก", "2026-10", 0, 2, 0, 0, 2, 0, 0, 0, 0, 0, 3.0],
                ["หอสมมติ ก", "2026-11", 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 7.5],
                ["หอสมมติ ก", "รวม", 0, 2, 1, 0, 3, 0, 0, 0, 0, 0, 10.5],
                ["หอสมมติ ข", "2026-11", 1, 1, 0, 0, 2, 0, 0, 1, 0, 1, 1.5],
                ["หอสมมติ ข", "รวม", 1, 1, 0, 0, 2, 0, 0, 1, 0, 1, 1.5],
                ["รวมทุกหอที่เลือก", "รวม", 1, 3, 1, 0, 5, 0, 0, 1, 0, 1, 12.0],
            ],
        )

    def test_legacy_unclassified_remainder_and_empty_state(self):
        entries = [
            # Legacy imported record: pt_send=3, nb_send=2 with zero subtypes
            self.make_entry("w1", date(2026, 11, 1), shift=1, pt_send=3, nb_send=2),
            # Classified record on same day: pt_send=2 (ambulance=2)
            self.make_entry("w1", date(2026, 11, 1), shift=2, pt_send=2, pt_send_ambulance=2),
        ]
        result = refer_report(entries, {"w1": self.wards["w1"]}, date(2026, 11, 1), date(2026, 11, 30))
        day_row = result["rows"][0]
        # PT: self=0, amb=2, intub=0, unclass=3, total=5 (0+2+0+3 == 5)
        self.assertEqual(day_row[2:7], [0, 2, 0, 3, 5])
        # NB: self=0, amb=0, intub=0, unclass=2, total=2
        self.assertEqual(day_row[7:12], [0, 0, 0, 2, 2])
        # Extra workload only counts classified PT subtypes: 2 * 1.5 = 3.0
        self.assertEqual(day_row[12], 3.0)

        empty_result = refer_report([], self.wards, date(2026, 11, 1), date(2026, 11, 30))
        self.assertFalse(empty_result["has_data"])
        self.assertEqual(empty_result["rows"], [])

