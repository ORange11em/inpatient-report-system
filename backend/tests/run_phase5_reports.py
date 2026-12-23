"""Run report status, ward and date cases on a temporary PostgreSQL cluster."""
import argparse
import asyncio
from pathlib import Path
import secrets
from urllib.parse import urlencode
from uuid import UUID

from tests.run_phase3_entries import sandbox, sql
from tests.run_daily_workflow import Client, checks


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    wards = {item["legacy_code"]: item["id"] for item in admin.call("GET", "/wards")}
    shifts = {item["legacy_shift_id"]: item["id"] for item in admin.call("GET", "/shifts")}
    assert all(key != value for key, value in shifts.items())
    a, b = wards["10"], wards["11"]
    c = admin.call("POST", "/wards", {"code": "SYN-EMPTY", "name": "หอสมมติ C"}, 201)["id"]
    asyncio.run(sql(url, "UPDATE wards SET report_group=2 WHERE id=$1", UUID(b)))
    actors = {}
    for name, scope in [("reader", [a]), ("multi", [a, b])]:
        auth = dict(username="phase5_" + name, password="X2!" + secrets.token_urlsafe(24))
        admin.call("POST", "/admin/users", {**auth, "ward_roles": [
            dict(ward_id=w, role_code="report_reader") for w in scope]}, 201)
        actors[name] = Client(origin).login(auth)

    def post(day, ward, shift, confirmed=False, beds=30, **fields):
        result = admin.call("POST", "/entries", dict(ward_id=ward, service_date=day, amount_bed=beds,
                                                     shift_type_id=shifts[shift], **fields), 201)
        if confirmed:
            return admin.call("POST", "/entries/" + result["id"] + "/confirm",
                              {"expected_version": result["version"]})
        return result

    def report(kind, actor=admin, expected=200, **params):
        params.setdefault("selected", "2028-02-29")
        data = actor.call("GET", f"/reports/summary/{kind}?" + urlencode(params), expected=expected)
        if expected != 200:
            return data
        return [dict(zip(data["columns"], row, strict=True)) for row in data["rows"]]

    day = "2028-02-29"
    post(day, a, 1, True, pt_on=20, pt_in=5, pt_move=2, pt_home=3, pt_ad=1, nb_on=7)
    morning = post(day, a, 2, pt_on=24, pt_in=4, pt_move=1, pt_home=6, pt_ad=2, nb_on=7, nb_move_b=2)
    last = post(day, a, 3, True, beds=31, pt_on=23, pt_in=3, pt_move=2, pt_home=4, nb_on=5)
    post(day, b, 1, True, beds=10, pt_on=7, pt_home=2, nb_on=4)
    post("2028-02-01", a, 2, pt_on=4, beds=22, pt_ad=1)
    post("2027-12-31", a, 3, pt_on=6, beds=19)
    for channel in ("screen", "print", "excel"):
        filters = {"channel": channel}
        totals = report("daily", ward_id=a, **filters)
        assert [r["คงเหลือ PT"] for r in totals] == [24, 23, 24, 24]
        assert totals[-1]["Patient Day PT"] == 27 and totals[-1]["Patient Day NB"] == 5
        assert report("daily", ward_id=c, **filters) == []
        confirmed = report("daily", ward_id=a, status="confirmed", **filters)
        assert [r["เวร"] for r in confirmed] == ["ดึก", "บ่าย", "รวมวัน"]
        pending = report("daily", ward_id=a, status="unconfirmed", **filters)
        assert [r["เวร"] for r in pending] == ["เช้า", "รวมวัน"]
        for name, total in [("reader", 24), ("multi", 29)]:
            all_shifts = report("daily-all", actors[name], **filters)
            assert all_shifts[-1]["คงเหลือ PT"] == total
        assert report("daily-all", shift_type_id=shifts[1], **filters)[-1]["คงเหลือ PT"] == 29
        report("daily-all", actors["reader"], 403, ward_id=b, **filters)
        monthly = report("monthly", ward_id=a, status="confirmed", **filters)
        assert any(r["สถานะ"] == "รอยืนยัน" for r in monthly)
        assert monthly[-1]["Patient Day PT"] == 27
        assert report("monthly", ward_id=a, status="unconfirmed", **filters)[-1]["Patient Day PT"] == 28
        for kind in ("census-day", "census-month"):
            report(kind, actors["multi"], 403, **filters)
        month = report("census-month", selected="2027-12-01", through=day, **filters)
        assert month[-1]["ยกมา PT"] == 13 and month[-1]["ยกไป PT"] == 29
        # A contributes 27 on leap day and one A&D on February 1.
        # December's afternoon-only row contributes to the opening stock column,
        # but has no night opening or movements for the period patient-day sum.
        # B adds five, so the combined average is 33 / 91 = 0.36.
        assert month[-1]["Patient Day PT"] == 33 and month[-1]["เฉลี่ยนอน PT"] == .36
    # Historical NULLs exist after import; the API rejects putting NULL on new entries.
    asyncio.run(sql(url, "UPDATE daily_entries SET amount_bed=NULL WHERE id=$1", UUID(last["id"])))
    assert report("monthly", ward_id=a)[-1]["เตียง"] is None
    refreshed = admin.call("POST", "/entries/" + morning["id"] + "/confirm", {"expected_version": 1})
    assert len(report("daily", ward_id=a, status="confirmed")) == 4
    admin.call("POST", "/entries/" + morning["id"] + "/return", {"expected_version": refreshed["version"],
                                                               "reason": "ตรวจทานสมมติ"})
    assert len(report("daily", ward_id=a, status="confirmed")) == 3
    print("PASS R01–R05 all channels, scopes, mixed statuses, date range, NULL and workflow readback")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    args = parser.parse_args()
    with sandbox(args.pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS phase 5 HTTP assertions", len(checks))


if __name__ == "__main__":
    main()
