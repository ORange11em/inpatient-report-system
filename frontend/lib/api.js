export const SESSION_EXPIRED_EVENT = "inpatient-session-expired";

export class ApiError extends Error {
  constructor(status, detail, { errorRefId = null, isProxyError = false } = {}) {
    super("API request failed");
    this.status = status;
    this.detail = detail;
    this.errorRefId = errorRefId;
    this.isProxyError = isProxyError;
  }
}

export async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
  if (options.body !== undefined && !isFormData) headers.set("Content-Type", "application/json");
  if (options.csrfToken) headers.set("X-CSRF-Token", options.csrfToken);

  let response;
  try {
    response = await fetch("/api/v1" + path, {
      method: options.method || "GET",
      credentials: "include",
      cache: "no-store",
      headers,
      body: options.body === undefined ? undefined : isFormData ? options.body : JSON.stringify(options.body)
    });
  } catch {
    throw new ApiError(0, "network_connection_failed", { isProxyError: true });
  }

  if (response.status === 204) return null;
  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await response.json() : null;
  if (!response.ok) {
    const detail = data && (data.code ? data : data.detail);
    const errorRefId =
      (detail && typeof detail === "object" && !Array.isArray(detail) && detail.error_ref_id) ||
      (data && data.error_ref_id) ||
      null;
    if (response.status === 401 && detail === "authentication_required" &&
        path !== "/auth/me" && path !== "/auth/csrf" && typeof window !== "undefined") {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    }
    throw new ApiError(response.status, detail, {
      errorRefId,
      isProxyError: !isJson && response.status >= 500,
    });
  }
  return data;
}

const messages = {
  pressure_changed: "ข้อมูลแผลกดทับของวันนี้เปลี่ยนแล้ว กรุณาเปิดรายการอีกครั้งก่อนบันทึก",
  shift_not_found_or_inactive: "ไม่พบเวรที่เลือกหรือเวรนี้ถูกปิดใช้งาน",
  readmission_changed: "ข้อมูลการกลับมารักษาซ้ำเดือนนี้ถูกแก้ไขแล้ว กรุณาเปิดรายการอีกครั้งก่อนบันทึก",
  afternoon_entry_required: "กรุณาบันทึกเวรบ่ายของวันที่เลือกก่อน หากยืนยันแล้วให้ผู้ดูแลส่งกลับแก้ไข",
  afternoon_fields_only: "ข้อมูลแยกสาขาและแผลกดทับบันทึกได้ในเวรบ่าย",
  bed_count_required: "กรุณาระบุจำนวนเตียง",
  authentication_required: "หมดเวลาใช้งาน กรุณาเข้าสู่ระบบอีกครั้ง",
  csrf_validation_failed: "การยืนยันคำขอหมดอายุ กรุณาโหลดหน้าใหม่",
  ward_access_denied: "บัญชีนี้ไม่มีสิทธิ์ดูข้อมูลหอผู้ป่วยที่เลือก",
  ward_write_denied: "บัญชีนี้ไม่มีสิทธิ์แก้ไขข้อมูลหอผู้ป่วยที่เลือก",
  daily_entry_already_exists: "รายการนี้มีอยู่แล้ว กรุณาเปิดรายการเดิมจากประวัติ",
  confirmed_entry_is_read_only: "รายการยืนยันแล้ว แก้ไขไม่ได้",
  entry_version_conflict: "รายการถูกเปลี่ยนจากหน้าต่างอื่น กรุณาโหลดข้อมูลใหม่",
  entry_state_or_version_conflict: "สถานะรายการเปลี่ยนแล้ว กรุณาโหลดข้อมูลใหม่",
  occupancy_rules_not_approved: "ยังไม่เปิดคำนวณอัตราการครองเตียง เพราะรอยืนยันสูตรและฐานจำนวนเตียง",
  capacity_period_overlap: "ช่วงวันที่ความจุเตียงซ้อนกับช่วงที่บันทึกไว้",
  shift_mapping_missing_or_inactive: "ยังไม่มีประเภทเวรที่จับคู่กับรหัสนี้",
  ward_mapping_missing_or_inactive: "ยังไม่มีหอผู้ป่วยที่จับคู่กับรหัสนี้",
  invalid_current_password: "รหัสผ่านเดิมไม่ถูกต้อง กรุณาตรวจสอบแล้วลองใหม่",
  password_policy_violation: "รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร ตัวพิมพ์ใหญ่ (A–Z) อย่างน้อย 1 ตัว และอักษรพิเศษอย่างน้อย 1 ตัว",
  username_or_role_already_exists: "ชื่อบัญชีนี้มีอยู่แล้ว หรือมีการกำหนดสิทธิ์หอผู้ป่วยซ้ำกัน",
  user_not_found: "ไม่พบบัญชีผู้ใช้ที่ต้องการ",
  cannot_modify_own_admin_access: "ไม่สามารถปิดใช้งานหรือถอดสิทธิ์ผู้ดูแลระบบของบัญชีที่กำลังใช้งานอยู่ได้",
  system_admin_required: "หน้านี้สำหรับผู้ดูแลระบบเท่านั้น",
  ward_not_found_or_inactive: "ไม่พบหอผู้ป่วยที่เลือก หรือหอผู้ป่วยถูกปิดใช้งาน",
  ward_code_already_exists: "รหัสหอผู้ป่วยนี้มีอยู่ในระบบแล้ว กรุณาใช้รหัสอื่น",
  shift_code_or_legacy_id_already_exists: "รหัสเวรนี้มีอยู่ในระบบแล้ว กรุณาใช้รหัสอื่น",
  shift_not_found: "ไม่พบข้อมูลประเภทเวรที่ต้องการแก้ไข",
  capacity_date_order_invalid: "วันที่สิ้นสุดต้องไม่อยู่ก่อนวันที่เริ่มใช้งาน",
  invalid_sql_file_extension: "กรุณาเลือกไฟล์นามสกุล .sql เท่านั้น",
  empty_sql_file: "ไฟล์ .sql ว่างเปล่า ไม่มีข้อมูลสำหรับนำเข้า",
  sql_file_too_large: "ไฟล์ .sql มีขนาดใหญ่เกินขีดจำกัด 25 MB",
  invalid_binary_file: "ไฟล์มีข้อมูลไบนารีที่ไม่ถูกต้อง กรุณาอัปโหลดไฟล์ .sql แบบข้อความเท่านั้น",
  unsupported_sql_encoding: "ไม่สามารถอ่านรหัสภาษาในไฟล์ .sql ได้ (รองรับ UTF-8 และ TIS-620/Windows-874)",
  no_importable_rows_found: "ไม่พบข้อมูลในตารางที่รองรับการนำเข้าในไฟล์ .sql นี้",
  no_insert_statements_found: "ไม่พบคำสั่ง INSERT ของตารางระบบผู้ป่วยในในไฟล์ .sql นี้",
  too_many_sql_rows: "ไฟล์ .sql มีจำนวนแถวเกินขีดจำกัด 50,000 แถว กรุณาแบ่งไฟล์ก่อนอัปโหลด",
  import_batch_not_found: "ไม่พบชุดข้อมูลนำเข้าที่เลือก",
  import_batch_cancelled: "ชุดข้อมูลนำเข้านี้ถูกยกเลิกไปแล้ว ไม่สามารถแก้ไขหรือดำเนินการต่อได้",
  import_batch_processing: "ชุดข้อมูลนี้กำลังประมวลผลอยู่ กรุณารอจนกว่าแถบความคืบหน้าจะเสร็จสมบูรณ์",
  staging_row_not_found: "ไม่พบรายการข้อมูลในตารางพักข้อมูล",
  staging_row_already_imported: "รายการนี้ถูกนำเข้าสู่ระบบจริงแล้ว ไม่สามารถแก้ไขได้",
  no_valid_rows_to_import: "ไม่มีรายการที่ถูกต้องพร้อมนำเข้า กรุณาตรวจสอบหรือแก้ไขข้อมูลก่อน",
  cannot_cancel_after_import: "ไม่สามารถยกเลิกชุดข้อมูลที่มีการนำเข้าสู่ระบบจริงไปแล้วได้",
  no_rows_selected: "กรุณาเลือกรายการอย่างน้อย 1 รายการ",
  afternoon_entry_not_found: "ไม่พบรายการเวรบ่ายที่รองรับข้อมูลแยกสาขา",
  staging_tables_missing: "ยังไม่ได้ติดตั้งหรืออัปเดตตารางพักข้อมูล (Staging) กรุณารัน Database Migration (alembic upgrade head)",
  database_connection_failed: "การเชื่อมต่อฐานข้อมูลล้มเหลว กรุณาตรวจสอบสถานะ PostgreSQL และการตั้งค่าการเชื่อมต่อ",
  processing_timeout: "ประมวลผลเกินเวลาที่กำหนด กรุณารีเฟรชหน้าเพื่อตรวจสอบสถานะในประวัติการนำเข้า",
  staging_write_failed: "บันทึกข้อมูลลงตารางพักข้อมูล (Staging) ไม่สำเร็จ กรุณาตรวจสอบบันทึกการทำงานของเซิร์ฟเวอร์",
  out_of_memory: "หน่วยความจำไม่เพียงพอสำหรับประมวลผลไฟล์นี้ กรุณาแบ่งไฟล์ .sql ให้เล็กลง",
  import_processing_failed: "ประมวลผลไฟล์นำเข้าไม่สำเร็จ กรุณาตรวจสอบรหัสอ้างอิงในบันทึกการทำงานของระบบ",
  backup_export_failed: "ไม่สามารถสร้างไฟล์สำรองข้อมูลได้ กรุณาลองใหม่อีกครั้ง",
  invalid_backup_file_extension: "กรุณาเลือกไฟล์สำรองนามสกุล .json.gz หรือ .json เท่านั้น",
  backup_file_too_large: "ไฟล์สำรองข้อมูลมีขนาดใหญ่เกินขีดจำกัด 50 MB",
  empty_backup_file: "ไฟล์สำรองข้อมูลว่างเปล่า",
  invalid_backup_gzip: "ไม่สามารถแตกไฟล์บีบอัดได้ กรุณาตรวจสอบว่าไฟล์ไม่เสียหาย",
  invalid_backup_json: "รูปแบบข้อมูลในไฟล์สำรองไม่ถูกต้อง",
  invalid_backup_payload: "รูปแบบไฟล์สำรองไม่ถูกต้อง",
  invalid_backup_structure: "โครงสร้างข้อมูลในไฟล์สำรองไม่สมบูรณ์",
  unsupported_backup_format: "ไม่รองรับรูปแบบไฟล์สำรองนี้ (ต้องเป็นไฟล์สำรองจากระบบผู้ป่วยในรุ่นปัจจุบัน)",
  backup_checksum_mismatch: "ไฟล์สำรองไม่ผ่านการตรวจสอบความถูกต้อง (ข้อมูลอาจถูกแก้ไขหรือเสียหาย)",
  backup_missing_active_admin: "ไฟล์สำรองนี้ไม่มีบัญชีผู้ดูแลระบบที่เปิดใช้งานอยู่ จึงไม่สามารถกู้คืนได้",
  backup_restore_failed: "ไม่สามารถกู้คืนข้อมูลจากไฟล์สำรองได้ ข้อมูลเดิมในระบบยังคงปลอดภัย",
  network_connection_failed: "ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์ได้ กรุณาตรวจสอบเครือข่ายและสถานะบริการหลังบ้าน"
};

function appendRef(text, refId) {
  return refId ? `${text} (รหัสอ้างอิง: ${refId})` : text;
}

export function getErrorMessage(error, fallback = "ทำรายการไม่สำเร็จ กรุณาลองใหม่") {
  const refId = error?.errorRefId || (error?.detail && typeof error.detail === "object" ? error.detail.error_ref_id : null);
  if (error && error.status === 0) return messages.network_connection_failed;
  if (error && error.status === 401) return messages.authentication_required;
  if (error && error.status === 403 && error.detail === "ward_access_denied") return messages.ward_access_denied;
  if (error && error.status === 403 && error.detail === "ward_write_denied") return messages.ward_write_denied;
  if (error && error.status === 403 && error.detail === "system_admin_required") return messages.system_admin_required;
  if (error && error.detail && typeof error.detail === "object" && !Array.isArray(error.detail)) {
    if (error.detail.message) return appendRef(String(error.detail.message), refId);
    if (error.detail.code && messages[error.detail.code]) return appendRef(messages[error.detail.code], refId);
  }
  if (error && typeof error.detail === "string" && messages[error.detail]) return appendRef(messages[error.detail], refId);
  if (error && Array.isArray(error.detail)) {
    const joined = error.detail.map(item => String(item?.msg || "")).join(" ");
    if (joined.includes("password_policy_violation")) return messages.password_policy_violation;
  }
  if (error && error.status === 422) return "ข้อมูลไม่ผ่านการตรวจ กรุณาตรวจช่องที่กรอกแล้วลองอีกครั้ง";
  if (error && error.status === 409) return "ข้อมูลขัดแย้งกับรายการที่บันทึกไว้ กรุณาโหลดข้อมูลใหม่";
  if (error && error.status === 504) return appendRef(messages.processing_timeout, refId);
  if (error && (error.status === 502 || error.status === 503)) {
    return appendRef("ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์หลังบ้านหรือฐานข้อมูลได้ กรุณาตรวจสอบสถานะบริการ Backend และ PostgreSQL", refId);
  }
  if (error && error.status >= 500 && error.isProxyError) {
    return appendRef("การเชื่อมต่อกับเซิร์ฟเวอร์หลังบ้านถูกตัดขาดหรือเกินเวลาที่กำหนด กรุณาตรวจสอบสถานะงานในประวัติการนำเข้า", refId);
  }
  if (error && error.status >= 500) {
    return appendRef("เซิร์ฟเวอร์เกิดข้อผิดพลาดระหว่างประมวลผล กรุณาตรวจสอบบันทึกการทำงานของระบบ", refId);
  }
  return appendRef(fallback, refId);
}
