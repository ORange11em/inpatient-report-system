"""Fixed examples for the five daily and monthly reports."""
from datetime import date
from types import SimpleNamespace
from unittest import TestCase

from app.reports import census_report
from app.schemas import COUNTER_FIELDS


DAY = date(2028, 2, 29)
SHIFTS = {20: SimpleNamespace(legacy_shift_id=1, display_name="ดึก"),
          30: SimpleNamespace(legacy_shift_id=2, display_name="เช้า"),
          10: SimpleNamespace(legacy_shift_id=3, display_name="บ่าย")}
WARDS = {"a": SimpleNamespace(name="หอสมมติ A", report_group=1, legacy_code="10"),
         "b": SimpleNamespace(name="หอสมมติ B", report_group=2, legacy_code="12"),
         "c": SimpleNamespace(name="หอสมมติ C", report_group=1, legacy_code="11")}


def row(shift, ward="a", day=DAY, beds=30, **fields):
    return SimpleNamespace(ward_id=ward, shift_type_id=shift, service_date=day,
                           amount_bed=beds, status="confirmed",
                           **(dict.fromkeys(COUNTER_FIELDS, 0) | fields))


def report(kind, entries, channel="screen", start=DAY, end=DAY):
    result = census_report(kind, entries, SHIFTS, WARDS, start, end, channel)
    return [dict(zip(result["columns"], cells, strict=True)) for cells in result["rows"]]


class PhaseFiveReports(TestCase):
    def test_r01_daily_stock_and_flows_in_all_three_channels(self):
        entries = [
            row(20, pt_on=20, pt_in=5, pt_move=2, pt_home=3, pt_ad=1, nb_on=5, nb_move_b=1, nb_ad=2),
            row(30, pt_on=24, pt_in=4, pt_move=1, pt_home=6, pt_ad=2, nb_on=4, nb_dead=1),
            row(10, pt_on=23, pt_in=3, pt_move=2, pt_home=4, nb_on=3, nb_in=1, nb_non_voluntary=1),
        ]
        for channel in ("screen", "print", "excel"):
            result = report("daily", entries, channel)
            total = result[-1]
            self.assertEqual([item["คงเหลือ PT"] for item in result], [24, 23, 24, 24])
            self.assertEqual([total[key] for key in ("คงพยาบาล PT", "รับใหม่ PT", "รับย้าย PT",
                                                     "รวมจำหน่าย PT", "A&D Same day PT", "Patient Day PT")],
                             [20, 12, 5, 13, 3, 27])
            self.assertEqual([total[key] for key in ("รวมจำหน่าย NB", "คงเหลือ NB", "Patient Day NB")],
                             [3, 3, 5])
        self.assertEqual(report("daily", []), [])
        self.assertEqual(report("daily", entries[1:2])[-1]["คงพยาบาล PT"], 24)

    def test_r01_distinguishes_zero_beds_from_a_missing_snapshot(self):
        for beds in (None, 0):
            with self.subTest(beds=beds):
                total = report("daily", [row(20, beds=20, pt_on=12), row(10, beds=beds, pt_on=12)])[-1]
                self.assertEqual(total["เตียง"], beds)
                self.assertIsNone(total["ครองเตียง (%)"])
                self.assertIsNone(total["จำหน่ายต่อเตียง"])
                self.assertIsNone(total["ช่วงเตียงว่าง"])

    def test_r02_totals_use_one_opening_per_ward(self):
        entries = [
            row(20, pt_on=20, pt_in=5, nb_on=8, em_rn=4),
            row(20, "b", pt_on=10, pt_home=3, nb_on=1, em_rn=2),
            row(30, pt_on=25, pt_home=2, nb_on=8, nb_send=2, em_rn=3),
        ]
        for channel in ("screen", "print", "excel"):
            result = report("daily-all", entries, channel)
            total = result[-1]
            self.assertEqual(len(result), 4)
            self.assertEqual([total[key] for key in ("คงพยาบาล PT", "คงพยาบาล NB", "รวมรับ PT",
                                                     "รวมจำหน่าย PT", "คงเหลือ PT", "คงเหลือ NB", "RN")],
                             [30, 9, 5, 5, 30, 7, 9])
            self.assertIsNone(total["Productivity (%)"])
        self.assertEqual(report("daily-all", entries[:2])[-1]["คงเหลือ PT"], 32)

    def test_r03_uses_tail_beds_for_every_shift_total_even_when_null(self):
        earlier = date(2028, 2, 1)
        records = [row(20, day=earlier, beds=20, pt_on=9, pt_ad=1),
                   row(30, day=earlier, beds=23, pt_on=9, pt_in=2, pt_home=1),
                   row(20, beds=24, pt_on=10, pt_home=2),
                   row(10, beds=25, pt_on=8, pt_in=1, pt_ad=1)]
        for channel in ("screen", "print", "excel"):
            totals = {r["เวร"]: r for r in report("monthly", records, channel, earlier)
                      if r["เวร"].startswith(("รวมเวร", "รวมเดือน"))}
            self.assertEqual([value["เตียง"] for value in totals.values()], [25] * 4)
            self.assertEqual(totals["รวมเวรดึก"]["เฉลี่ยนอน PT"], 9)
            self.assertEqual(totals["รวมเวรเช้า"]["เฉลี่ยนอน PT"], 5)
            self.assertEqual(totals["รวมเดือน"]["Patient Day PT"], 21)
        records[-1].amount_bed = None
        totals = [r for r in report("monthly", records, start=earlier) if r["เวร"].startswith("รวมเวร")]
        self.assertTrue(all(r["เตียง"] is None and r["ครองเตียง (%)"] is None for r in totals))

    def test_r04_total_uses_closing_and_the_eligible_ward_bed_basis(self):
        entries = [row(20, beds=20, pt_on=10, pt_home=2, pt_ad=3, nb_on=3, nb_move_b=1),
                   row(10, "b", beds=10, pt_in=5, pt_home=2, pt_ad=1)]
        for channel in ("screen", "print", "excel"):
            a, b, total = report("census-day", entries, channel)
            self.assertEqual([a["ครองเตียง (%)"], b["ครองเตียง (%)"]], [55, 40])
            self.assertEqual(total["เตียง"], 30)
            self.assertEqual(total["ครองเตียง (%)"], 55)
            self.assertEqual(total["จำหน่ายต่อเตียง"], .2)
            self.assertEqual(total["ช่วงเตียงว่าง"], 1.25)
            self.assertEqual(total["รวมจำหน่าย NB"], 1)
            self.assertEqual(b["คงพยาบาล PT"], 0)

    def test_r05_calendar_span_and_group_totals(self):
        # 31 December days + 31 January days + 29 February days.
        start = date(2027, 12, 1)
        records = [
            row(20, day=date(2027, 12, 31), beds=20, pt_on=10, nb_on=3),
            row(20, "b", beds=20, pt_on=25, nb_on=3),
            row(10, beds=25, pt_on=10, pt_in=56, pt_home=10, pt_ad=5),
        ]
        for channel in ("screen", "print", "excel"):
            a, b, group1, group2, total = report("census-month", records, channel, start)
            self.assertEqual([r["หอผู้ป่วย"] for r in (group1, group2)],
                             ["รวมหอกลุ่ม 1", "รวมหอกลุ่ม 2"])
            self.assertEqual([total[key] for key in ("เตียง", "ยกมา PT", "ยกไป PT", "Patient Day PT",
                                                     "เฉลี่ยนอน PT", "ครองเตียง (%)")],
                             [45, 35, 81, 86, .95, 3.78])
            self.assertEqual(a["ยกไป PT"], 56)
            self.assertEqual(b["ยกไป PT"], 25)
        self.assertEqual(report("census-month", [], start=start), [])

    def test_r05_one_month_uses_calendar_days_including_leap_day(self):
        for year, month, days in ((2027, 2, 28), (2028, 2, 29), (2028, 4, 30), (2028, 1, 31)):
            start, end = date(year, month, 1), date(year, month, days)
            cells = report("census-month", [row(20, day=end, pt_on=days)], start=start, end=end)[0]
            self.assertEqual(cells["เฉลี่ยนอน PT"], 1)

    def test_r05_two_month_and_full_leap_year_ranges(self):
        for start, end, days in ((date(2028, 1, 1), date(2028, 2, 29), 60),
                                 (date(2028, 1, 1), date(2028, 12, 31), 366)):
            with self.subTest(start=start, end=end):
                cells = report("census-month", [row(20, day=end, pt_on=days, nb_on=days*2)],
                               start=start, end=end)[0]
                self.assertEqual(cells["เฉลี่ยนอน PT"], 1)
                self.assertEqual(cells["เฉลี่ยนอน NB"], 2)
