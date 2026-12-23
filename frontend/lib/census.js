export const flowFields = [
  ["on", "คงพยาบาล", "วานนี้"], ["in", "การรับ", "รับใหม่"], ["move", "การรับ", "รับย้าย"],
  ["home", "จำหน่าย", "กลับบ้าน"], ["move_b", "จำหน่าย", "ย้ายตึก"], ["send", "จำหน่าย", "ส่งต่อ"],
  ["dead", "จำหน่าย", "ตาย"], ["non_voluntary", "จำหน่าย", "ไม่สมัครใจอยู่"]
];
export const referSubtypeFields = [
  ["send_self", "ส่งต่อโดยไปเอง"],
  ["send_ambulance", "ส่งต่อโดยรถโรงพยาบาล"],
  ["send_intubated", "ส่งต่อโดยใส่ท่อ (วิกฤต)"],
];
export const REFER_WORKLOAD_HOURS = {
  send_self: 0.0,
  send_ambulance: 1.5,
  send_intubated: 7.5,
};
export const types = [5, 4, 3, 2, 1];
export const staff = ["HN", "RN", "TN", "PN", "AID"];
export const specialties = ["obs","nb","gyn","surg","med","psych","skin","ped","ortho","eye","ent","dent","neuro_surg"];
export const groups = ["pt", "nb"];
export const countFields = [
  ...groups.flatMap(group => [
    ...flowFields.map(([code]) => code),
    ...referSubtypeFields.map(([code]) => code),
    "ad",
  ].map(code => group + "_" + code)),
  ...types.map(i => "patient_type" + i), ...staff.map(s => "em_" + s.toLowerCase())
];

function parseCount(value) {
  return value === "" || value == null || !Number.isFinite(Number(value)) ? null : Number(value);
}

export function referTotal(values, group) {
  const keys = referSubtypeFields.map(([code]) => `${group}_${code}`);
  if (keys.some(key => Object.prototype.hasOwnProperty.call(values, key))) {
    const parsed = keys.map(key => parseCount(values[key]));
    if (parsed.some(v => v === null)) return null;
    const sum = parsed.reduce((acc, v) => acc + v, 0);
    if (sum > 0) return sum;
  }
  return parseCount(values[`${group}_send`]);
}

export function extraReferWorkloadHours(values) {
  return referSubtypeFields.reduce(
    (sum, [code]) => sum + Number(values[`pt_${code}`] || 0) * REFER_WORKLOAD_HOURS[code],
    0
  );
}

export function shiftProductivityPreview(values, weights = [12, 7.5, 5.5, 3.5, 1.5]) {
  const staffTotal = staff.reduce((sum, code) => sum + Number(values[`em_${code.toLowerCase()}`] || 0), 0);
  const hours = 7 * staffTotal;
  const extraReferHours = extraReferWorkloadHours(values);
  if (!hours) return { hours: 0, extraReferHours, totalNursingHours: null, productivity: null };
  const workload = types.reduce((sum, type, idx) => sum + Number(values[`patient_type${type}`] || 0) * weights[idx], 0);
  const totalNursingHours = workload / 3 + extraReferHours;
  const productivity = extraReferHours === 0 ? (workload * 100) / (3 * hours) : (totalNursingHours / hours) * 100;
  return { hours, extraReferHours, totalNursingHours, productivity };
}

export function patientDays(values, group) {
  const count = key => Number(values[group + "_" + key] || 0);
  const send = referTotal(values, group) ?? 0;
  const paid = count("home") + count("move_b") + send + count("dead") + count("non_voluntary");
  return count("on") + count("in") + count("move") - paid + count("ad");
}
