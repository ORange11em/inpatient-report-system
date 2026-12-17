"""R09 examples from the PHP screen and the linked report expressions."""
from datetime import date
from types import SimpleNamespace
from unittest import TestCase

from app.reports import productivity_report
from app.schemas import COUNTER_FIELDS


class ProductivityTests(TestCase):
    start = date(2026, 11, 1)
    shifts = {i: SimpleNamespace(legacy_shift_id=i) for i in (1, 2, 3)}

    def entry(self, code, day=1, shift=1, **values):
        fields = dict.fromkeys(COUNTER_FIELDS, 0)
        fields.update(values)
        return SimpleNamespace(ward_id=code, service_date=self.start.replace(day=day),
                               shift_type_id=shift, amount_bed=None, **fields)

    def rows(self, entries, codes, channel="screen"):
        wards = {code: SimpleNamespace(id=code, name=code, legacy_code=code) for code in codes}
        return productivity_report(entries, self.shifts, wards, self.start, channel)["rows"]

    def test_two_days_different_staff_hours_and_month_weights(self):
        # docs/productivity-report-parity.md, 126 hours on day 1 and 63 on day 30.
        codes = ("10", "12", "13", "28")
        entries = []
        for code in codes:
            for shift in self.shifts:
                entries.append(self.entry(code, 1, shift, patient_type5=3, patient_type4=2,
                                          patient_type3=1, patient_type2=1, patient_type1=1,
                                          em_hn=1, em_rn=2, em_tn=1, em_pn=1, em_aid=1))
                entries.append(self.entry(code, 30, shift, patient_type5=1, patient_type4=4,
                                          patient_type3=2, patient_type2=1, em_hn=1, em_rn=2))
        screen = [(48.81, 89.68, 52.91), (48.81, 89.68, 76.72),
                  (48.81, 89.68, 76.72), (48.81, 89.68, 76.72)]
        normal, special = (38.10, 82.54, 52.91), (55.95, 118.25, 76.72)
        document = [normal, special, special, normal]
        for channel, expected in (("screen", screen), ("print", document), ("excel", document)):
            with self.subTest(channel=channel):
                rows = self.rows(entries[::-1], codes, channel)
                self.assertEqual(rows, [[code, first, *([0] * 28), last, month]
                                        for code, (first, last, month) in zip(codes, expected, strict=True)])

    def test_each_type_and_each_staff_role_with_only_one_shift(self):
        # One patient / 3 shifts, one staff member × 7 hours.
        for n, expected in enumerate((7.14, 16.67, 26.19, 35.71, 57.14), 1):
            for role in ("hn", "rn", "tn", "pn", "aid"):
                with self.subTest(patient_type=n, role=role):
                    entry = self.entry("10", **{f"patient_type{n}": 1, f"em_{role}": 1})
                    self.assertEqual(self.rows([entry], ["10"])[0][1], expected)

    def test_zero_staff_day_still_contributes_to_month_and_no_cross_ward_leak(self):
        entries = [self.entry("10", patient_type5=3), self.entry("10", 2, em_rn=1),
                   self.entry("12", patient_type5=3, em_rn=2)]
        for channel in ("screen", "print", "excel"):
            rows = self.rows(entries, ["10", "28"], channel)
            self.assertEqual(rows, [["10", *([0] * 30), 107.14], ["28", *([0] * 31)]])

    def test_null_counters_and_half_up_rounding(self):
        # SUM ignores missing counts. 7 × 1.5 / 3 / (16 × 7) × 100 = 3.125.
        entry = self.entry("28", patient_type1=7, patient_type5=None, em_hn=None, em_rn=16)
        for channel in ("screen", "print", "excel"):
            row = self.rows([entry], ["28"], channel)[0]
            self.assertEqual((row[1], row[-1]), (3.13, 3.13))
