"""Exercise R10–R12 over HTTP on a temporary PostgreSQL cluster."""
import argparse
from pathlib import Path
import secrets
from urllib.parse import urlencode

from tests.run_daily_workflow import Client, checks
from tests.run_phase3_entries import sandbox

CODES = ("obs", "nb", "gyn", "surg", "med", "psych", "skin", "ped",
         "ortho", "eye", "ent", "dent", "neuro_surg")
A, B = "หอสมมติ A", "หอสมมติ B"
TOTAL = "รวมทุกหอที่เลือก"


def entries():
    def specialties(normal, special):
        return [dict(specialty_code=code, category_code=category, count_value=offset + step * i)
                for i, code in enumerate(CODES, 1) for category, offset, step in
                (("n", 0, normal), ("s", special, 1))]

    return [
        ("10", "2026-10-01", 1, True, dict(pt_on=8, nb_on=2, em_hn=1, em_rn=3, em_tn=1, em_aid=2)),
        ("10", "2026-10-01", 3, False, dict(pt_on=11, pt_in=2, pt_move=3, pt_home=2, pt_move_b=1,
            pt_send=1, pt_dead=1, pt_non_voluntary=1, pt_ad=1, nb_on=3, nb_ad=6,
            specialties=specialties(1, 20))),
        ("11", "2026-10-01", 3, True, dict(pt_on=6, nb_on=1, em_pn=3, em_aid=1,
            specialties=specialties(2, 40))),
        ("11", "2026-10-02", 1, False, {}),
        ("10", "2026-10-02", 2, False, dict(pt_on=20, nb_on=4)),
        ("10", "2026-11-01", 1, True, dict(pt_on=7, em_aid=1)),
        ("11", "2026-12-01", 1, True, dict(em_hn=2)),
        ("11", "2027-02-01", 1, False, {}),
        ("10", "2026-09-30", 1, True, dict(pt_on=100, em_hn=100)),
        ("10", "2027-10-01", 1, True, dict(pt_on=100, em_rn=100)),
    ]


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    wards = {w["legacy_code"]: w["id"] for w in admin.call("GET", "/wards")}
    shifts = {s["legacy_shift_id"]: s["id"] for s in admin.call("GET", "/shifts")}
    auth = dict(username="phase8_reader", password="A9!" + secrets.token_urlsafe(24))
    admin.call("POST", "/admin/users", dict(**auth, ward_roles=[
        dict(ward_id=wards["10"], role_code="report_reader")]), 201)
    reader = Client(origin).login(auth)
    for code, day, shift, confirmed, fields in reversed(entries()):
        item = admin.call("POST", "/entries", dict(ward_id=wards[code], service_date=day,
            shift_type_id=shifts[shift], amount_bed=30, **fields), 201)
        if confirmed:
            admin.call("POST", "/entries/" + item["id"] + "/confirm",
                       {"expected_version": item["version"]})

    def fetch(kind, channel, actor=admin, expected=200, **params):
        params.setdefault("selected", "2026-10-01" if kind == "specialty" else "2027-09-30")
        return actor.call("GET", f"/reports/summary/{kind}?" + urlencode(dict(channel=channel, **params)),
                          expected=expected)

    for channel in ("screen", "print", "excel"):
        result = fetch("specialty", channel)
        rows = result["rows"]
        assert result["columns"][5:-1] == [code.upper() for code in CODES]
        idx = {tuple(row[:3]): row[3:] for row in rows}
        assert len(idx) == len(rows)
        assert [r[:3] for r in rows if r[1] == "2026-10-02" and r[0] != TOTAL] == [
            [ward, "2026-10-02", label] for ward in (A, B) for label in ("สามัญ", "พิเศษ")]
        for label, values in (("สามัญ", list(range(3, 40, 3))), ("พิเศษ", list(range(62, 87, 2)))):
            assert idx[TOTAL, "2026-10-01", label] == [16, 4, *values, sum(values)], idx[TOTAL, "2026-10-01", label]
            assert idx[TOTAL, "รวม", label] == [36, 8, *values, sum(values)]
        scoped = fetch("specialty", channel, reader)
        assert {row[0] for row in scoped["rows"]} == {A}
        filtered = fetch("specialty", channel, status="confirmed", ward_id=wards["10"])["rows"]
        assert filtered[0][3:] == [8, 2, *([0] * 14)]
        span = fetch("specialty", channel, through="2026-11-01")["rows"]
        assert next(r for r in span if r[:3] == [TOTAL, "2026-10", "สามัญ"])[3:] == idx[TOTAL, "2026-10-01", "สามัญ"]
        assert next(r for r in span if r[:3] == [A, "2026-11", "สามัญ"])[3:] == [0] * 16

        for kind, expected_rows, confirmed, pending in [
            ("skill-mix", [(80, 0, 0, 80), (0, 0, 100, 40), (50, 0, 100, 60)], 80, 0),
            ("nursing-hours", [(5.25, 1, 0, 3.27), (0, 0, 0, 0), (8.75, 1, 0, 5.13)], 5.25, 0),
        ]:
            table = fetch(kind, channel)
            assert table["columns"] == ["หอผู้ป่วย", "10/2569", "11/2569", "12/2569",
                *[f"{m:02}/2570" for m in range(1, 10)], "รวมปี"]
            assert [r[0] for r in table["rows"]] == [A, B, TOTAL]
            for row, (october, november, december, year) in zip(table["rows"], expected_rows, strict=True):
                assert row[1:] == [october, november, december, *([0] * 9), year], (channel, kind, row)
            for status, expected in (("confirmed", confirmed), ("unconfirmed", pending)):
                scoped_rows = fetch(kind, channel, reader, status=status)["rows"]
                assert [r[0] for r in scoped_rows] == [A, TOTAL]
                assert [r[1] for r in scoped_rows] == [expected, expected]
        for kind in ("specialty", "skill-mix", "nursing-hours"):
            fetch(kind, channel, reader, 403, ward_id=wards["11"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    with sandbox(parser.parse_args().pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS Phase 8 HTTP assertions", len(checks))
