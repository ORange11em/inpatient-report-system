"""Verify R13–R15 through HTTP using an isolated PostgreSQL cluster."""
import argparse
from pathlib import Path
import secrets
from urllib.parse import urlencode

from tests.run_daily_workflow import Client, checks
from tests.run_phase3_entries import sandbox

A, B = "หอสมมติ A", "หอสมมติ B"
TOTAL = "รวมทุกหอที่เลือก"
PRESSURE = [
    ("10", "2027-09-30", 50, 1), ("10", "2027-10-01", 0, 0),
    ("10", "2027-11-30", 1, 40), ("10", "2028-02-01", 0, 5),
    ("10", "2028-02-29", 2, 10), ("10", "2028-09-30", 1, 15),
    ("10", "2028-10-01", 50, 1), ("11", "2027-10-01", 0, 0),
    ("11", "2027-11-01", 2, 20), ("11", "2028-10-01", 0, 0),
]
READMISSION = [
    ("10", "2027-09-01", 91, 1), ("10", "2027-10-01", 0, 0),
    ("10", "2027-11-01", 1, 8), ("10", "2028-02-01", 0, 20),
    ("10", "2028-09-01", 2, 32), ("10", "2028-10-01", 91, 1),
    ("11", "2027-11-01", 2, 12), ("11", "2028-02-01", 0, 0),
    ("11", "2028-09-01", 1, 8), ("11", "2028-10-01", 0, 0),
]


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    wards = {w["legacy_code"]: w["id"] for w in admin.call("GET", "/wards")}
    afternoon = next(s["id"] for s in admin.call("GET", "/shifts") if s["legacy_shift_id"] == 3)
    for i, (code, day, cases, risk) in enumerate(reversed(PRESSURE)):
        entry = admin.call("POST", "/entries", dict(ward_id=wards[code], service_date=day,
            shift_type_id=afternoon, amount_bed=30,
            pressure=dict(stage2_4_cases=cases, at_risk_patient_days=risk)), 201)
        if i % 2:
            admin.call("POST", "/entries/" + entry["id"] + "/confirm",
                       {"expected_version": entry["version"]})
    for code, month, readmit, discharged in reversed(READMISSION):
        admin.call("PUT", f"/indicators/readmission/{wards[code]}/{month}",
                   dict(readmit_count=readmit, discharge_count=discharged), 204)
    auth = dict(username="phase9_reader", password="A9!" + secrets.token_urlsafe(24))
    admin.call("POST", "/admin/users", dict(**auth, ward_roles=[
        dict(ward_id=wards["10"], role_code="report_reader")]), 201)
    reader = Client(origin).login(auth)
    anon = Client(origin)

    def fetch(kind, channel="screen", actor=admin, expected=200, **params):
        params.setdefault("selected", "2028-02-19" if kind == "pressure-detail" else "2028-09-30")
        return actor.call("GET", f"/reports/summary/{kind}?" + urlencode(dict(channel=channel, **params)),
                          expected=expected)

    def counts(numerator, denominator):
        return dict(numerator=numerator, denominator=denominator)

    expected = {
        "pressure": [
            [A, None, 25, None, None, 133.33, *([None] * 6), 66.67, 57.14],
            [B, None, 100, *([None] * 10), 100],
            [TOTAL, None, 50, None, None, 133.33, *([None] * 6), 66.67, 66.67],
        ],
        "readmission": [
            [A, None, 12.5, None, None, 0, *([None] * 6), 6.25, 5],
            [B, None, 16.67, *([None] * 9), 12.5, 15],
            [TOTAL, None, 15, None, None, 0, *([None] * 6), 7.5, 7.5],
        ],
    }
    for channel in ("screen", "print", "excel"):
        for kind, expected_rows in expected.items():
            data = fetch(kind, channel)
            assert data["columns"] == [
                "หอผู้ป่วย", "10/2570", "11/2570", "12/2570",
                *[f"{month:02}/2571" for month in range(1, 10)], "รวมปี",
            ]
            assert data["rows"] == expected_rows, (kind, channel, data["rows"])
            meta = data["indicator_rows"]
            assert [r["ward_id"] for r in meta] == [wards["10"], wards["11"], None]
            monthly = meta[0]["counts"]
            assert monthly[0] == counts(0, 0) and monthly[2] is None
            assert meta[-1]["counts"][-1] == (counts(6, 90) if kind == "pressure" else counts(6, 80))
            scoped = fetch(kind, channel, reader, status="confirmed")
            assert scoped["rows"] == [expected_rows[0], [TOTAL, *expected_rows[0][1:]]]
            assert [r["ward_id"] for r in scoped["indicator_rows"]] == [wards["10"], None]
            assert scoped["indicator_rows"][0] == meta[0]
            assert scoped["indicator_rows"][1]["counts"] == monthly
            only_zero_base = fetch(kind, channel, selected="2029-09-30", ward_id=wards["11"])
            assert all(r[1:] == [None] * 13 for r in only_zero_base["rows"])
            assert only_zero_base["indicator_rows"][0]["counts"][0] == counts(0, 0)
            empty = fetch(kind, channel, selected="2030-09-30", ward_id=wards["11"])
            assert all(r["counts"] == [None] * 13 for r in empty["indicator_rows"])

        detail = fetch("pressure-detail", channel, reader, ward_id=wards["10"])
        assert [r[1] for r in detail["rows"]] == [
            *[f"2028-02-{day:02}" for day in range(1, 30)], "รวมเดือน",
        ]
        assert detail["rows"][0][2:] == [0, 5, 0, "บันทึกแล้ว"]
        assert detail["rows"][27][2:] == [None, None, None, "ยังไม่บันทึก"]
        assert detail["rows"][28][2:] == [2, 10, 200, "บันทึกแล้ว"]
        assert detail["rows"][-1][2:] == [2, 15, 133.33, "รวมเดือน"]
        october = fetch("pressure-detail", channel, selected="2027-10-15", ward_id=wards["11"])
        assert len(october["rows"]) == 32
        assert october["rows"][0][2:] == [0, 0, None, "บันทึกแล้ว"]
        assert october["rows"][-1][2:] == [0, 0, None, "รวมเดือน"]
        multi = fetch("pressure-detail", channel)
        assert multi["rows"][-1] == [TOTAL, "รวมเดือน", 2, 15, 133.33, "รวมเดือน"]
        for kind in (*expected, "pressure-detail"):
            fetch(kind, channel, reader, 403, ward_id=wards["11"])
            fetch(kind, channel, anon, 401)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    with sandbox(parser.parse_args().pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS Phase 9 HTTP assertions", len(checks))
