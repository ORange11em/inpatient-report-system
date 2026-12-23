"""R09 on an isolated PostgreSQL cluster. Run from backend with --pg-bin PATH."""
import argparse
import asyncio
from pathlib import Path
import secrets
from urllib.parse import urlencode

from tests.run_daily_workflow import Client, checks
from tests.run_phase3_entries import sandbox, sql


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    asyncio.run(sql(url, """
        UPDATE wards SET is_active = legacy_code IN ('10','12','13','22','28'),
                         name = 'QA ' || legacy_code, display_order = legacy_code::int
        WHERE legacy_code IS NOT NULL
    """))
    wards = {w["legacy_code"]: w["id"] for w in admin.call("GET", "/wards")}
    shifts = {s["legacy_shift_id"]: s["id"] for s in admin.call("GET", "/shifts")}
    auth = dict(username="phase7_reader", password="A9!" + secrets.token_urlsafe(24))
    admin.call("POST", "/admin/users", dict(**auth, ward_roles=[
        dict(ward_id=wards["28"], role_code="report_reader")]), 201)
    reader = Client(origin).login(auth)
    path = "/reports/summary/productivity?"

    def create(code, day, shift, **fields):
        return admin.call("POST", "/entries", dict(ward_id=wards[code], service_date=day,
                          shift_type_id=shifts[shift], amount_bed=20, **fields), 201)

    # The two-day reference in docs/productivity-report-parity.md.
    for code in ("10", "12", "13", "28"):
        for shift in (1, 2, 3):
            create(code, "2026-11-01", shift, patient_type5=3, patient_type4=2,
                   patient_type3=1, patient_type2=1, patient_type1=1,
                   em_hn=1, em_rn=2, em_tn=1, em_pn=1, em_aid=1)
            create(code, "2026-11-30", shift, patient_type5=1, patient_type4=4,
                   patient_type3=2, patient_type2=1, em_hn=1, em_rn=2)

    # Different workloads by status, an incomplete day and adjacent months.
    entry = create("28", "2028-02-29", 1, patient_type5=3, em_hn=1)
    admin.call("POST", "/entries/" + entry["id"] + "/confirm", {"expected_version": entry["version"]})
    create("28", "2028-02-29", 2, patient_type4=3, em_rn=2)
    for day in ("2028-01-31", "2028-03-01"):
        create("28", day, 1, patient_type5=30, em_hn=1)

    for channel in ("screen", "print", "excel"):
        query = urlencode(dict(selected="2026-11-15", channel=channel))
        result = admin.call("GET", path + query)
        assert result["columns"] == ["หอผู้ป่วย", *map(str, range(1, 31)), "รวมเดือน (%)"]
        rows = result["rows"]
        assert [r[0] for r in rows] == ["QA 10", "QA 12", "QA 13", "QA 28"]
        for name, *values in rows:
            if channel == "screen":
                expected = (48.81, 89.68, 52.91 if name == "QA 10" else 76.72)
            elif name in ("QA 12", "QA 13"):
                expected = (55.95, 118.25, 76.72)
            else:
                expected = (38.10, 82.54, 52.91)
            assert values == [expected[0], *([0] * 28), *expected[1:]], (channel, name)
        assert reader.call("GET", path + query)["rows"] == [rows[-1]]
        reader.call("GET", path + query + "&ward_id=" + wards["10"], expected=403)
        assert admin.call("GET", path + query + "&ward_id=" + wards["22"])["rows"] == []
        for status, screen, document in (
            ("all", [92.86, 114.29], 71.43),
            ("confirmed", [171.43, 171.43], 107.14),
            ("unconfirmed", [53.57, 85.71], 53.57),
        ):
            query = urlencode(dict(selected="2028-02-01", channel=channel, status=status, ward_id=wards["28"]))
            values = screen if channel == "screen" else [document, document]
            assert reader.call("GET", path + query)["rows"] == [["QA 28", *([0] * 28), *values]]
    admin.call("GET", path + "selected=2026-11-01&channel=invalid", expected=422)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    with sandbox(parser.parse_args().pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS R09 HTTP assertions", len(checks))
