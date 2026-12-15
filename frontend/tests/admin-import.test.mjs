import assert from "node:assert/strict";
import test from "node:test";
import { navigation, pageContext } from "../lib/workspace.mjs";
import {
  formatFileSize,
  formatThaiTimestamp,
  getBatchStatusMeta,
  getRowStatusMeta,
  groupEditableFields,
} from "../lib/import-view.mjs";

test("Sidebar system admin menu has exact Wave 3 order", () => {
  const adminItems = navigation.filter(item => item.group === "การจัดการระบบ");
  assert.deepEqual(
    adminItems.map(item => ({ href: item.href, label: item.label, adminOnly: item.adminOnly })),
    [
      { href: "/users", label: "จัดการผู้ใช้และสิทธิ์", adminOnly: true },
      { href: "/admin/master", label: "จัดการหอผู้ป่วยและเวร", adminOnly: true },
      { href: "/admin/import", label: "นำเข้าข้อมูลระบบเก่า", adminOnly: true },
    ]
  );
});

test("pageContext resolves /admin/import cleanly", () => {
  const ctx = pageContext("/admin/import");
  assert.equal(ctx.href, "/admin/import");
  assert.equal(ctx.label, "นำเข้าข้อมูลระบบเก่า");
  assert.equal(ctx.icon, "upload");
});

test("import-view helpers format file size, status metadata, timestamps, and grouped fields", () => {
  assert.equal(formatFileSize(0), "0 B");
  assert.equal(formatFileSize(512), "512 B");
  assert.equal(formatFileSize(2048), "2.0 KB");
  assert.equal(formatFileSize(1024 * 1024 * 2.5), "2.50 MB");

  assert.equal(getBatchStatusMeta("completed").label, "นำเข้าเสร็จสมบูรณ์");
  assert.equal(getBatchStatusMeta("cancelled").label, "ยกเลิกแล้ว");
  assert.equal(getRowStatusMeta("error").label, "ข้อมูลผิดพลาด");
  assert.equal(getRowStatusMeta("duplicate").label, "ข้อมูลซ้ำ");

  const ts = formatThaiTimestamp("2025-10-01T08:30:00+07:00");
  assert.match(ts, /08:30 น\./);

  const grouped = groupEditableFields("data_all", [
    { field: "ward", label: "ward" },
    { field: "pt_on", label: "pt_on" },
    { field: "nb_on", label: "nb_on" },
    { field: "patient_type1", label: "t1" },
    { field: "em_rn", label: "rn" },
  ]);
  assert.equal(grouped.length, 5);
  assert.equal(grouped[0].title, "ข้อมูลหลักของเวร");
});
