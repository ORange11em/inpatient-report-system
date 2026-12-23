import { THAI_TIME_ZONE, formatThaiDate, formatThaiTime, todayISO } from "./thai-date.mjs";

const BACKUP_SUMMARY_DEFS = [
  { key: "wards", label: "หอผู้ป่วย" },
  { key: "shift_types", label: "ประเภทเวร" },
  { key: "users", label: "บัญชีผู้ใช้งาน" },
  { key: "daily_entries", label: "รายการบันทึกข้อมูลประจำวัน" },
  { key: "submission_events", label: "ประวัติการส่งและยืนยันข้อมูล" },
  { key: "pressure_daily", label: "ข้อมูลแผลกดทับรายวัน" },
  { key: "readmission_monthly", label: "ข้อมูลการกลับมารักษาซ้ำรายเดือน" },
  { key: "announcements", label: "ข่าวประกาศ" },
];

function formatFallbackFilename(fallbackDate) {
  const date = fallbackDate instanceof Date && Number.isFinite(fallbackDate.getTime())
    ? fallbackDate
    : new Date();
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: THAI_TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  const get = type => parts.find(part => part.type === type)?.value || "00";
  return `inpatient-backup-${get("year")}${get("month")}${get("day")}-${get("hour")}${get("minute")}${get("second")}.json.gz`;
}

export function parseDownloadFilename(contentDisposition, fallbackDate = new Date()) {
  if (typeof contentDisposition === "string" && contentDisposition.trim()) {
    const utf8Match = contentDisposition.match(/filename\*\s*=\s*UTF-8''([^;\r\n]+)/i);
    if (utf8Match?.[1]) {
      try {
        const decoded = decodeURIComponent(utf8Match[1].trim()).replace(/[/\\]/g, "");
        if (decoded) return decoded;
      } catch {
        // Fall through to standard filename parameter.
      }
    }
    const quotedMatch = contentDisposition.match(/filename\s*=\s*"([^"\r\n]+)"/i);
    if (quotedMatch?.[1]) {
      const cleaned = quotedMatch[1].trim().replace(/[/\\]/g, "");
      if (cleaned) return cleaned;
    }
    const bareMatch = contentDisposition.match(/filename\s*=\s*([^;\r\n]+)/i);
    if (bareMatch?.[1]) {
      const cleaned = bareMatch[1].trim().replace(/^["']|["']$/g, "").replace(/[/\\]/g, "");
      if (cleaned) return cleaned;
    }
  }
  return formatFallbackFilename(fallbackDate);
}

export function buildBackupSummaryItems(summary) {
  const counts = summary?.tables && typeof summary.tables === "object"
    ? summary.tables
    : summary && typeof summary === "object"
      ? summary
      : {};
  return BACKUP_SUMMARY_DEFS.map(def => {
    const raw = counts[def.key];
    const parsed = Number(raw);
    return {
      key: def.key,
      label: def.label,
      count: raw !== undefined && raw !== null && Number.isFinite(parsed) ? parsed : 0,
    };
  });
}

export function formatBackupTimestamp(value) {
  if (!value) return "—";
  const date = value instanceof Date ? value : new Date(value);
  if (!Number.isFinite(date.getTime())) return "—";
  const isoDate = todayISO(date);
  const datePart = formatThaiDate(isoDate);
  const timePart = formatThaiTime(date);
  if (datePart === "—" || timePart === "—") return "—";
  return `${datePart} เวลา ${timePart}`;
}
