"""Offline R09 check based on backend/tests/run_report_parity.py at 7ef7286."""
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.reports import productivity_report
from app.schemas import COUNTER_FIELDS


def main():
    fields = dict.fromkeys(COUNTER_FIELDS, 0)
    fields.update(patient_type5=9, patient_type4=9, em_hn=3, em_rn=6, em_tn=3, em_pn=3, em_aid=3)
    entry = SimpleNamespace(ward_id="x", service_date=date(2026, 11, 1),
                            shift_type_id=1, amount_bed=20, **fields)
    shifts = {1: SimpleNamespace(legacy_shift_id=1)}
    differences = 0
    for code, printed, month in [("10", 35.71, 35.71), ("12", 57.14, 57.14),
                                 ("13", 57.14, 57.14), ("28", 35.71, 57.14)]:
        wards = {"x": SimpleNamespace(id="x", name=code, legacy_code=code)}
        for channel in ("screen", "print", "excel"):
            expected = (46.43, month) if channel == "screen" else (printed, printed)
            table = productivity_report([entry], shifts, wards, entry.service_date, channel)
            row = table["rows"][0]
            actual = row[1], row[-1]
            if actual != expected:
                differences += 1
                print(f"{code} {channel} expected {expected}, observed {actual}")
    print(f"R09 differences: {differences}/12")
    return int(bool(differences))


if __name__ == "__main__":
    sys.exit(main())
