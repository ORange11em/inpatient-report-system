import test from "node:test";
import assert from "node:assert/strict";
import {
  buildBackupSummaryItems,
  formatBackupTimestamp,
  parseDownloadFilename,
} from "../lib/backup-view.mjs";
import { pageContext } from "../lib/workspace.mjs";

test("parseDownloadFilename ดึงชื่อไฟล์จาก Content-Disposition ได้ถูกต้อง", () => {
  const header = 'attachment; filename="inpatient-backup-20261216-140000.json.gz"';
  assert.equal(parseDownloadFilename(header), "inpatient-backup-20261216-140000.json.gz");

  const bareHeader = "attachment; filename=inpatient-backup-20261216-140500.json.gz";
  assert.equal(parseDownloadFilename(bareHeader), "inpatient-backup-20261216-140500.json.gz");

  const utf8Header = "attachment; filename*=UTF-8''inpatient-backup-20261216-141000.json.gz";
  assert.equal(parseDownloadFilename(utf8Header), "inpatient-backup-20261216-141000.json.gz");
});

test("parseDownloadFilename คืนชื่อไฟล์สำรองมาตรฐาน .json.gz ตามเวลาไทยเมื่อไม่มี header", () => {
  // 2026-12-16T07:05:09Z -> 2026-12-16 14:05:09 UTC+7
  const fallback = new Date("2026-12-16T07:05:09Z");
  assert.equal(
    parseDownloadFilename(null, fallback),
    "inpatient-backup-20261216-140509.json.gz"
  );
  assert.equal(
    parseDownloadFilename("", fallback),
    "inpatient-backup-20261216-140509.json.gz"
  );
});

test("buildBackupSummaryItems แปลงข้อมูลสรุปเป็นรายการภาษาไทยครบทั้ง 8 หมวด", () => {
  const items = buildBackupSummaryItems({
    tables: {
      wards: 12,
      shift_types: 3,
      users: 25,
      daily_entries: 1500,
      submission_events: 4200,
      pressure_daily: 30,
      readmission_monthly: 18,
      announcements: 4,
    },
    total_tables: 16,
    checked_at: "2026-12-16T07:00:00+00:00",
  });

  assert.equal(items.length, 8);
  assert.deepEqual(items, [
    { key: "wards", label: "หอผู้ป่วย", count: 12 },
    { key: "shift_types", label: "ประเภทเวร", count: 3 },
    { key: "users", label: "บัญชีผู้ใช้งาน", count: 25 },
    { key: "daily_entries", label: "รายการบันทึกข้อมูลประจำวัน", count: 1500 },
    { key: "submission_events", label: "ประวัติการส่งและยืนยันข้อมูล", count: 4200 },
    { key: "pressure_daily", label: "ข้อมูลแผลกดทับรายวัน", count: 30 },
    { key: "readmission_monthly", label: "ข้อมูลการกลับมารักษาซ้ำรายเดือน", count: 18 },
    { key: "announcements", label: "ข่าวประกาศ", count: 4 },
  ]);

  const emptyItems = buildBackupSummaryItems(null);
  assert.equal(emptyItems.length, 8);
  assert.ok(emptyItems.every(item => item.count === 0));
});

test("formatBackupTimestamp แสดงวันที่เป็น พ.ศ. และเวลาไทย", () => {
  const formatted = formatBackupTimestamp("2026-12-16T07:30:00+00:00");
  assert.ok(formatted.includes("2569"));
  assert.ok(formatted.includes("14:30 น."));
  assert.equal(formatBackupTimestamp(null), "—");
});

test("pageContext คืนข้อมูลเมนูหน้าสำรองและกู้คืนข้อมูลสำหรับ /admin/backup", () => {
  const ctx = pageContext("/admin/backup");
  assert.equal(ctx.href, "/admin/backup");
  assert.equal(ctx.label, "สำรองและกู้คืนข้อมูล");
  assert.equal(ctx.short, "สำรองข้อมูล");
  assert.equal(ctx.icon, "database");
  assert.equal(ctx.group, "การจัดการระบบ");
  assert.equal(ctx.adminOnly, true);
});
