import test from "node:test";
import assert from "node:assert/strict";
import { clearHistoryPeriod, historyPeriodKey, historyRange, historyStatus, loadHistoryPeriod, olderPending, saveHistoryPeriod, entryFormHref, entryAccess, historyConfirmAllPath, historyStatusCountsPath, groupEntriesByDate, referBreakdown } from "../lib/history-view.mjs";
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

test("ค่าเริ่มต้นแสดงทั้งเดือน ส่วนรอยืนยันไม่จำกัดวัน", () => {
  const day = "2024-02-07";
  const initial = historyStatus({ ward_id: "a" }, "", day);
  assert.equal(initial.date_from, "2024-02-01");
  assert.equal(initial.date_to, "2024-02-29");
  const pending = historyStatus(initial, "unconfirmed", day);
  assert.equal(pending.date_from, "");
  assert.equal(pending.date_to, "");
  assert.deepEqual(historyStatus(pending, "confirmed", day), { ...initial, status: "confirmed" });
});

test("รายการค้างข้ามปีคงหอและเวร และการสลับสถานะคงช่วงที่เลือกเอง", () => {
  const scope = { ward_id: "a", shift_type_id: "2", ...historyRange("last7", "2026-01-02"), customDates: true };
  assert.equal(scope.date_from, "2025-12-27");
  assert.deepEqual(historyStatus(scope, "unconfirmed"), { ...scope, status: "unconfirmed" });
  const older = olderPending(scope, "2026-01-02");
  assert.equal(historyConfirmAllPath(older), "/entries/confirm-all?ward_id=a&date_to=2025-12-31&shift_type_id=2");
});

test("จำช่วงเวลาที่เลือกร่วมกันระหว่างหน้าตรวจสอบและหน้ารอยืนยัน และล้างเมื่อรีเซ็ต", () => {
  const store = new Map();
  const storage = {
    getItem: key => (store.has(key) ? store.get(key) : null),
    setItem: (key, value) => store.set(key, value),
    removeItem: key => store.delete(key),
  };
  const day = "2026-12-16";
  const todayFilter = { ...historyRange("today", day), customDates: true };
  assert.equal(historyPeriodKey(todayFilter, day), "today");
  saveHistoryPeriod(todayFilter, storage, day);
  assert.deepEqual(loadHistoryPeriod(storage, "2026-12-17"), {
    date_from: "2026-12-17",
    date_to: "2026-12-17",
    customDates: true,
  });

  saveHistoryPeriod({ date_from: "2026-11-01", date_to: "2026-11-10", customDates: true }, storage, day);
  assert.deepEqual(loadHistoryPeriod(storage, day), {
    date_from: "2026-11-01",
    date_to: "2026-11-10",
    customDates: true,
  });

  clearHistoryPeriod(storage);
  assert.equal(loadHistoryPeriod(storage, day), null);
});

test("referBreakdown แยกเคสส่งต่อ 3 ประเภท ตรวจเคสใส่ท่อวิกฤต และคำนวณส่วนที่ยังไม่จำแนกของข้อมูลเก่า", () => {
  const classified = referBreakdown({
    pt_send: 4, pt_send_self: 1, pt_send_ambulance: 2, pt_send_intubated: 1,
    nb_send: 1, nb_send_self: 0, nb_send_ambulance: 0, nb_send_intubated: 1,
  });
  assert.equal(classified.hasRefer, true);
  assert.equal(classified.hasIntubated, true);
  assert.equal(classified.intubatedTotal, 2);
  assert.equal(classified.hasUnclassified, false);
  assert.equal(classified.pt.unclassified, 0);
  assert.equal(classified.nb.unclassified, 0);

  const legacy = referBreakdown({ pt_send: 3, pt_send_self: 0, pt_send_ambulance: 0, pt_send_intubated: 0, nb_send: 1 });
  assert.equal(legacy.hasRefer, true);
  assert.equal(legacy.hasIntubated, false);
  assert.equal(legacy.hasUnclassified, true);
  assert.equal(legacy.pt.unclassified, 3);
  assert.equal(legacy.nb.unclassified, 1);
  assert.equal(legacy.unclassifiedTotal, 4);

  const none = referBreakdown({ pt_send: 0, nb_send: 0 });
  assert.equal(none.hasRefer, false);
  assert.equal(none.hasIntubated, false);
  assert.equal(none.hasUnclassified, false);
});


