import { fiscalYearForDate, formatFiscalYear, formatThaiDate, formatThaiMonth, formatThaiNumber, formatThaiTime, parseISODate, monthStartISO, todayISO } from "./thai-date.mjs";
import { dailySnapshot } from "./dashboard.mjs";

export const REPORT_ORGANIZATION = "โรงพยาบาลอากาศอำนวย";
export const reportCatalog = {
  daily: ["รายงานประจำวัน", "day"], "daily-all": ["รายงานประจำวันรวมทุกตึก", "day"],
  monthly: ["รายงานประจำเดือน", "month"], "census-day": ["ยอดคงพยาบาลประจำวัน", "day"],
  "census-month": ["ยอดคงพยาบาลประจำเดือน", "range"], turnover: ["อัตราหมุนเวียนเตียง", "year"],
  los: ["ระยะเวลานอนเฉลี่ย (LOS)", "year"], occupancy: ["อัตราการครองเตียง", "year"],
  productivity: ["ผลผลิตทางการพยาบาล (Productivity)", "month"],
  "productivity-fiscal": ["ผลผลิตทางการพยาบาลรายปีงบประมาณ (Productivity รอบปี)", "year"],
  refer: ["สรุปการส่งต่อผู้ป่วยแยกประเภทและภาระงาน (Refer)", "range"],
  specialty: ["แยกผู้ป่วยตามสาขา", "range"],
  "skill-mix": ["การผสมผสานอัตรากำลัง (%)", "year"], "nursing-hours": ["จำนวนชั่วโมงการพยาบาลต่อวันนอน", "year"],
  pressure: ["อัตราการเกิดแผลกดทับต่อ 1,000 วันนอนเสี่ยง", "year"], "pressure-detail": ["รายละเอียดแผลกดทับรายวัน", "month"],
  readmission: ["อัตราการกลับมารักษาซ้ำภายใน 28 วัน (%)", "year"]
};
export const statusLabels = { all: "ทั้งหมด", confirmed: "ยืนยันแล้ว", unconfirmed: "รอยืนยัน" };
export const hiddenStatusKinds = ["pressure", "pressure-detail", "readmission"];
export const bedReportNotes = {
  occupancy: "คำนวณจากวันนอนและจำนวนวันปฏิทิน ใช้เตียงเวรสุดท้ายของแต่ละหอ",
  los: "วันนอนหารด้วยยอดยกมาเวรดึกวันที่ 1 และยอดรับใหม่กับรับย้ายของเดือนนั้น",
  turnover: "จำนวนจำหน่ายผู้ป่วยทั่วไปต่อเตียง ใช้เตียงเวรสุดท้ายของแต่ละหอ",
};
export function reportHasData(result) {
  if (!result) return false;
  if (typeof result.has_data === "boolean") return result.has_data;
  if (result.kind === "occupancy") {
    if (typeof result.occupancy?.has_data === "boolean") return result.occupancy.has_data;
    return Boolean(result.occupancy?.wards.length);
  }
  if (result.kind === "turnover" && result.rows.length < 2) return false;
  if (result.kind === "pressure-detail") return result.rows.length > 0;
  if (result.indicator_rows) return result.indicator_rows.some(row => row.counts.some(cell => cell !== null));
  return result.rows.some(row => row.some(value => typeof value === "number" && Number.isFinite(value)));
}
export const cleanWardName = value => String(value ?? "").replace(/\s+/g, " ").trim();
export function wardDisplayMeta(rawName, wards = []) {
  const fullName = cleanWardName(rawName);
  if (!fullName || fullName.startsWith("รวม")) return { fullName, shortName: null };
  const match = Array.isArray(wards)
    ? wards.find(w => w && (w.name === rawName || cleanWardName(w.name) === fullName))
    : null;
  const shortCandidate = match?.short_name ? cleanWardName(match.short_name) : null;
  return {
    fullName,
    shortName: shortCandidate && shortCandidate !== fullName ? shortCandidate : null,
  };
}
export function pressureDrilldownTarget(column, wardName, wardId, counts) {
  if (!wardId || !counts) return null;
  const fiscal = /^(\d{2})\/(\d{4})$/.exec(String(column ?? ""));
  if (!fiscal || Number(fiscal[2]) < 2400) return null;
  const month = String(Number(fiscal[2]) - 543).padStart(4, "0") + "-" + fiscal[1];
  if (!monthStartISO(month)) return null;
  const params = new URLSearchParams({ kind: "pressure-detail", ward: wardId, month });
  return {
    wardId,
    wardName: cleanWardName(wardName),
    month,
    href: "/reports?" + params.toString(),
  };
}

export const reportTimestamp = value => formatThaiDate(todayISO(value), { month: "long" }) + " " + formatThaiTime(value);
export function defaultReportFilters(kind = "daily", now = todayISO()) {
  return { kind, date: now, month: now.slice(0, 7), through: now.slice(0, 7), year: fiscalYearForDate(now), status: "all", ward: "", shift: "" };
}
export function reportPeriod(filters) {
  const mode = reportCatalog[filters.kind][1];
  return mode === "year" ? formatFiscalYear(Number(filters.year)) : mode === "day" ? formatThaiDate(filters.date, { month: "long" }) : mode === "range" ? formatThaiMonth(filters.month) + " - " + formatThaiMonth(filters.through) : formatThaiMonth(filters.month);
}
// Existing adapter: numeric values, completeness and totals remain service-owned.
export function occupancyTable(report) {
  const display = (item, value) => item.complete ? value : (item.num_record ?? item.sum_record) + "/" + (item.num_all_record ?? item.sum_all_record) + " เวร";
  return {
    columns: ["หอผู้ป่วย", ...report.months, "เฉลี่ยปี (%)", "เฉลี่ยปีก่อน (%)"],
    rows: [...report.wards, { ...report.total, name: "รวมทุกหอที่มีสิทธิ์" }].map(w => [
      w.name, ...w.months.map(m => display(m, m.bed_rate)), display(w.fiscal_year, w.fiscal_year.average),
      display(w.previous_fiscal_year, w.previous_fiscal_year.average)
    ])
  };
}
function dateText(value) {
  if (typeof value !== "string") return value;
  if (parseISODate(value)) return formatThaiDate(value);
  if (/^\d{4}-\d{2}$/.test(value) && monthStartISO(value)) return formatThaiMonth(value);
  const parts = value.split(" – ");
  return parts.length === 2 && parts.every(part => parseISODate(part)) ? parts.map(part => formatThaiDate(part)).join(" - ") : value;
}
export function reportColumnLabel(label) {
  if (/^\d{4}-\d{2}$/.test(label)) return formatThaiMonth(label, { short: true, shortYear: true });
  const fiscal = /^(\d{2})\/(\d{4})$/.exec(label);
  if (fiscal && Number(fiscal[2]) >= 2400) return formatThaiMonth((Number(fiscal[2]) - 543) + "-" + fiscal[1], { short: true, shortYear: true });
  return label.replace("A&D Same day", "รับและจำหน่ายในวันเดียวกัน (A&D)").replace("Patient Day", "วันนอน");
}
export function reportCellValue(value, column) {
  if (column === "หอผู้ป่วย") return cleanWardName(value);
  return ["วันที่", "วันที่ / ช่วง", "ช่วงข้อมูล"].includes(column) ? dateText(value) : value;
}
export function reportCellDigits(value, column, kind) {
  if (kind === "monthly" && column === "เฉลี่ยนอน PT") return 3;
  const ratio = ["occupancy", "skill-mix", "productivity", "productivity-fiscal", "readmission", "turnover", "los", "nursing-hours", "pressure"].includes(kind)
    || /%|ร้อยละ|อัตราต่อ|ช่วงเตียงว่าง|จำหน่ายต่อเตียง/.test(column)
    || column.startsWith("เฉลี่ยนอน")
    || column === "ชม. ภาระงานส่งต่อเพิ่ม";
  return ratio || !Number.isInteger(value) ? 2 : 0;
}
export function displayedReportCell(value, column, kind) {
  const actual = reportCellValue(value, column);
  if (actual == null || actual === "") return "—";
  if (typeof actual !== "number") return kind === "occupancy" ? String(actual).replace(/ เวร$/, "") : actual;
  return formatThaiNumber(actual, { digits: reportCellDigits(actual, column, kind) });
}
/** PHP screen/print/Excel may have different formulas; never reuse the screen value silently. */
export function reportForChannel(result, channel) {
  return result?.channels?.[channel] ? { ...result, ...result.channels[channel] } : result;
}
export function occupancyDelta(current, previous) {
  return current?.complete && previous?.complete && Number.isFinite(current.average) && Number.isFinite(previous.average) ? current.average - previous.average : null;
}
export function occupancyRecords(item) {
  return { recorded: item?.num_record ?? item?.sum_record ?? 0, expected: item?.num_all_record ?? item?.sum_all_record ?? 0 };
}
export function reportFilename(result) {
  const f = result.filters, mode = reportCatalog[result.kind][1];
  const day = value => { const d = parseISODate(value); return d ? d.getUTCDate() + "-" + (d.getUTCMonth()+1) + "-" + (d.getUTCFullYear()+543) : "ไม่ระบุ"; };
  const month = value => { const d = parseISODate(monthStartISO(value)); return d ? (d.getUTCMonth()+1) + "-" + (d.getUTCFullYear()+543) : "ไม่ระบุ"; };
  const period = mode === "year" ? "ปีงบ" + f.year : mode === "day" ? day(f.date) : mode === "range" ? month(f.month) + "_ถึง_" + month(f.through) : month(f.month);
  return result.title.replace(/[\\/:*?"<>|]/g, "") + "_" + period + ".xml";
}
const THAI_COMBINING_RE = /[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g;
const INCOMPLETE_SHIFT_RE = /^\d+\/\d+ เวร$/;
const SHORT_CENTER_COLUMNS = new Set(["วันที่", "วันที่ / ช่วง", "ช่วงข้อมูล", "เวร", "ห้อง", "สถานะ"]);
const DATE_COLUMNS = new Set(["วันที่", "วันที่ / ช่วง", "ช่วงข้อมูล"]);

const EXCEL_COLORS = {
  primary: "#126D69",
  primaryDark: "#0C5754",
  primarySoft: "#E4F3EF",
  onPrimary: "#FFFFFF",
  text: "#18333D",
  muted: "#536B74",
  surface: "#FFFFFF",
  zebra: "#F7FAFA",
  subtle: "#EAF1F1",
  border: "#CBD8DC",
  controlBorder: "#758D95",
};

const xmlEscape = value => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;");

export function estimateThaiTextWidth(value, fontSize = 10) {
  const text = String(value ?? "").replace(THAI_COMBINING_RE, "");
  if (!text) return 0;
  const scale = fontSize / 10;
  let width = 0;
  for (const ch of text) {
    const code = ch.codePointAt(0);
    if (ch === " " || ch === "." || ch === "," || ch === ":" || ch === ";" || ch === "/" || ch === "-" || ch === "(" || ch === ")") {
      width += 3.4;
    } else if (code >= 0x0E01 && code <= 0x0E5B) {
      width += 6.4;
    } else if (ch >= "0" && ch <= "9") {
      width += 5.6;
    } else if (ch >= "A" && ch <= "Z") {
      width += 6.5;
    } else {
      width += 5.8;
    }
  }
  return width * scale;
}

function columnBounds(label, index) {
  if (index === 0 || label === "หอผู้ป่วย") return { min: 135, max: 220 };
  if (DATE_COLUMNS.has(label)) return { min: 88, max: 150 };
  if (SHORT_CENTER_COLUMNS.has(label)) return { min: 62, max: 110 };
  return { min: 54, max: 115 };
}

function calculateColumnWidths(columns, rows) {
  const padding = 16;
  return columns.map((rawLabel, index) => {
    const label = reportColumnLabel(rawLabel);
    const { min, max } = columnBounds(rawLabel, index);
    const headerLines = label.split(/\r?\n/);
    const widestHeaderLine = Math.max(...headerLines.map(line => estimateThaiTextWidth(line, 10)), 0);
    // For numeric columns, allow long headers to wrap rather than stretching excessively.
    const headerContribution = index === 0 || SHORT_CENTER_COLUMNS.has(rawLabel)
      ? widestHeaderLine + padding
      : Math.min(widestHeaderLine + padding, max);
    let maxWidth = headerContribution;
    for (const row of rows) {
      const value = reportCellValue(row[index], rawLabel);
      if (value == null || value === "") continue;
      const text = typeof value === "number" ? String(value) : String(value);
      const cellWidth = estimateThaiTextWidth(text, 10) + padding;
      if (cellWidth > maxWidth) maxWidth = cellWidth;
    }
    return Math.round(Math.min(max, Math.max(min, maxWidth)));
  });
}

function calculateHeaderHeight(columns, widths) {
  let maxLines = 1;
  columns.forEach((rawLabel, index) => {
    const label = reportColumnLabel(rawLabel);
    const usableWidth = Math.max(24, (widths[index] ?? 60) - 10);
    let lines = 0;
    for (const part of label.split(/\r?\n/)) {
      const est = estimateThaiTextWidth(part, 10);
      lines += Math.max(1, Math.ceil(est / usableWidth));
    }
    if (lines > maxLines) maxLines = lines;
  });
  if (maxLines <= 1) return 28;
  if (maxLines === 2) return 34;
  return 42;
}

function rowVariant(row) {
  const first = String(row?.[0] ?? "").trim();
  if (first.startsWith("รวมทุก") || first.startsWith("รวมทั้งหมด")) return "Total";
  const second = String(row?.[1] ?? "").trim();
  const third = String(row?.[2] ?? "").trim();
  if (first.startsWith("รวม") || second === "รวม" || second === "รวมเดือน" || third === "รวม") {
    return "Subtotal";
  }
  return null;
}

function buildBorderXML(borders) {
  if (!borders || !borders.length) return "";
  return "<Borders>" + borders.map(([position, lineStyle, weight, color]) =>
    `<Border ss:Position="${position}" ss:LineStyle="${lineStyle}" ss:Weight="${weight}" ss:Color="${color}"/>`
  ).join("") + "</Borders>";
}

/** Emit SpreadsheetML Style children in strict schema order: Alignment, Borders, Font, Interior, NumberFormat. */
function buildStyleXML(id, spec) {
  const parts = [];
  if (spec.alignment) {
    const attrs = Object.entries(spec.alignment).map(([k, v]) => `ss:${k}="${v}"`).join(" ");
    parts.push(`<Alignment ${attrs}/>`);
  }
  if (spec.borders) {
    parts.push(buildBorderXML(spec.borders));
  }
  if (spec.font) {
    const attrs = Object.entries(spec.font).map(([k, v]) => `ss:${k}="${v}"`).join(" ");
    parts.push(`<Font ${attrs}/>`);
  }
  if (spec.interior) {
    parts.push(`<Interior ss:Color="${spec.interior}" ss:Pattern="Solid"/>`);
  }
  if (spec.numberFormat) {
    parts.push(`<NumberFormat ss:Format="${xmlEscape(spec.numberFormat)}"/>`);
  }
  return `<Style ss:ID="${id}">${parts.join("")}</Style>`;
}

function buildStylesXML() {
  const C = EXCEL_COLORS;
  const headerBorders = [
    ["Top", "Continuous", 1, C.primaryDark],
    ["Left", "Continuous", 1, C.primaryDark],
    ["Right", "Continuous", 1, C.primaryDark],
    ["Bottom", "Continuous", 2, C.primaryDark],
  ];
  const styles = [
    buildStyleXML("Default", {
      alignment: { Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 10, Color: C.text },
    }),
    buildStyleXML("ReportTitle", {
      alignment: { Horizontal: "Left", Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 14, Bold: 1, Color: C.primary },
    }),
    buildStyleXML("ReportOrg", {
      alignment: { Horizontal: "Left", Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 11, Bold: 1, Color: C.text },
    }),
    buildStyleXML("ReportPeriod", {
      alignment: { Horizontal: "Left", Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 10, Color: C.text },
    }),
    buildStyleXML("ReportMeta", {
      alignment: { Horizontal: "Left", Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 10, Color: C.muted },
    }),
    buildStyleXML("SignLabel", {
      alignment: { Horizontal: "Left", Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 10, Bold: 1, Color: C.text },
    }),
    buildStyleXML("SignLine", {
      alignment: { Horizontal: "Left", Vertical: "Bottom" },
      borders: [["Bottom", "Continuous", 1, C.controlBorder]],
      font: { FontName: "Tahoma", Size: 10, Color: C.text },
    }),
    buildStyleXML("Spacer", {
      alignment: { Horizontal: "Left", Vertical: "Center" },
      font: { FontName: "Tahoma", Size: 10, Color: C.text },
    }),
    buildStyleXML("HeaderLeft", {
      alignment: { Horizontal: "Left", Vertical: "Center", WrapText: 1 },
      borders: headerBorders,
      font: { FontName: "Tahoma", Size: 10, Bold: 1, Color: C.onPrimary },
      interior: C.primary,
    }),
    buildStyleXML("HeaderCenter", {
      alignment: { Horizontal: "Center", Vertical: "Center", WrapText: 1 },
      borders: headerBorders,
      font: { FontName: "Tahoma", Size: 10, Bold: 1, Color: C.onPrimary },
      interior: C.primary,
    }),
    buildStyleXML("Note", {
      alignment: { Horizontal: "Left", Vertical: "Center", WrapText: 1 },
      font: { FontName: "Tahoma", Size: 9, Italic: 1, Color: C.muted },
    }),
  ];

  const variants = [
    {
      name: "Even",
      interior: C.surface,
      bold: false,
      borders: [
        ["Top", "Continuous", 1, C.border],
        ["Bottom", "Continuous", 1, C.border],
        ["Left", "Continuous", 1, C.border],
        ["Right", "Continuous", 1, C.border],
      ],
    },
    {
      name: "Odd",
      interior: C.zebra,
      bold: false,
      borders: [
        ["Top", "Continuous", 1, C.border],
        ["Bottom", "Continuous", 1, C.border],
        ["Left", "Continuous", 1, C.border],
        ["Right", "Continuous", 1, C.border],
      ],
    },
    {
      name: "Subtotal",
      interior: C.subtle,
      bold: true,
      borders: [
        ["Top", "Continuous", 1, C.controlBorder],
        ["Bottom", "Continuous", 1, C.controlBorder],
        ["Left", "Continuous", 1, C.border],
        ["Right", "Continuous", 1, C.border],
      ],
    },
    {
      name: "Total",
      interior: C.primarySoft,
      bold: true,
      borders: [
        ["Top", "Continuous", 1, C.primary],
        ["Bottom", "Double", 3, C.primary],
        ["Left", "Continuous", 1, C.border],
        ["Right", "Continuous", 1, C.border],
      ],
    },
  ];

  for (const v of variants) {
    const baseFont = { FontName: "Tahoma", Size: 10, ...(v.bold ? { Bold: 1 } : {}), Color: C.text };
    const mutedFont = { FontName: "Tahoma", Size: 10, ...(v.bold ? { Bold: 1 } : {}), Color: C.muted };
    styles.push(
      buildStyleXML(`${v.name}Ward`, {
        alignment: { Horizontal: "Left", Vertical: "Center", WrapText: 1 },
        borders: v.borders,
        font: baseFont,
        interior: v.interior,
      }),
      buildStyleXML(`${v.name}Text`, {
        alignment: { Horizontal: "Left", Vertical: "Center", WrapText: 1 },
        borders: v.borders,
        font: baseFont,
        interior: v.interior,
      }),
      buildStyleXML(`${v.name}Center`, {
        alignment: { Horizontal: "Center", Vertical: "Center", WrapText: 1 },
        borders: v.borders,
        font: baseFont,
        interior: v.interior,
      }),
      buildStyleXML(`${v.name}Incomplete`, {
        alignment: { Horizontal: "Right", Vertical: "Center" },
        borders: v.borders,
        font: mutedFont,
        interior: v.interior,
      }),
      buildStyleXML(`${v.name}Num0`, {
        alignment: { Horizontal: "Right", Vertical: "Center" },
        borders: v.borders,
        font: baseFont,
        interior: v.interior,
        numberFormat: "#,##0",
      }),
      buildStyleXML(`${v.name}Num2`, {
        alignment: { Horizontal: "Right", Vertical: "Center" },
        borders: v.borders,
        font: baseFont,
        interior: v.interior,
        numberFormat: "#,##0.00",
      }),
      buildStyleXML(`${v.name}Num3`, {
        alignment: { Horizontal: "Right", Vertical: "Center" },
        borders: v.borders,
        font: baseFont,
        interior: v.interior,
        numberFormat: "#,##0.000",
      }),
    );
  }
  return "<Styles>" + styles.join("") + "</Styles>";
}

function cellXML(value, type, styleId, mergeAcross = 0) {
  const mergeAttr = mergeAcross > 0 ? ` ss:MergeAcross="${mergeAcross}"` : "";
  const styleAttr = styleId ? ` ss:StyleID="${styleId}"` : "";
  return `<Cell${styleAttr}${mergeAttr}><Data ss:Type="${type}">${xmlEscape(value)}</Data></Cell>`;
}

export function spreadsheetXML(result) {
  const isDailyAll = result.kind === "daily-all";
  const columns = result.columns ?? [];
  const rows = result.rows ?? [];
  const colCount = columns.length;
  const mergeAcross = Math.max(0, colCount - 1);
  const widths = calculateColumnWidths(columns, rows);
  const headerHeight = calculateHeaderHeight(columns, widths);
  const signMergeAcross = Math.max(0, Math.min(4, colCount - 2));

  const titleRows = [
    `<Row ss:Height="26">${cellXML(result.title, "String", "ReportTitle", mergeAcross)}</Row>`,
    `<Row ss:Height="20">${cellXML(REPORT_ORGANIZATION, "String", "ReportOrg", mergeAcross)}</Row>`,
    `<Row ss:Height="18">${cellXML(result.period, "String", "ReportPeriod", mergeAcross)}</Row>`,
    `<Row ss:Height="18">${cellXML(result.scope, "String", "ReportMeta", mergeAcross)}</Row>`,
    `<Row ss:Height="18">${cellXML(result.statusText, "String", "ReportMeta", mergeAcross)}</Row>`,
  ];
  if (isDailyAll) {
    titleRows.push(
      `<Row ss:Height="20">${cellXML("แพทย์เวร", "String", "SignLabel")}${cellXML("", "String", "SignLine", signMergeAcross)}</Row>`,
      `<Row ss:Height="20">${cellXML("พยาบาลเวรตรวจการ", "String", "SignLabel")}${cellXML("", "String", "SignLine", signMergeAcross)}</Row>`,
    );
  }

  const spacerRow = `<Row ss:Height="8">${cellXML("", "String", "Spacer")}</Row>`;
  const headerRow1Based = titleRows.length + 2; // title rows + spacer + table header row

  const tableHeaderRow = `<Row ss:Height="${headerHeight}">` + columns.map((col, i) =>
    cellXML(reportColumnLabel(col), "String", i === 0 ? "HeaderLeft" : "HeaderCenter")
  ).join("") + "</Row>";

  const bodyRows = rows.map((row, rowIdx) => {
    const special = rowVariant(row);
    const variant = special ?? (rowIdx % 2 === 0 ? "Even" : "Odd");
    const height = special === "Total" ? 23 : special === "Subtotal" ? 22 : 21;
    const cells = row.map((rawCell, colIdx) => {
      const column = columns[colIdx];
      const value = reportCellValue(rawCell, column);
      const numeric = typeof value === "number";
      if (numeric) {
        const digits = reportCellDigits(value, column, result.kind);
        const fmtKey = digits === 3 ? "Num3" : digits === 2 ? "Num2" : "Num0";
        return cellXML(value, "Number", `${variant}${fmtKey}`);
      }
      const text = value == null ? "" : String(value);
      let kindKey = "Text";
      if (colIdx === 0) {
        kindKey = "Ward";
      } else if (result.kind === "occupancy" && INCOMPLETE_SHIFT_RE.test(text)) {
        kindKey = "Incomplete";
      } else if (SHORT_CENTER_COLUMNS.has(column) || (special === "Subtotal" && (text === "รวม" || text === "รวมเดือน"))) {
        kindKey = "Center";
      }
      return cellXML(text, "String", `${variant}${kindKey}`);
    }).join("");
    return `<Row ss:Height="${height}">${cells}</Row>`;
  });

  const notes = [
    ...(bedReportNotes[result.kind] ? [bedReportNotes[result.kind]] : []),
    ...(isDailyAll ? ["หากไม่มีรายชื่อตึก แสดงว่าในวันดังกล่าว ตึกยังไม่มีการบันทึกข้อมูล"] : []),
  ];
  const footerRows = notes.length
    ? [spacerRow, ...notes.map(note => `<Row ss:Height="19">${cellXML(note, "String", "Note", mergeAcross)}</Row>`)]
    : [];

  const columnDefs = widths.map(w => `<Column ss:AutoFitWidth="0" ss:Width="${w}"/>`).join("");
  const freezeVertical = colCount > 1
    ? "<SplitVertical>1</SplitVertical><LeftColumnRightPane>1</LeftColumnRightPane><ActivePane>0</ActivePane>"
    : "";
  const namesXML = `<Names><NamedRange ss:Name="Print_Titles" ss:RefersTo="='รายงาน'!R1:R${headerRow1Based}"/></Names>`;
  const worksheetOptions =
    '<WorksheetOptions xmlns="urn:schemas-microsoft-com:office:excel">' +
    "<PageSetup>" +
    '<Layout x:Orientation="Landscape"/>' +
    '<Footer x:Data="&amp;L' + xmlEscape(REPORT_ORGANIZATION) + '&amp;Rหน้า &amp;P / &amp;N"/>' +
    '<PageMargins x:Bottom="0.5" x:Left="0.35" x:Right="0.35" x:Top="0.5"/>' +
    "</PageSetup>" +
    "<FitToPage/>" +
    "<Print>" +
    "<ValidPrinterInfo/>" +
    "<PaperSizeIndex>9</PaperSizeIndex>" +
    "<FitWidth>1</FitWidth>" +
    "<FitHeight>0</FitHeight>" +
    "</Print>" +
    "<FreezePanes/>" +
    "<FrozenNoSplit/>" +
    `<SplitHorizontal>${headerRow1Based}</SplitHorizontal>` +
    `<TopRowBottomPane>${headerRow1Based}</TopRowBottomPane>` +
    freezeVertical +
    "</WorksheetOptions>";

  return '<?xml version="1.0" encoding="UTF-8"?><?mso-application progid="Excel.Sheet"?>' +
    '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"' +
    ' xmlns:o="urn:schemas-microsoft-com:office:office"' +
    ' xmlns:x="urn:schemas-microsoft-com:office:excel"' +
    ' xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">' +
    buildStylesXML() +
    '<Worksheet ss:Name="รายงาน">' +
    namesXML +
    "<Table>" +
    columnDefs +
    titleRows.join("") +
    spacerRow +
    tableHeaderRow +
    bodyRows.join("") +
    footerRows.join("") +
    "</Table>" +
    worksheetOptions +
    "</Worksheet></Workbook>";
}
export function printColumnGroups(result) {
  const count = result.columns.length;
  if (count <= 16) return [Array.from({ length: count }, (_, i) => i)];
  const contextColumns = {
    daily: 3, "daily-all": 2, monthly: 3, "census-day": 3, "census-month": 3, specialty: 3,
  };
  const fixed = Array.from({ length: contextColumns[result.kind] ?? 1 }, (_, i) => i);
  const rest = Array.from({ length: count }, (_, i) => i).filter(i => !fixed.includes(i));
  const groups = [];
  for (let i = 0; i < rest.length; i += 9) groups.push([...fixed, ...rest.slice(i, i+9)]);
  return groups;
}
/** Display-only summary; stocks are never summed across shifts. */
export function dailyReportSummary(entries, wards, shifts, filters) {
  const oneShift = filters.kind === "daily-all" && filters.shift && filters.shift !== "all";
  const supported = shifts.filter(s => [1, 2, 3].includes(s.legacy_shift_id));
  const expected = supported.filter(s => oneShift ? String(s.id) === filters.shift : s.is_active);
  const selectedWards = wards.filter(w => !filters.ward || w.id === filters.ward);
  const scopedEntries = entries.filter(e => selectedWards.some(w => w.id === e.ward_id) && (filters.status === "all" || e.status === filters.status) && (!oneShift || String(e.shift_type_id) === filters.shift));
  const selectedEntries = scopedEntries.filter(e => [1,2,3].includes(shifts.find(s => s.id === e.shift_type_id)?.legacy_shift_id));
  const snapshots = selectedWards.map(ward => dailySnapshot(selectedEntries.filter(e => e.ward_id === ward.id), shifts)).filter(Boolean);
  const complete = expected.length ? selectedWards.filter(w => expected.every(s => selectedEntries.some(e => e.ward_id === w.id && e.shift_type_id === s.id))) : [];
  const missing = selectedWards.filter(w => !complete.includes(w));
  if (scopedEntries.some(e => !shifts.some(s => s.id === e.shift_type_id))) return { available: false, complete, missing, total: selectedWards.length, note: "ยังสรุปยอดไม่ได้ เนื่องจากข้อมูลเวรบางรายการไม่มีลำดับเวรให้ตรวจสอบ กรุณาดูค่าจากตารางรายงาน" };
  if (!snapshots.length) return { available: false, complete, missing, total: selectedWards.length };
  const closing = snapshots.reduce((n,s) => n+s.closing,0), received = snapshots.reduce((n,s) => n+s.received,0), discharged = snapshots.reduce((n,s) => n+s.discharged,0);
  const vacancies = snapshots.map(s=>s.vacant);
  const vacant = vacancies.every(n=>n!=null) ? vacancies.reduce((n,v)=>n+v,0) : null;
  const beds = vacant == null ? null : vacant + closing;
  return { available:true, closing,received,discharged,vacant,occupancy:beds>0?closing*100/beds:null, complete,missing,total:selectedWards.length };
}
