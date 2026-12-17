# รายการตรวจตาม Master Prompt

| Phase | ขอบเขต | สถานะ |
|---|---|---|
| 0 | ตรวจเอกสาร, revision/ancestry, CLI และต้นฉบับ, stack และ dependencies, API/โมเดล, baseline และรายงานปัญหา | VERIFIED ตรวจ Remote SHA ของ Phase 0 แล้ว ผล build ปกติและ R09 อยู่ใน TEST_RESULTS |
| 1 | ไล่ workflow 20 หัวข้อ รายงาน R01–R15 แยกจอ/พิมพ์/Excel แค็ตตาล็อกสูตรและช่องว่าง | VERIFIED งานวิเคราะห์ครบ 20 หัวข้อและ 15 รายงาน มีข้อค้างรายช่องทางระบุใน TEST_RESULTS |
| 2 | คีย์ ชนิดข้อมูล ค่า NULL ประวัติ และ mapping | VERIFIED ตามโครงสร้างและ fixture สมมติ; build ปกติและข้อมูลจริงมีข้อจำกัด |
| 3 | บันทึกและแก้ไขสามเวร ยกยอดและตัวชี้วัด | [VERIFIED ตามชุดทดสอบ Phase 3](phases/PHASE-03-DAILY-ENTRY.md) ยกเว้น build ปกติ BLOCKED |
| 4 | สิทธิ์ session ยืนยัน ส่งกลับ และข่าว | [VERIFIED ตามกรณี](phases/PHASE-04-WORKFLOW.md) Build ปกติและปลายทางภายนอกมีข้อจำกัด |
| 5 | รายวัน รายเดือนและคงพยาบาล R01–R05 | [VERIFIED ตามชุดอ้างอิง](phases/PHASE-05-DAILY-MONTHLY-REPORTS.md) Build ปกติ BLOCKED |
| 6 | R06–R08 ฐานเตียง LOS และปีงบประมาณ | [ตรวจครบตามชุดทดสอบ](phases/PHASE-06-BED-STATISTICS.md) · BLOCKED ฐานรวมและยอดดึกที่ขาด · R08 ชั่วคราว |
| 7 | R09 แยกน้ำหนักและช่องทาง | [VERIFIED ตามชุดทดสอบ](phases/PHASE-07-PRODUCTIVITY.md) F33–35 ตรงตามนิพจน์ · BLOCKED เอกสาร PHP เต็มและเกณฑ์เปิดแถวรวม F36 |
| 8 | R10–R12 สาขา อัตรากำลังและชั่วโมง | [VERIFIED ตามชุดทดสอบ](phases/PHASE-08-SPECIALTY-STAFFING.md) · R10 เอกสาร PHP ช่วงหลายเดือนพิเศษหยุดก่อนจบ |
| 9 | R13–R15 ตัวชี้วัด | [VERIFIED ตามชุดทดสอบ](phases/PHASE-09-INDICATORS.md) · D08 · Excel R15 ใหม่ตรงชนิด |
| 10 | ตรวจเอกสารพิมพ์และ Excel จริง R01–R15 | [VERIFIED ตามชุดทดสอบ](phases/PHASE-10-DOCUMENTS.md) · 22 PDF และ 22 XML · ข้อจำกัด PHP แยกช่องทาง |
| 11 | ซ้อมนำเข้า กระทบยอด รันซ้ำและกู้คืน | [VERIFIED บนข้อมูลจำลอง](phases/PHASE-11-MIGRATION.md) · 31 แถว 6 ตาราง ตรวจคืน 18 ตารางสองชุด |
| 12 | QA สิทธิ์และ regression | [FINAL_QA](FINAL_QA.md) · [PHASE12_FIX_QA](PHASE12_FIX_QA.md) · VERIFIED เฉพาะชุดทดสอบ (315/315 responsive, 0/21 sticky overlap, 22 PDF + 24 XML, 8/8 negative tests) · BLOCKED การใช้จริงและการรับรอง PHP ทุกช่องทาง |
