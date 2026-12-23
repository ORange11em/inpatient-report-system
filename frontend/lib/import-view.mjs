/** Pure presentation, progress tracking, & grouping helpers for Wave 3 Web SQL Import & Staging. */

export const BATCH_STATUS_META = {
  queued: { label: "รอคิวประมวลผล", tone: "info", badgeStatus: "unconfirmed" },
  processing: { label: "กำลังประมวลผล", tone: "info", badgeStatus: "unconfirmed" },
  uploaded: { label: "อัปโหลดแล้ว", tone: "info", badgeStatus: "unconfirmed" },
  validated: { label: "ตรวจสอบแล้ว", tone: "info", badgeStatus: "unconfirmed" },
  completed: { label: "นำเข้าเสร็จสมบูรณ์", tone: "success", badgeStatus: "confirmed" },
  completed_with_issues: { label: "นำเข้าบางส่วน (ยังมีรายการค้าง)", tone: "warning", badgeStatus: "unrecorded" },
  cancelled: { label: "ยกเลิกแล้ว", tone: "neutral", badgeStatus: "readonly" },
  failed: { label: "ประมวลผลไม่สำเร็จ", tone: "danger", badgeStatus: "overdue" },
};

export const PROGRESS_STEPS = [
  { key: "uploading", label: "1. กำลังอัปโหลดไฟล์" },
  { key: "parsing", label: "2. กำลังอ่านข้อมูล SQL" },
  { key: "checking_structure", label: "3. กำลังตรวจสอบโครงสร้าง" },
  { key: "checking_duplicates", label: "4. กำลังตรวจสอบข้อมูลซ้ำ" },
  { key: "validating", label: "5. กำลังตรวจสอบความถูกต้อง" },
  { key: "staging_insert", label: "6. กำลังบันทึกข้อมูลลง Staging" },
  { key: "summarizing", label: "7. กำลังสร้างสรุปผล" },
  { key: "completed", label: "8. ประมวลผลสำเร็จ" },
];

export const ROW_STATUS_META = {
  pending: { label: "รอตรวจสอบ", tone: "neutral", badgeStatus: "readonly" },
  valid: { label: "ถูกต้องพร้อมนำเข้า", tone: "success", badgeStatus: "confirmed" },
  error: { label: "ข้อมูลผิดพลาด", tone: "danger", badgeStatus: "overdue" },
  duplicate: { label: "ข้อมูลซ้ำ", tone: "warning", badgeStatus: "unrecorded" },
  skipped: { label: "ข้ามแล้ว", tone: "neutral", badgeStatus: "readonly" },
  imported: { label: "นำเข้าแล้ว", tone: "info", badgeStatus: "unconfirmed" },
};

export const ROW_STATUS_FILTER_OPTIONS = [
  { value: "all", label: "ทุกสถานะ" },
  { value: "error", label: "ข้อมูลผิดพลาด" },
  { value: "duplicate", label: "ข้อมูลซ้ำ" },
  { value: "valid", label: "ถูกต้องพร้อมนำเข้า" },
  { value: "skipped", label: "ข้ามแล้ว" },
  { value: "imported", label: "นำเข้าแล้ว" },
];

export const TABLE_FILTER_OPTIONS = [
  { value: "all", label: "ทุกตาราง" },
  { value: "data_all", label: "ข้อมูลผู้ป่วยในประจำเวร (data_all)" },
  { value: "data_split_patient", label: "ข้อมูลแยกตามสาขา (data_split_patient)" },
  { value: "pressure", label: "ตัวชี้วัดแผลกดทับ (pressure)" },
  { value: "readmit", label: "ตัวชี้วัดกลับมารักษาซ้ำ (readmit)" },
  { value: "tb_news", label: "ข่าวประชาสัมพันธ์ (tb_news)" },
  { value: "data_confirm", label: "ประวัติการยืนยันข้อมูล (data_confirm)" },
];

export function isBatchInProgress(status) {
  return status === "queued" || status === "processing";
}

export function getProgressStepState(stepKey, currentStage, batchStatus) {
  if (batchStatus === "failed") {
    return stepKey === currentStage ? "failed" : "pending";
  }
  const currentIdx = PROGRESS_STEPS.findIndex(item => item.key === currentStage);
  const stepIdx = PROGRESS_STEPS.findIndex(item => item.key === stepKey);
  if (currentIdx < 0 || stepIdx < 0) return "pending";
  if (currentStage === "completed") return "done";
  if (stepIdx < currentIdx) return "done";
  if (stepIdx === currentIdx) return "active";
  return "pending";
}

export function formatElapsedSeconds(seconds) {
  const num = Number(seconds || 0);
  if (!Number.isFinite(num) || num < 0) return "0.0 วินาที";
  if (num < 60) return `${num.toFixed(1)} วินาที`;
  const mins = Math.floor(num / 60);
  const rem = Math.round(num % 60);
  return `${mins} นาที ${rem} วินาที`;
}

export function formatFileSize(bytes) {
  const value = Number(bytes || 0);
  if (!Number.isFinite(value) || value <= 0) return "0 B";
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatThaiTimestamp(value) {
  if (!value) return "—";
  const date = value instanceof Date ? value : new Date(value);
  if (!Number.isFinite(date.getTime())) return "—";
  const datePart = new Intl.DateTimeFormat("th-TH-u-ca-buddhist-nu-latn", {
    timeZone: "Asia/Bangkok",
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(date);
  const timePart = new Intl.DateTimeFormat("th-TH-u-nu-latn", {
    timeZone: "Asia/Bangkok",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(date);
  return `${datePart} ${timePart} น.`;
}

export function getBatchStatusMeta(status) {
  return BATCH_STATUS_META[status] || { label: status || "ไม่ทราบสถานะ", tone: "neutral", badgeStatus: "readonly" };
}

export function getRowStatusMeta(status) {
  return ROW_STATUS_META[status] || { label: status || "ไม่ทราบสถานะ", tone: "neutral", badgeStatus: "readonly" };
}

export function groupEditableFields(sourceTable, editableFields = []) {
  const byName = new Map(editableFields.map(item => [item.field, item]));
  const pick = names => names.map(name => byName.get(name)).filter(Boolean);

  if (sourceTable === "data_all") {
    return [
      { title: "ข้อมูลหลักของเวร", fields: pick(["ward", "idate", "wage_type_id", "amount_bed", "i_status"]) },
      { title: "ยอดผู้ป่วยทั่วไป (PT)", fields: pick(["pt_on", "pt_in", "pt_move", "pt_home", "pt_move_b", "pt_send", "pt_dead", "pt_non_voluntary", "pt_ad"]) },
      { title: "ยอดทารกแรกเกิด (NB)", fields: pick(["nb_on", "nb_in", "nb_move", "nb_home", "nb_move_b", "nb_send", "nb_dead", "nb_non_voluntary", "nb_ad"]) },
      { title: "จำแนกประเภทผู้ป่วย", fields: pick(["patient_type1", "patient_type2", "patient_type3", "patient_type4", "patient_type5"]) },
      { title: "อัตรากำลังบุคลากรและเวลาเดิม", fields: pick(["em_hn", "em_rn", "em_tn", "em_pn", "em_aid", "last_date", "user_update"]) },
    ].filter(group => group.fields.length > 0);
  }

  if (sourceTable === "data_split_patient") {
    return [
      { title: "ข้อมูลหลัก", fields: pick(["ward", "idate"]) },
      { title: "ห้องสามัญ (_n)", fields: editableFields.filter(item => item.field.endsWith("_n")) },
      { title: "ห้องพิเศษ (_s)", fields: editableFields.filter(item => item.field.endsWith("_s")) },
    ].filter(group => group.fields.length > 0);
  }

  return [{ title: "รายละเอียดข้อมูล", fields: editableFields }];
}
