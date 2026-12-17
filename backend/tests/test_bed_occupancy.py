"""R08 independent denominator, completeness and rounding cases."""
from dataclasses import replace
from datetime import date
from unittest import TestCase
from uuid import uuid4

from app.occupancy import (compute_month, compute_total_series, compute_year_summary,
                           fiscal_year_months)
from tests.test_occupancy import make_row, WARD_A, WARD_B


def june(ward, code, beds, patients):
    return [replace(make_row(ward, code, 1, shift, shift, beds, patients),
                    service_date=date(2027, 6, day))
            for day in range(1, 31) for shift in (1, 2, 3)]


def total(rows, count):
    return compute_total_series(rows, [(2027, 6)], {1}, 3, count)[0][0]


class BedOccupancy(TestCase):
    def test_half_up_without_rounding_before_average(self):
        rows = june(WARD_A, "10", 80, 0)
        rows[0] = replace(rows[0], pt_ad=3)
        month = compute_month(rows, 2027, 6, {1}, 3)
        self.assertEqual(month.bed_rate, .13)  # 3*100/(30*80)
        self.assertEqual(total(rows, 1).bed_rate, .13)
        self.assertEqual(compute_year_summary([month]).average, .13)
        other = replace(month, month=4, patient_day=6, bed_rate=.25)
        zero = replace(month, month=9, patient_day=0, bed_rate=0)
        self.assertEqual(compute_year_summary([month, other, zero]).average, .13)

    def test_missing_shifts_days_and_no_records(self):
        rows = june(WARD_A, "10", 20, 15)
        for shift in (1, 2, 3):
            sparse = [r for r in rows if not (r.service_date.day == 1 and r.shift_id == shift)]
            m = total(sparse, 1)
            self.assertEqual((m.num_record, m.num_all_record, m.complete), (89, 90, False))
            self.assertEqual(m.patient_day, 435 if shift == 1 else 450)
        self.assertEqual(total(rows[3:], 1).num_record, 87)
        self.assertFalse(total(rows[45:], 1).complete)
        self.assertIsNone(total([], 1).bed_rate)
        self.assertEqual(total(june(WARD_A, "10", 20, 0), 1).bed_rate, 0)

    def test_three_wards_and_exclusion_only_from_beds(self):
        rows = june(WARD_A, "10", 20, 15) + june(WARD_B, "11", 10, 5)
        self.assertEqual(total(rows, 2).bed_rate, 66.67)
        self.assertFalse(total(rows, 3).complete)
        for code in ("12", "13", "16", "28"):
            c = june(uuid4(), code, 5, 3)
            partial = total(rows + c[:1], 3)
            self.assertEqual((partial.patient_day, partial.num_record, partial.num_all_record,
                              partial.complete), (603, 181, 270, False))
            self.assertEqual(partial.amount_bed, 35 if code == "28" else 30)
            complete = total(rows + c, 3)
            self.assertTrue(complete.complete)
            self.assertEqual(complete.bed_rate, 65.71 if code == "28" else 76.67)

    def test_variable_beds_do_not_depend_on_import_order(self):
        a = june(WARD_A, "10", 20, 10)
        b = june(WARD_B, "11", 10, 6)
        rows = [replace(r, amount_bed=25) if r.service_date.day > 15 else r for r in a] + b
        for ordered in (rows, rows[::-1], sorted(rows, key=lambda r: -r.shift_id)):
            m = total(ordered, 2)
            self.assertEqual((m.patient_day, m.amount_bed, m.bed_rate), (480, 35, 45.71))
        # PHP GROUP BY can return the opening beds, which would yield 53.33.
        self.assertEqual(total(a+b, 2).bed_rate, 53.33)

    def test_missing_basis_is_not_zero_occupancy(self):
        for beds in (None, 0):
            month = compute_month(june(WARD_A, "10", beds, 10), 2027, 6, {1}, 3)
            self.assertTrue(month.complete)
            self.assertEqual(month.amount_bed, beds)
            self.assertIsNone(month.bed_rate)
            self.assertIsNone(compute_year_summary([month]).average)
        self.assertEqual(total(june(WARD_A, "10", 20, 22), 1).bed_rate, 110)

    def test_no_eligible_wards_and_fiscal_day_counts(self):
        for year, expected, february in [(2027, 1095, 84), (2028, 1098, 87)]:
            months, summary = compute_total_series([], fiscal_year_months(year), {1}, 3, 1)
            self.assertEqual([m.num_all_record for m in months[:5]], [93, 90, 93, 93, february])
            self.assertEqual(summary.sum_all_record, expected)
            self.assertFalse(summary.complete)
            self.assertIsNone(summary.average)
        self.assertFalse(total([], 0).complete)
