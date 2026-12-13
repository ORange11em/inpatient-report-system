"""Independent examples for the fiscal reports, using non-legacy shift keys."""
from calendar import monthrange
from datetime import date
from random import Random
from types import SimpleNamespace as Row
from unittest import TestCase

from app import reports
from app.occupancy import fiscal_year_months
from app.schemas import COUNTER_FIELDS


SHIFTS = {key: Row(legacy_shift_id=i) for i, key in enumerate((75, 93, 71), 1)}
WARDS = {key: Row(id=key, name=key) for key in ("A", "B")}


def entry(day, shift=1, ward="A", beds=20, **values):
    counts = dict.fromkeys(COUNTER_FIELDS, 0)
    counts.update(values)
    return Row(service_date=date.fromisoformat(day), ward_id=ward,
               shift_type_id=(75, 93, 71)[shift-1], amount_bed=beds, **counts)


def fiscal(kind, rows):
    return reports.fiscal_report(kind, rows, SHIFTS, WARDS, 2027)["rows"]


class Turnover(TestCase):
    def test_fiscal_boundaries_and_leap_year(self):
        self.assertEqual(fiscal_year_months(2027),
                         [(2026, 10), (2026, 11), (2026, 12)] + [(2027, i) for i in range(1, 10)])
        for year, days in [(2027, 365), (2028, 366)]:
            self.assertEqual(sum(monthrange(y, m)[1] for y, m in fiscal_year_months(year)), days)
        rows = [entry(day, pt_home=1) for day in
                ("2025-09-30", "2026-09-30", "2026-10-01", "2026-12-31",
                 "2027-01-01", "2027-02-28", "2027-09-30", "2027-10-01")]
        result = fiscal("turnover", rows)[0]
        self.assertEqual(result[1:6], [.05, None, .05, .05, .05])
        self.assertEqual(result[12:], [.05, .25, .05, 0])

    def test_discharge_categories_and_recalculated_total(self):
        a = entry("2026-11-01", beds=15, pt_home=10, pt_move_b=8, pt_send=6,
                  pt_dead=4, pt_non_voluntary=2, pt_ad=3, nb_home=99)
        b = entry("2026-11-01", ward="B", beds=10, pt_home=20)
        self.assertEqual([r[2] for r in fiscal("turnover", [a, b])], [2, 2, 2])
        b.pt_home = 5
        self.assertEqual([r[2] for r in fiscal("turnover", [a, b])], [2, .5, 1.4])

    def test_last_legacy_shift_per_ward_in_any_input_order(self):
        rows = [entry("2027-06-01", pt_home=5), entry("2027-06-30", 2, beds=22),
                entry("2027-06-30", 3, beds=25), entry("2027-06-01", ward="B", beds=10, pt_dead=2)]
        random = Random(2570)
        for _ in range(10):
            random.shuffle(rows)
            # A first snapshot would give 7/30 = .23. Latest is 7/35.
            self.assertEqual([r[9] for r in fiscal("turnover", rows)], [.2, .2, .2])

    def test_round_months_before_sum_and_divide_prior_by_twelve(self):
        rows = [entry(day, beds=8, pt_home=1) for day in
                ("2025-10-01", "2025-11-01", "2026-10-01", "2026-11-01")]
        self.assertEqual(fiscal("turnover", rows)[0][-3:], [.26, .26, .02])

    def test_zero_null_and_prior_only(self):
        for bed in (None, 0):
            self.assertIsNone(fiscal("turnover", [entry("2026-11-01", beds=bed, pt_home=1)])[0][2])
        self.assertEqual(fiscal("turnover", [entry("2026-11-01", nb_home=8)])[0][2], 0)
        self.assertEqual(fiscal("turnover", [entry("2026-09-30", pt_home=12)])[0][1:],
                         [None]*12 + [0, .6, .05])


class LengthOfStay(TestCase):
    def test_pt_days_opening_and_aggregate_across_wards(self):
        rows = [entry("2026-11-01", pt_on=10, pt_in=2, pt_home=1),
                entry("2026-11-01", 2, pt_on=91, pt_move=3, pt_dead=1, pt_move_b=1),
                entry("2026-11-02", pt_on=10, pt_send=1, pt_non_voluntary=1, pt_ad=1, nb_on=500),
                entry("2026-11-01", ward="B", pt_on=6, pt_move=1, pt_home=1)]
        self.assertEqual([r[2] for r in fiscal("los", rows)], [1.40, .86, 1.23])

    def test_missing_first_night_is_not_carried_from_another_month_or_ward(self):
        rows = [entry("2026-10-01", pt_on=10, pt_in=1, pt_home=1),
                entry("2026-11-02", pt_on=6, pt_in=1, pt_home=1),
                entry("2026-10-01", 2, ward="B", pt_on=100, pt_move=2, pt_ad=1)]
        a, b, total = fiscal("los", rows)
        # Legacy ward loop can reuse 10 and report 6/11. The total resets each month.
        self.assertEqual([a[2], a[-1], b[1], total[2]], [6, 3.45, 1.5, 6])

    def test_zero_admissions_zero_patient_days_and_no_records(self):
        a, b, total = fiscal("los", [
            entry("2026-10-01", pt_on=10),
            entry("2026-11-01", pt_in=1, pt_home=1),
            entry("2026-12-01", nb_in=20, nb_ad=1),
            entry("2027-01-01", pt_move=2)])
        self.assertEqual(a[1:5], [None, 0, None, 1])
        self.assertEqual(a[-1], .25)
        self.assertEqual(b[1:], [None]*13)
        self.assertEqual(total[1:], a[1:])

    def test_average_of_unrounded_months_including_month_without_admission(self):
        rows = [entry("2026-10-01", pt_in=8, pt_home=7),
                entry("2026-11-01", pt_in=8, pt_home=7),
                entry("2026-12-01", pt_on=10)]
        a = fiscal("los", rows)[0]
        self.assertEqual(a[1:4], [.13, .13, None])
        self.assertEqual(a[-1], .08)  # (.125 + .125 + 0) / 3
        self.assertEqual(fiscal("los", rows[:2])[0][-1], .13)
