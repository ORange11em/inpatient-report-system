"""Test R06–R08 with temporary PostgreSQL and HTTP only. Run with --pg-bin PATH."""
import argparse
import asyncio
from pathlib import Path
import secrets
from uuid import UUID, uuid4

import asyncpg

from tests.bed_fixtures import variants
from tests.run_daily_workflow import Client, checks
from tests.run_phase3_entries import sandbox, sql


async def load_fixture(url, rows, wards, shifts):
    db = await asyncpg.connect(url)
    try:
        async with db.transaction():
            uid = await db.fetchval("SELECT user_id FROM user_global_roles WHERE role_code='system_admin'")
            await db.execute("DELETE FROM daily_entries")
            await db.copy_records_to_table(
                "daily_entries",
                columns=("id", "created_by", "updated_by", "ward_id", "service_date", "shift_type_id",
                         "status", "amount_bed", "pt_on", "pt_in", "pt_move", "pt_home", "pt_move_b",
                         "pt_send", "pt_dead", "pt_non_voluntary", "pt_ad"),
                records=[(uuid4(), uid, uid, UUID(wards[w]), day, shifts[s],
                          "confirmed" if status else "unconfirmed", *fields)
                         for w, day, s, status, *fields in rows],
            )
    finally:
        await db.close()


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    wards = {w["legacy_code"]: w["id"] for w in admin.call("GET", "/wards")}
    shifts = {s["legacy_shift_id"]: s["id"] for s in admin.call("GET", "/shifts")}
    assert all(key != value for key, value in shifts.items())
    a, b = wards["10"], wards["11"]

    def actor(name, scope, role="report_reader"):
        auth = dict(username="phase6_" + name, password="A9!" + secrets.token_urlsafe(20))
        admin.call("POST", "/admin/users", {
            **auth, "global_role": "auditor" if name == "audit" else None,
            "ward_roles": [dict(ward_id=w, role_code=role) for w in scope],
        }, 201)
        return Client(origin).login(auth)

    reader = actor("reader", [a])
    recorder = actor("recorder", [b], "ward_recorder")
    multi = actor("multi", [a, b])
    auditor = actor("audit", [])
    occupancy = "/reports/occupancy?fiscal_year_end=2027"

    def reports(client=admin, status="all", channel="screen"):
        args = f"?selected=2027-09-30&status={status}&channel={channel}"
        return (client.call("GET", "/reports/summary/turnover" + args)["rows"],
                client.call("GET", "/reports/summary/los" + args)["rows"],
                client.call("GET", occupancy + "&status=" + status))

    for label, rows in variants():
        asyncio.run(load_fixture(url, rows, wards, shifts))
        turnover, los, occ = reports()
        if label == "forward":
            baseline = turnover, los, occ
            assert baseline == reports(multi) == reports(channel="print") == reports(channel="excel")
            assert occ["formula_id"] == "legacy_monthly_temporary_v1"
            assert [r[2] for r in turnover] == [1.5, 2, 1.67]
            assert [r[2] for r in los] == [10, 6, 8.57]
            assert [r[9] for r in turnover] == [.2, .2, .2]
            assert turnover[-1][-3:] == [3.76, .30, .02]
            assert [w["months"][1]["bed_rate"] for w in [*occ["wards"], occ["total"]]] == [75, 50, 66.67]
            assert occ["wards"][0]["months"][6]["bed_rate"] == .13
            assert occ["wards"][0]["previous_fiscal_year"]["average"] == .13
            assert occ["total"]["fiscal_year"]["average"] == 49.56
            assert occ["total"]["months"][8]["bed_rate"] == 45.71
            for client, expected, denied in ((reader, 75, b), (recorder, 50, a)):
                t, l, o = reports(client)
                assert len(t) == len(l) == 2 and len(o["wards"]) == 1
                assert t[0][1:] == t[1][1:] and l[0][1:] == l[1][1:]
                assert o["total"]["months"][1]["bed_rate"] == expected
                for kind in ("turnover", "los"):
                    client.call("GET", f"/reports/summary/{kind}?selected=2027-09-30&ward_id={denied}", expected=403)
            t, l, o = reports(auditor)
            assert len(t) == len(l) == 1 and not o["wards"]
            assert not o["total"]["fiscal_year"]["complete"]
            t, l, o = reports(status="confirmed")
            assert t[0][11] == .2 and o["wards"][0]["months"][10]["amount_bed"] == 25
            assert o["total"]["months"][10]["num_record"] == 184
            assert not o["total"]["fiscal_year"]["complete"]
            t, l, o = reports(status="unconfirmed")
            assert t[0][11] == 0 and l[0][11] is None
            assert o["total"]["months"][10]["num_record"] == 2
            assert o["total"]["months"][10]["patient_day"] == 0
            admin.call("GET", occupancy + "&status=invalid", expected=422)
            asyncio.run(sql(url, "UPDATE shift_types SET is_active=false WHERE legacy_shift_id=3"))
            assert reports() == baseline
            asyncio.run(sql(url, "UPDATE shift_types SET is_active=true WHERE legacy_shift_id=3"))
        elif label == "partial":
            assert occ["total"]["fiscal_year"]["num_month"] == 6
            assert occ["total"]["months"][8]["num_record"] == 178
        elif label == "sparse":
            assert los[1][2] == 6 and los[1][-1] == 3.45
        else:
            assert (turnover, los, occ) == baseline, label

    item = admin.call("POST", "/entries", dict(ward_id=a, service_date="2027-01-01",
                       shift_type_id=shifts[1], amount_bed=25, pt_on=10, pt_in=1, pt_home=1), 201)
    path = "/entries/" + item["id"]
    confirmed = admin.call("POST", path + "/confirm", {"expected_version": item["version"]})
    assert reports(reader, "confirmed")[0][0][4] == .04
    admin.call("POST", path + "/return", dict(expected_version=confirmed["version"], reason="ตรวจซ้ำ"))
    assert reports(reader, "confirmed")[0][0][4] is None
    assert reports(reader, "unconfirmed")[2]["total"]["months"][3]["patient_day"] == 10


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    with sandbox(parser.parse_args().pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS Phase 6 HTTP assertions", len(checks))
