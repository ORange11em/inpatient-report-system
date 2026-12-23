"""Exercise the Phase 4 workflow against temporary PostgreSQL and FastAPI."""
import argparse
import asyncio
from datetime import datetime
from pathlib import Path
import secrets
from uuid import UUID, uuid4

from tests.run_daily_workflow import Client, checks
from tests.run_phase3_entries import sandbox, sql


def exercise(url, origin, credentials):
    admin = Client(origin).login(credentials)
    wards = {row["legacy_code"]: row["id"] for row in admin.call("GET", "/wards")}
    a, b = wards["10"], wards["11"]
    shifts = {row["legacy_shift_id"]: row["id"] for row in admin.call("GET", "/shifts")}
    day = "2028-02-29"

    def account(name, roles=(), global_role=None):
        auth = dict(username="fixture_" + name, password="A9!" + secrets.token_urlsafe(20))
        user = admin.call("POST", "/admin/users", {
            **auth, "full_name": "บัญชีสมมติ " + name, "global_role": global_role,
            "ward_roles": [dict(ward_id=ward, role_code=role) for ward, role in roles],
        }, 201)
        return auth, user, Client(origin).login(auth)

    auth_a, user_a, recorder = account("rec_a", [(a, "ward_recorder")])
    _, _, other = account("rec_b", [(b, "ward_recorder")])
    _, _, reader = account("read_a", [(a, "report_reader")])
    _, _, multi = account("multi", [(a, "report_reader"), (b, "report_reader")])
    _, _, auditor = account("auditor", global_role="auditor")
    _, _, unassigned = account("unassigned")
    disabled_auth, disabled, disabled_client = account("disabled")
    path_user = "/admin/users/" + disabled["id"]
    admin.call("PATCH", path_user, dict(is_active=False))
    disabled_client.call("GET", "/auth/me", expected=401)
    Client(origin).call("POST", "/auth/login", disabled_auth, 401)

    # TC01-03, 29.
    assert recorder.call("GET", "/auth/me")["full_name"] == "บัญชีสมมติ rec_a"
    Client(origin).call("POST", "/auth/login", dict(username=auth_a["username"], password="invalid-fixture"), 401)
    visitor = Client(origin)
    visitor.call("GET", "/entries", expected=401)
    logout_client = Client(origin).login(auth_a)
    logout_client.call("POST", "/auth/logout", expected=204)
    logout_client.call("GET", "/auth/me", expected=401)
    auth_exp, exp_user, expired = account("expired")
    asyncio.run(sql(url, "UPDATE auth_sessions SET expires_at=NOW()-INTERVAL '1 day' WHERE user_id=$1", UUID(exp_user["id"])))
    expired.call("GET", "/auth/me", expected=401)
    expired.call("GET", "/auth/csrf", expected=401)
    Client(origin).login(auth_exp)

    # TC04-08, 28, 33-35.
    all_counts = dict(amount_bed=25, pt_on=20, pt_in=5, pt_home=3, pt_ad=2, nb_on=8, nb_dead=1,
                      patient_type5=3, em_rn=2)
    codes = "obs nb gyn surg med psych skin ped ortho eye ent dent neuro_surg".split()
    specialties = [dict(specialty_code=k, category_code=c, count_value=i)
                   for i, (k,c) in enumerate((k,c) for k in codes for c in ("n","s"))]
    pressure = dict(stage2_4_cases=2, at_risk_patient_days=10)
    monthly = dict(readmit_count=1, discharge_count=20)
    body = dict(ward_id=a, service_date=day, shift_type_id=shifts[3], **all_counts, specialties=specialties,
                pressure=pressure, readmission=monthly)
    base_path = f"/entry-form?service_date={day}&shift_type_id={shifts[3]}&ward_id="
    assert recorder.call("GET", base_path+a)["entry"] is None
    recorder.call("GET", base_path+b, expected=403)
    reader.call("POST", "/entries", body, 403)
    recorder.call("POST", "/entries", body, 403, csrf=False)
    entry = recorder.call("POST", "/entries", body, 201)
    path = "/entries/" + entry["id"]
    path_b = "/entries/" + other.call("POST", "/entries", {**body, "ward_id": b, "pt_on": 12}, 201)["id"]
    path_n = "/entries/" + recorder.call("POST", "/entries",
                           dict(ward_id=a, service_date=day, shift_type_id=shifts[1], amount_bed=25), 201)["id"]
    assert reader.call("GET", path)["id"] == entry["id"]
    for client, count in [(admin, 3), (recorder, 2), (other, 1), (reader, 2), (multi, 3), (auditor, 0), (unassigned, 0)]:
        assert client.call("GET", "/entries/pending-count")["count"] == count
        assert len(client.call("GET", "/entries")) == count
    for channel in ("screen", "print", "excel"):
        report = f"/reports/summary/daily?selected={day}&channel={channel}"
        reader.call("GET", report + "&ward_id=" + a)
        reader.call("GET", report + "&ward_id=" + b, expected=403)
    reader.call("GET", "/reports/summary/census-day?selected=" + day, expected=403)

    # TC09-23 and scenarios A–E.
    other.call("GET", path, expected=403)
    recorder.call("GET", path_b + "/events", expected=403)
    stale = Client(origin).login(auth_a)
    item = recorder.call("PATCH", path, dict(expected_version=1, em_rn=3))
    stale.call("PATCH", path, dict(expected_version=1, em_rn=4), 409)
    stale.call("POST", path + "/confirm", dict(expected_version=1), 409)
    reader.call("POST", path + "/confirm", dict(expected_version=item["version"]), 403)
    action_codes = ["created", "updated"]
    count_path = "/entries/pending-count"

    def preserved(result, rn):
        assert {k: result[k] for k in all_counts} == {**all_counts, "em_rn": rn}
        assert sorted(result["specialties"], key=lambda x: x["count_value"]) == specialties
        form = recorder.call("GET", base_path + a)
        assert form["pressure"] == pressure and form["readmission"] == monthly

    for turn in (1, 2):
        version = item["version"]
        item = recorder.call("POST", path+"/confirm", dict(expected_version=version))
        assert item["status"] == "confirmed" and item["version"] == version + 1
        preserved(item, 2 + turn)
        action_codes.append("confirmed")
        assert recorder.call("GET", count_path)["count"] == 1
        assert recorder.call("GET", path) == item
        recorder.call("PATCH", path, dict(expected_version=item["version"], pt_on=99), 409)
        recorder.call("POST", path+"/confirm", dict(expected_version=item["version"]), 409)
        recorder.call("POST", path+"/return", dict(expected_version=item["version"], reason="ทดสอบ"), 403)
        for reason in ("   ", "ก"*1001):
            admin.call("POST", path+"/return", dict(expected_version=item["version"], reason=reason), 422)
        reason = "ตรวจเวรใหม่ รอบ " + str(turn)
        item = admin.call("POST", path+"/return", dict(expected_version=item["version"], reason=" " + reason + " "))
        preserved(item, 2 + turn)
        action_codes.append("returned")
        admin.call("POST", path+"/return", dict(expected_version=item["version"], reason=reason), 409)
        assert recorder.call("GET", count_path)["count"] == 2
        last = recorder.call("GET", path+"/events")[-1]
        assert last["reason"] == reason and last["actor_username"] == credentials["username"]
        item = recorder.call("PATCH", path, dict(expected_version=item["version"], em_rn=3+turn))
        action_codes.append("updated")

    item = recorder.call("POST", path+"/confirm", dict(expected_version=item["version"]))
    preserved(item, 5)
    action_codes.append("confirmed")
    events = recorder.call("GET", path+"/events")
    assert [e["action_code"] for e in events] == action_codes
    times = [datetime.fromisoformat(e["occurred_at"]) for e in events]
    assert all(left < right for left, right in zip(times, times[1:]))
    assert all(e["actor_username"] == auth_a["username"] for e in events if e["action_code"] != "returned")
    shift_query = f"ward_id={a}&shift_type_id={shifts[3]}&date_from={day}&date_to={day}"
    assert recorder.call("GET", "/entries/status-counts?" + shift_query) == dict(all=1, confirmed=1, unconfirmed=0)
    assert recorder.call("GET", "/entries?" + shift_query + "&status=confirmed") == [item]
    assert recorder.call("GET", "/entries?" + shift_query + "&status=unconfirmed") == []
    assert len(admin.call("GET", "/entries?limit=1&offset=2")) == 1

    # TC24-27. Preserve publisher and ward history through regular management operations.
    for field in ("title", "body"):
        admin.call("POST", "/news", {**dict(title="ข่าวทดสอบ", body="ข้อความ"), field: " \t "}, 422)
    news = admin.call("POST", "/news", dict(title="ข่าวทดสอบ", body="ฉบับร่าง"), 201)
    assert not reader.call("GET", "/news")
    news_path = "/news/" + news["id"]
    reader.call("PUT", news_path+"?version=1", dict(title="ข่าว", body="ข้อความ", published=True), 403)
    news = admin.call("PUT", news_path+"?version=1", dict(title="ข่าวทดสอบ", body="เผยแพร่", published=True))
    assert reader.call("GET", "/news") == [news]
    admin.call("DELETE", news_path+"?version=1", expected=409)
    admin.call("DELETE", news_path+"?version=2", expected=204)
    assert reader.call("GET", "/news") == []

    reader.call("GET", "/admin/users", expected=403)
    admin.call("POST", "/admin/users", auth_a, 409)
    admin.call("PATCH", "/admin/users/"+user_a["id"], {"ward_roles": [dict(ward_id=a, role_code="report_reader")]})
    assert recorder.call("GET", "/wards")[0]["can_write"] is False
    recorder.call("POST", path_n+"/confirm", dict(expected_version=1), 403)
    admin.call("PATCH", "/admin/users/"+user_a["id"], {"ward_roles": [dict(ward_id=a, role_code="ward_recorder")]})

    new_ward = admin.call("POST", "/wards", dict(code="SYN4", name="หอสมมติเพิ่ม", legacy_code=" T04 "), 201)
    assert new_ward["legacy_code"] == "T04"
    new_shift = admin.call("POST", "/shifts", dict(code="phase4-extra", display_name="เวรสมมติ", legacy_shift_id=21, display_order=31), 201)
    assert new_shift["legacy_shift_id"] == 21
    admin.call("PATCH", "/shifts/"+str(new_shift["id"]), dict(is_active=False))
    assert all(row["id"] != new_shift["id"] for row in recorder.call("GET", "/shifts"))
    capacity = dict(effective_from="2028-01-01", bed_count=30)
    admin.call("POST", f"/wards/{a}/capacity", capacity, 201)
    admin.call("POST", f"/wards/{a}/capacity", capacity, 409)
    reader.call("PATCH", f"/wards/{a}", dict(is_active=False), 403)
    admin.call("PATCH", f"/wards/{a}", dict(is_active=False))
    assert recorder.call("GET", "/wards") == []
    named, = recorder.call("GET", "/wards?include_inactive=true")
    assert not named["can_write"] and not named["is_active"]
    assert {row["id"] for row in reader.call("GET", "/wards?include_inactive=true")} == {a}
    assert recorder.call("GET", path) == item
    assert recorder.call("GET", f"/wards/{a}/capacity")[0]["bed_count"] == 30
    recorder.call("POST", path_n+"/confirm", dict(expected_version=1), 422)
    admin.call("POST", path+"/return", dict(expected_version=item["version"], reason="ทดสอบ"), 422)
    admin.call("PATCH", f"/wards/{a}", dict(is_active=True))
    assert recorder.call("GET", "/wards")[0]["can_write"]
    assert recorder.call("GET", path) == item

    # TC30. Old evidence with no actor/time stays readable after disabling a current actor.
    batch, legacy = uuid4(), uuid4()
    actor = UUID(admin.call("GET", "/auth/me")["id"])
    asyncio.run(sql(url, "INSERT INTO migration_batches(id,source_system,source_checksum,state,created_by) "
                    "VALUES($1,'synthetic',$2,'completed',$3)", batch, "a" * 64, actor))
    asyncio.run(sql(url, "INSERT INTO legacy_confirmation_records(id,source_row_hash,migration_batch_id,entry_id,ward_id) "
                    "VALUES($1,$2,$3,$4,$5)", legacy, "b" * 64, batch, UUID(entry["id"]), UUID(a)))
    admin.call("PATCH", "/admin/users/"+user_a["id"], dict(is_active=False))
    audit = reader.call("GET", path+"/events")
    assert audit[:-1] == events
    assert audit[-1]["action_code"] == "legacy_confirmed"
    assert audit[-1]["actor_username"] is None and audit[-1]["occurred_at"] is None
    new_password = "A9!" + secrets.token_urlsafe(22)
    second_admin = Client(origin).login(credentials)
    admin.call("POST", "/auth/change-password", dict(current_password=credentials["password"],
                                                     new_password=new_password), 204)
    assert admin.call("GET", "/auth/me")["id"] == str(actor)
    second_admin.call("GET", "/auth/me", expected=401)
    Client(origin).call("POST", "/auth/login", credentials, 401)
    Client(origin).login({**credentials, "password": new_password})
    admin.call("POST", path_user + "/password", dict(new_password=new_password), 204)
    disabled_client.call("GET", "/auth/me", expected=401)
    admin.call("PATCH", path_user, dict(is_active=True))
    Client(origin).login({**disabled_auth, "password": new_password})
    print("PASS lifecycle, role-by-ward, auth, history filters, shared data, catalogs and news")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", required=True, type=Path)
    args = parser.parse_args()
    with sandbox(args.pg_bin.resolve()) as config:
        exercise(*config)
    print("PASS phase 4 HTTP assertions", len(checks))


if __name__ == "__main__":
    main()
