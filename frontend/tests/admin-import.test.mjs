import assert from "node:assert/strict";
import test from "node:test";
import { navigation, pageContext } from "../lib/workspace.mjs";
import { ApiError, getErrorMessage } from "../lib/api.js";
import {
  PROGRESS_STEPS,
  formatElapsedSeconds,
  formatFileSize,
  formatThaiTimestamp,
  getBatchStatusMeta,
  getProgressStepState,
  getRowStatusMeta,
  groupEditableFields,
  isBatchInProgress,
} from "../lib/import-view.mjs";

test("Sidebar system admin menu has exact Wave 3 order", () => {
  const adminItems = navigation.filter(item => item.group === "การจัดการระบบ");
  assert.deepEqual(
    adminItems.map(item => ({ href: item.href, label: item.label, adminOnly: item.adminOnly })),
    [
      { href: "/users", label: "จัดการผู้ใช้และสิทธิ์", adminOnly: true },
      { href: "/admin/master", label: "จัดการหอผู้ป่วยและเวร", adminOnly: true },
      { href: "/admin/import", label: "นำเข้าข้อมูลระบบเก่า", adminOnly: true },
      { href: "/admin/backup", label: "สำรองและกู้คืนข้อมูล", adminOnly: true },
    ]
  );
});

test("pageContext resolves /admin/import cleanly", () => {
  const ctx = pageContext("/admin/import");
  assert.equal(ctx.href, "/admin/import");
  assert.equal(ctx.label, "นำเข้าข้อมูลระบบเก่า");
  assert.equal(ctx.icon, "upload");
});

test("import-view helpers cover 8 progress stages, timers, sizes, and status metadata", () => {
  assert.equal(PROGRESS_STEPS.length, 8);
  assert.equal(isBatchInProgress("queued"), true);
  assert.equal(isBatchInProgress("processing"), true);
  assert.equal(isBatchInProgress("validated"), false);

  assert.equal(getProgressStepState("uploading", "validating", "processing"), "done");
  assert.equal(getProgressStepState("validating", "validating", "processing"), "active");
  assert.equal(getProgressStepState("summarizing", "validating", "processing"), "pending");
  assert.equal(getProgressStepState("summarizing", "completed", "validated"), "done");

  assert.equal(formatElapsedSeconds(12.34), "12.3 วินาที");
  assert.equal(formatElapsedSeconds(75), "1 นาที 15 วินาที");

  assert.equal(formatFileSize(0), "0 B");
  assert.equal(formatFileSize(512), "512 B");
  assert.equal(formatFileSize(2048), "2.0 KB");
  assert.equal(formatFileSize(1024 * 1024 * 2.5), "2.50 MB");

  assert.equal(getBatchStatusMeta("completed").label, "นำเข้าเสร็จสมบูรณ์");
  assert.equal(getBatchStatusMeta("failed").label, "ประมวลผลไม่สำเร็จ");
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

test("getErrorMessage returns specific Thai cause and Error Reference ID (never generic only)", () => {
  const missingTableErr = new ApiError(503, {
    code: "staging_tables_missing",
    message: "ยังไม่ได้ติดตั้งตารางพักข้อมูล",
    error_ref_id: "IMP-20261215-AABBCCDD",
  }, { errorRefId: "IMP-20261215-AABBCCDD" });
  const text1 = getErrorMessage(missingTableErr);
  assert.match(text1, /ตารางพักข้อมูล/);
  assert.match(text1, /IMP-20261215-AABBCCDD/);

  const proxyErr = new ApiError(500, null, { isProxyError: true });
  const text2 = getErrorMessage(proxyErr);
  assert.match(text2, /ตัดขาดหรือเกินเวลา/);
  assert.doesNotMatch(text2, /ระบบขัดข้องชั่วคราว/);
});
