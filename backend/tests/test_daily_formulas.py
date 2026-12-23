"""Fixed PHP-derived examples shared with the UI. No report totals used as oracles."""
import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

from app.reports import closing_count, summarize
from app.schemas import COUNTER_FIELDS

CASES = json.loads(Path(__file__).with_name("daily_formula_cases.json").read_text())


class DailyFormulas(TestCase):
    def test_both_groups_independently(self):
        for case in CASES:
            for group, other in (("pt", "nb"), ("nb", "pt")):
                with self.subTest(case=case["id"], group=group):
                    values = dict.fromkeys(COUNTER_FIELDS, 0)
                    values.update({f"{group}_{k}": v for k, v in case["input"].items()})
                    values.update({other + "_on": 51, other + "_dead": 2, other + "_ad": 8})
                    row = SimpleNamespace(**values, ward_id="A", service_date=date(2028, 2, 29), amount_bed=20)
                    totals = summarize([row], {}, opening="all")
                    opening, received, nursing, paid, closing, days, carry = case["expected"]
                    for key, value in zip(("on", "received", "paid", "closing", "days"),
                                          (opening, received, paid, closing, days)):
                        self.assertEqual(totals[f"{group}_{key}"], value)
                    if group == "pt":
                        self.assertEqual(totals["pt_nursing"], nursing)
                    self.assertEqual(closing_count(row, group), carry)
                    self.assertEqual(closing_count(row, other), 49)
                    self.assertEqual(totals[other + "_days"], 57)
