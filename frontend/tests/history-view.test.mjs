import test from "node:test";
import assert from "node:assert/strict";
import { entryFormHref, entryAccess, historyConfirmAllPath, historyStatusCountsPath, groupEntriesByDate } from "../lib/history-view.mjs";
test("แก้ไขใช้หอ วัน ISO และ primary key เวรของรายการ ไม่ใช้ค่าปัจจุบัน", () => {
  const url = new URL(entryFormHref({ ward_id: "example-b", service_date: "2026-10-31", shift_type_id: 73 }), "http://localhost");
  assert.equal(url.pathname, "/entries");
  assert.deepEqual(Object.fromEntries(url.searchParams), { ward: "example-b", date: "2026-10-31", shift: "73" });
});
test("คงสิทธิ์แก้ไขและยืนยันตามหอ และส่งกลับเฉพาะผู้ดูแล", () => {
  assert.deepEqual(entryAccess({ status: "unconfirmed" }, { can_write: true }, { is_admin: false }), { editable: true, confirmable: true, returnable: false });
  assert.deepEqual(entryAccess({ status: "confirmed" }, { can_write: true }, { is_admin: false }), { editable: false, confirmable: false, returnable: false });
  assert.equal(entryAccess({ status: "confirmed" }, { can_write: false }, { is_admin: true }).returnable, true);
  assert.equal(entryAccess({ status: "unconfirmed" }, undefined, { is_admin: false }).confirmable, false);
});
test("ยอดบนปุ่มนับครบทุกสถานะและทุกหน้าภายในหอและช่วงวันที่เดียวกับตาราง", () => {
  assert.equal(historyStatusCountsPath({ status: "unconfirmed", offset: 50 }), "/entries/status-counts");
  assert.equal(historyStatusCountsPath({ ward_id: "a", date_from: "2026-11-01", date_to: "2026-11-22", status: "confirmed" }),
    "/entries/status-counts?ward_id=a&date_from=2026-11-01&date_to=2026-11-22");
});
test("จัดกลุ่มวันที่โดยรักษาลำดับบริการและไม่แก้ต้นฉบับ", () => {
  const rows = [{ id: 3, service_date: "2026-11-19" }, { id: 2, service_date: "2026-11-19" }, { id: 1, service_date: "2026-11-18" }];
  assert.deepEqual(groupEntriesByDate(rows).map(group => [group.date, group.entries.map(row => row.id)]), [["2026-11-19", [3, 2]], ["2026-11-18", [1]]]);
  assert.deepEqual(rows.map(row => row.id), [3, 2, 1]);
});

test("history keeps the shift in status counts and keeps closed wards read-only", () => {
  const path = historyStatusCountsPath({ ward_id: "ward-a", shift_type_id: "73", status: "confirmed" });
  const params = new URLSearchParams(path.split("?")[1]);
  assert.equal(params.get("shift_type_id"), "73");
  assert.equal(params.get("ward_id"), "ward-a");
  assert.equal(params.has("status"), false);
  assert.equal(entryAccess({ status: "confirmed" }, { is_active: false, can_write: false }, { is_admin: true }).returnable, false);
});
test("ยืนยันทั้งหมดส่งเฉพาะตัวกรองหอ วันที่ และเวร โดยไม่จำกัดหน้า", () => {
  const path = historyConfirmAllPath({
    ward_id: "a", shift_type_id: "2", date_from: "2026-01-01", date_to: "2026-01-31",
    status: "unconfirmed", offset: 50, limit: 50,
  });
  assert.equal(path, "/entries/confirm-all?ward_id=a&date_from=2026-01-01&date_to=2026-01-31&shift_type_id=2");
});
