import test from "node:test";
import assert from "node:assert/strict";
import { mobileNavigation, visibleNavigation } from "../lib/workspace.mjs";

test("ซ่อนเมนูงานหอทั้ง 6 รายการเมื่อผู้ใช้ทั่วไปมี 0 หอ ทั้ง Sidebar/Drawer และ Mobile Nav", () => {
  const sidebar = visibleNavigation({ isAdmin: false, hasWards: false });
  assert.deepEqual(sidebar.map(item => item.href), ["/"]);

  const mobile = mobileNavigation({ isAdmin: false, hasWards: false });
  assert.deepEqual(mobile.map(item => item.href), ["/"]);
});

test("ผู้ใช้ทั่วไปที่มีสิทธิ์หอเห็นหน้าแรกและเมนูงานหอ 6 รายการ แต่ไม่เห็นเมนูผู้ดูแลระบบ", () => {
  const sidebar = visibleNavigation({ isAdmin: false, hasWards: true });
  assert.deepEqual(sidebar.map(item => item.href), [
    "/",
    "/entries",
    "/history",
    "/history?status=unconfirmed",
    "/indicators",
    "/reports",
    "/occupancy",
  ]);
  const mobile = mobileNavigation({ isAdmin: false, hasWards: true });
  assert.deepEqual(mobile.map(item => item.href), [
    "/",
    "/entries",
    "/history?status=unconfirmed",
    "/reports",
  ]);
});

test("ผู้ดูแลระบบเห็นเมนูทั้งหมดรวมเมนูการจัดการระบบแม้ยังไม่กรองหอ", () => {
  const sidebar = visibleNavigation({ isAdmin: true, hasWards: false });
  assert.ok(sidebar.some(item => item.href === "/users"));
  assert.ok(sidebar.some(item => item.href === "/admin/master"));
  assert.ok(sidebar.some(item => item.href === "/admin/backup"));
  assert.ok(sidebar.some(item => item.href === "/entries"));
  assert.equal(sidebar.length, 11);
});
