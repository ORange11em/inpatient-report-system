# บันทึกข้อมูลประจำวันและการคำนวณ

เริ่มจาก [สรุปการเปลี่ยนแปลง](IMPLEMENTATION_SUMMARY.md) และ [ผลทดสอบ](TEST_RESULTS.md) ฐานใหม่ก่อนงาน 402c81e ต้นฉบับ PHP 40ef242 งานนี้จำกัดที่ข้อมูลรายเวร การเก็บข้อมูลประกอบ และการตรวจผล

| หัวข้อ | เอกสาร |
|---|---|
| เส้นทาง | [ระบบเดิม](LEGACY_WORKFLOW.md) · [ระบบใหม่](CURRENT_WORKFLOW.md) · [ช่องว่าง](DAILY_ENTRY_GAPS.md) |
| คำนวณ | [PT](PT_FORMULAS.md) · [NB](NB_FORMULAS.md) · [ยกยอด 20 กรณี](SHIFT_CARRY_FORWARD.md) · [เตียง](BED_CAPACITY.md) |
| รายเวร | [ประเภทผู้ป่วย](PATIENT_CLASSIFICATION.md) · [บุคลากร](STAFF_MAPPING.md) |
| ส่วนเสริม | [เวรบ่าย](AFTERNOON_SHIFT.md) · [สาขา](SPECIALTY_ENTRY.md) · [ตัวชี้วัด](INDICATOR_ENTRY.md) |
| ตรวจสอบ | [Validation](VALIDATION_RULES.md) · [ธุรกรรม](DATA_INTEGRITY.md) · [กรณีทดสอบ](TEST_CASES.md) |

## บัญชีหลักฐาน

**OBSERVED** REA 7.1.0 Evidence ID `ev_b705ec5adb0b78fd13c64c7a92beae52a39524b12e0a58489d8ab594e19c2ffa` ชุด JavaScript SHA-256 `0d7487736f4c2f580abc17e925a3cd2ee19c80e43b3a6a8e022975b91f92fe6a` แยก counts และ validation จาก insert_data และ edit_data รวม 4 ไฟล์ ร่วมกับ dp.js, jQuery และ datepicker พบ calPatientPT, calPatientNB และ chkData ใน semantic graph ตรวจ onkeyup และ onsubmit จาก HTML จริง dp.js ตั้ง datepicker แบบพุทธศักราช

**DERIVED** ตีความผลรับรวมเป็นพจน์ย่อยและยกยอดเป็นผลต่างจากคำสั่ง SQL กับเลขคณิตที่ตรวจซ้ำด้วย PHP CLI ระบุแยกเมื่อจอไม่ได้แสดงค่ากลาง

**UNKNOWN** REA เป็น static analysis จำกัดการขยาย alias 512 สถานะ ไม่รับรอง dynamic path หรือผลรัน เบราว์เซอร์ที่ตรวจเป็นระบบใหม่ ตรวจ PHP, SQL และ Python จากซอร์สโดยตรง ผล PHP CLI ไม่ยืนยัน session, SQL mode หรือฐานข้อมูลใช้งานจริง
