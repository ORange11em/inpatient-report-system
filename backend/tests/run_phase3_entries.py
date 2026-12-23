"""Run from backend with python -m tests.run_phase3_entries --pg-bin PATH.

Use only a temporary PostgreSQL cluster, a private HTTP server and synthetic
wards. The caller's DATABASE_URL is never used.
"""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from threading import Barrier
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID

import asyncpg

from tests.run_daily_workflow import BACKEND, Client, checks, free_port, seed


@contextmanager
def sandbox(bin_dir):
    with tempfile.TemporaryDirectory(prefix="phase3-") as tmp:
        root = Path(tmp)
        port = free_port()
        token = secrets.token_urlsafe(24)
        pw = root / "pw"
        pw.write_text(token, encoding="utf-8")
        pw.chmod(0o600)
        base = f"postgresql://qa:{token}@127.0.0.1:{port}/"
        url = base + "postgres"
        env = dict(os.environ, DATABASE_URL=url, DATABASE_SSL_REQUIRED="false", APP_ENV="test")
        env.pop("DB_SSL_CA_FILE", None)
        log = root / "test.log"
        data = root / "db"
        with log.open("w") as out:
            def run(*args):
                subprocess.run(args, cwd=BACKEND, env=env, check=True, stdout=out, stderr=out)

            run(bin_dir / "initdb", "-D", data, "-U", "qa", "--pwfile", pw,
                "--auth=scram-sha-256", "--encoding=UTF8", "--locale=C")
            ctl = bin_dir / "pg_ctl"
            run(ctl, "-D", data, "-l", root / "pg.log", "-o", f'-h 127.0.0.1 -p {port} -k "{root}"', "-w", "start")
            try:
                run(sys.executable, "-m", "alembic", "upgrade", "head")
                credentials = dict(username="synthetic_admin", password="A9!" + secrets.token_urlsafe(24))
                asyncio.run(seed(url, credentials))
                api_port = free_port()
                origin = f"http://127.0.0.1:{api_port}"
                server = subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
                    cwd=BACKEND, env=env, stdout=out, stderr=out)
                try:
                    # A cold FastAPI import can take longer than 12 seconds on a busy CI host.
                    deadline = time.monotonic() + 60
                    while time.monotonic() < deadline:
                        if server.poll() is not None:
                            raise RuntimeError(f"Local test server exited with code {server.returncode}")
                        try:
                            with urlopen(origin + "/healthz", timeout=1):
                                break
                        except OSError:
                            time.sleep(.1)
                    else:
                        raise RuntimeError("Local test server unavailable")
                    yield url, origin, credentials
                finally:
                    server.terminate()
                    server.wait(timeout=15)
            finally:
                run(ctl, "-D", data, "-m", "fast", "-w", "stop")


async def sql(url, statement, *args):
    connection = await asyncpg.connect(url)
    try:
        return [dict(row) for row in await connection.fetch(statement, *args)]
    finally:
        await connection.close()


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    wards = {w["legacy_code"]: w["id"] for w in admin.call("GET", "/wards")}
    a, b = wards["10"], wards["11"]
    shifts = {s["legacy_shift_id"]: s["id"] for s in admin.call("GET", "/shifts")}
    assert all(shifts[i] != i for i in (1, 2, 3))
    # Reverse the PK ordering as well as changing the IDs.
    asyncio.run(sql(url, "UPDATE shift_types SET id=id+100 WHERE legacy_shift_id=1"))
    shifts[1] += 100
    second = dict(username="synthetic_recorder", password="A9!" + secrets.token_urlsafe(24))
    admin.call("POST", "/admin/users", dict(**second, ward_roles=[dict(ward_id=a, role_code="ward_recorder")]), 201)
    recorder = Client(origin).login(second)

    def form(day, shift, ward=a):
        return admin.call("GET", f"/entry-form?ward_id={ward}&service_date={day}&shift_type_id={shifts[shift]}")

    def payload(day, shift, ward=a, beds=20, **fields):
        return dict(ward_id=ward, service_date=day, shift_type_id=shifts[shift], amount_bed=beds, **fields)

    def create(*args, **kwargs):
        return admin.call("POST", "/entries", payload(*args, **kwargs), 201)

    def carry(day, shift, pt, nb, beds, source_day, source_shift, ward=a):
        data = form(day, shift, ward)
        assert data["entry"] is None
        assert (data["pt_on"], data["nb_on"], data["amount_bed"]) == (pt, nb, beds), data
        assert (data["source_date"], data["source_shift_id"]) == (source_day, shifts.get(source_shift))

    # TC-SHIFT-01..04, 10..12, 14..20 and TC09/10.
    day = "2027-12-31"
    admin.call("POST", f"/wards/{a}/capacity", dict(effective_from="2027-01-01", bed_count=90), 201)
    carry(day, 1, 0, 0, None, None, None)
    night = create(day, 1, pt_on=20, pt_in=5, pt_home=3, nb_on=8, nb_ad=9)
    carry(day, 2, 22, 8, 20, day, 1)
    morning = create(day, 2, beds=25, pt_on=22, pt_in=4, pt_home=6, nb_on=8, nb_dead=1)
    carry(day, 3, 20, 7, 25, day, 2)
    evening = create(day, 3, beds=30, pt_on=20, pt_in=3, pt_home=2, pt_ad=4, nb_on=7, nb_move=3, nb_ad=5)
    assert [form(day, n)["entry"]["amount_bed"] for n in (1, 2, 3)] == [20, 25, 30]
    path = "/entries/" + evening["id"]
    carry("2028-01-01", 1, 21, 10, 30, day, 3)
    admin.call("POST", path + "/confirm", dict(expected_version=1))
    carry("2028-01-01", 1, 21, 10, 30, day, 3)
    admin.call("PATCH", path, dict(expected_version=2, pt_in=10), 409)
    admin.call("POST", path + "/return", dict(expected_version=2, reason="ตรวจซ้ำ"))
    carry("2028-01-01", 1, 21, 10, 30, day, 3)
    admin.call("PATCH", "/entries/" + night["id"], dict(expected_version=1, pt_in=9, amount_bed=16))
    assert form(day, 2)["entry"] == morning
    assert form(day, 1)["entry"]["amount_bed"] == 16

    # Missing nights/mornings, gaps, backfills, leap day and ward isolation.
    carry("2028-02-28", 2, 21, 10, 30, day, 3)
    create("2028-02-28", 2, pt_on=25, nb_on=3)
    carry("2028-02-28", 3, 25, 3, 20, "2028-02-28", 2)
    carry("2028-02-29", 1, 25, 3, 20, "2028-02-28", 2)
    create("2028-02-29", 1, pt_on=15, nb_on=6)
    carry("2028-02-29", 3, 15, 6, 20, "2028-02-29", 1)
    create("2028-02-29", 3, beds=31, pt_on=25, nb_on=2)
    carry("2028-02-29", 2, 25, 2, 31, "2028-02-29", 3)
    create("2028-02-29", 3, ward=b, beds=17, pt_on=12, nb_on=4)
    carry("2028-03-01", 1, 25, 2, 31, "2028-02-29", 3)
    carry("2028-03-01", 1, 12, 4, 17, "2028-02-29", 3, b)
    carry("2028-02-29", 1, 12, 4, 17, "2028-02-29", 3, b)
    carry("2028-02-28", 1, 25, 3, 20, "2028-02-28", 2)
    create("2028-02-29", 2, beds=31, pt_on=25, nb_on=2)
    create("2028-02-29", 1, ward=b, beds=17, pt_on=12, nb_on=4)
    assert form("2028-02-29", 3)["entry"]["pt_on"] == 25
    assert form("2028-02-29", 3, b)["entry"]["pt_on"] == 12
    print("PASS TC-SHIFT-01..20, independent beds and wards")

    # S1 and I1. Unique values make transpositions visible.
    codes = "obs nb gyn surg med psych skin ped ortho eye ent dent neuro_surg".split()
    pairs = [dict(specialty_code=c, category_code=k, count_value=i * 2 + j)
             for i, c in enumerate(codes) for j, k in enumerate("ns", 1)]
    month = dict(readmit_count=1, discharge_count=20)
    pressure = dict(stage2_4_cases=2, at_risk_patient_days=8)
    counters = dict(pt_on=20, pt_in=5, pt_move=2, pt_home=3, pt_move_b=1, pt_send=1, pt_dead=0,
                    pt_non_voluntary=1, pt_ad=2, nb_on=8, nb_in=3, nb_move=1, nb_home=2, nb_move_b=1,
                    nb_send=0, nb_dead=0, nb_non_voluntary=0, nb_ad=1,
                    patient_type1=1, patient_type2=2, patient_type3=3, patient_type4=4, patient_type5=5,
                    em_hn=6, em_rn=7, em_tn=8, em_pn=9, em_aid=10)
    day = "2028-03-01"
    entry = create(day, 3, **counters, specialties=pairs, pressure=pressure, readmission=month)
    path = "/entries/" + entry["id"]
    recorder.call("POST", "/entries", payload(day, 3, ward=b, specialties=pairs), 403)
    recorder.call("PATCH", "/entries/" + form("2028-02-29", 3, b)["entry"]["id"],
                  dict(expected_version=1, specialties=pairs), 403)
    carry("2028-03-02", 1, 21, 9, 20, day, 3)
    assert form(day, 3)["entry"] == entry
    assert form(day, 3, b)["pressure"] is None and form(day, 3, b)["readmission"] is None
    assert form("2028-04-01", 3)["readmission"] is None
    assert form("2028-03-31", 1)["readmission"] == month
    for shift in (1, 2):
        create(day, shift)
        assert form(day, shift)["pressure"] is None
        admin.call("PATCH", "/entries/" + form(day, shift)["entry"]["id"],
                   dict(expected_version=1, specialties=pairs[:1]), 422)
    for key, value in counters.items():
        assert entry[key] == value
    admin.call("PATCH", path, dict(expected_version=1, specialties=pairs[:1] * 2), 422)
    assert admin.call("GET", path) == entry
    updated = admin.call("PATCH", path, dict(expected_version=1, specialties=[{**pairs[4], "count_value": 0}]))
    pairs[4]["count_value"] = 0
    order = lambda row: (row["specialty_code"], row["category_code"])
    assert sorted(updated["specialties"], key=order) == sorted(pairs, key=order), len(updated["specialties"])
    assert form(day, 3)["pressure"] == pressure
    print("PASS S1 partial specialty patch retains all 26 cells")

    # A stale month must roll back the entire transaction, including event and pressure.
    zero = dict(stage2_4_cases=0, at_risk_patient_days=0)
    next_month = dict(readmit_count=2, discharge_count=20)
    admin.call("PATCH", path, dict(expected_version=2, pt_on=88, pressure=zero,
                                   specialties=[], previous_readmission=None, readmission=next_month), 409)
    assert admin.call("GET", path) == updated and form(day, 3)["pressure"] == pressure
    assert len(admin.call("GET", path + "/events")) == 2
    admin.call("PATCH", path, dict(expected_version=2, readmission=next_month), 409)
    admin.call("PATCH", path, dict(expected_version=2, previous_readmission=month, readmission=next_month))
    daily_url = f"/indicators/pressure/{a}/{day}"
    month_url = f"/indicators/readmission/{a}/{day}"
    for target, old, new, stale in [(daily_url, "2,8", zero, pressure),
                                    (month_url, "2,20", dict(readmit_count=0, discharge_count=0), month)]:
        admin.opener.addheaders = [("X-Previous-Counts", old)]
        admin.call("PUT", target, new, 204)
        admin.call("PUT", target, stale, 409)
        admin.opener.addheaders = []
        admin.call("PUT", target, stale, 409)
    admin.call("PATCH", path, dict(expected_version=3, pressure=pressure), 409)
    assert form(day, 3)["pressure"] == zero
    assert form(day, 2)["readmission"] == dict(readmit_count=0, discharge_count=0)
    assert admin.call("GET", path) in admin.call("GET", f"/entries?ward_id={a}&date_from={day}&date_to={day}")
    print("PASS I1..I3 omitted, zero, stale entry/indicator writes and atomic rollback")

    # SQL readback independent of the serializers.
    stored, = asyncio.run(sql(url, "SELECT * FROM daily_entries WHERE id=$1", UUID(entry["id"])))
    assert {k: stored[k] for k in counters} == counters and stored["version"] == 4
    saved = asyncio.run(sql(url, "SELECT specialty_code,category_code,count_value FROM specialty_counts "
                            "WHERE entry_id=$1", UUID(entry["id"])))
    assert sorted(saved, key=order) == sorted(pairs, key=order)
    for table, keys, column in [("pressure_daily", zero, "service_date"),
                                ("readmission_monthly", month, "reporting_month")]:
        row, = asyncio.run(sql(url, f"SELECT * FROM {table} WHERE ward_id=$1 AND {column}=DATE '2028-03-01'", UUID(a)))
        assert all(row[key] == 0 for key in keys)
    admin.call("PATCH", path, dict(expected_version=4, pressure=None, specialties=None, readmission=None), 422)
    kept = admin.call("PATCH", path, dict(expected_version=4, em_rn=0, pressure=None, readmission=None))
    assert len(kept["specialties"]) == 26 and form(day, 3)["pressure"] == zero
    cleared = admin.call("PATCH", path, dict(expected_version=5, specialties=[]))
    assert cleared["specialties"] == []
    assert form(day, 3)["readmission"] == dict(readmit_count=0, discharge_count=0)
    print("PASS PostgreSQL 28 counters, 26 specialties and 4 indicator values")

    # V1. Verify bounds before the DB driver sees a malformed key.
    base = payload("2028-05-01", 1)
    admin.call("GET", f"/entry-form?ward_id={a}&service_date={day}&shift_type_id={2**31}", expected=422)
    admin.call("GET", f"/entry-form?ward_id={a}&service_date=0&shift_type_id={shifts[1]}", expected=422)
    legacy = create("2028-04-01", 3, pt_on=3, nb_on=1)
    asyncio.run(sql(url, "UPDATE daily_entries SET amount_bed=NULL WHERE id=$1", UUID(legacy["id"])))
    carry("2028-04-02", 1, 3, 1, None, "2028-04-01", 3)
    admin.call("PATCH", "/entries/" + legacy["id"], dict(expected_version=1, pt_in=1), 422)
    assert form("2028-04-01", 3)["entry"]["amount_bed"] is None
    orphan = "2028-04-03"
    asyncio.run(sql(url, "INSERT INTO pressure_daily(ward_id,service_date,stage2_4_cases,at_risk_patient_days,updated_by) "
                    "VALUES($1,DATE '2028-04-03',2,8,$2)", UUID(a), stored["updated_by"]))
    admin.call("POST", "/entries", payload(orphan, 3, pressure=zero), 409)
    assert form(orphan, 3)["entry"] is None and form(orphan, 3)["pressure"] == pressure
    create(orphan, 3, pressure=zero, previous_pressure=pressure)
    assert form(orphan, 3)["pressure"] == zero
    for field, values in [("em_rn", [None, "", "x", -1, True, 1.5, 2**31]),
                          ("service_date", [0, "2027-02-29"]), ("shift_type_id", [2**31]),
                          ("amount_bed", [0, "", None, 2**31]), ("pressure", [""])]:
        for value in values:
            admin.call("POST", "/entries", {**base, field: value}, 422)
    inactive, = asyncio.run(sql(url, "SELECT id FROM wards WHERE NOT is_active LIMIT 1"))
    admin.call("POST", "/entries", {**base, "ward_id": str(inactive["id"])}, 422)
    admin.call("PATCH", f"/shifts/{shifts[1]}", dict(is_active=False))
    admin.call("POST", "/entries", base, 422)
    assert form("2027-12-31", 1)["entry"]["id"] == night["id"]
    admin.call("PATCH", f"/shifts/{shifts[1]}", dict(is_active=True))
    print("PASS V1 input bounds, inactive catalog, historical read")

    def race(method, target, bodies, success):
        clients = [admin, recorder]
        barrier = Barrier(len(clients))

        def submit(i):
            request = Request(origin + "/api/v1" + target, method=method, data=json.dumps(bodies[i]).encode(),
                              headers={"Content-Type": "application/json", "X-CSRF-Token": clients[i].csrf})
            barrier.wait(timeout=10)
            try:
                with clients[i].opener.open(request, timeout=20) as response:
                    return response.status
            except HTTPError as error:
                return error.code

        with ThreadPoolExecutor(max_workers=len(clients)) as pool:
            assert sorted(pool.map(submit, range(len(clients)))) == [success, 409]

    race("POST", "/entries", [base, base], 201)
    route = "/entries/" + form("2028-05-01", 1)["entry"]["id"]
    race("PATCH", route, [dict(expected_version=1, em_rn=n) for n in (7, 8)], 200)
    assert len(admin.call("GET", route + "/events")) == 2
    race("POST", "/entries", [payload(f"2028-06-0{i}", 3, specialties=pairs, pressure=pressure,
                                       readmission=dict(readmit_count=i, discharge_count=22),
                                       previous_readmission=None) for i in (1, 2)], 201)
    rows = admin.call("GET", f"/entries?ward_id={a}&date_from=2028-06-01&date_to=2028-06-02")
    assert len(rows) == 1 and len(rows[0]["specialties"]) == 26
    for i in (1, 2):
        opened = form(f"2028-06-0{i}", 3)
        assert opened["readmission"]["readmit_count"] == int(rows[0]["service_date"][-1])
        assert opened["pressure"] == (pressure if opened["entry"] else None)
    print("PASS simultaneous monthly writes by two users on different shifts")
    print("PASS duplicate creation and concurrent edits across two sessions")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    args = parser.parse_args()
    with sandbox(args.pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS phase 3 HTTP assertions", len(checks))


if __name__ == "__main__":
    main()
