# รายการตรวจตาม Master Prompt

| Phase | ขอบเขต | สถานะ |
|---|---|---|
| 0 | ตรวจเอกสาร, revision/ancestry, CLI และต้นฉบับ, stack และ dependencies, API/โมเดล, baseline และรายงานปัญหา | VERIFIED ตรวจ Remote SHA ของ Phase 0 แล้ว ผล build ปกติและ R09 อยู่ใน TEST_RESULTS |
| 1 | ไล่ workflow 20 หัวข้อ รายงาน R01–R15 แยกจอ/พิมพ์/Excel แค็ตตาล็อกสูตรและช่องว่าง | VERIFIED งานวิเคราะห์ครบ 20 หัวข้อและ 15 รายงาน มีข้อค้างรายช่องทางระบุใน TEST_RESULTS |
| 2 | คีย์ ชนิดข้อมูล ค่า NULL ประวัติ และ mapping | VERIFIED ตามโครงสร้างและ fixture สมมติ; build ปกติและข้อมูลจริงมีข้อจำกัด |
| 3 | บันทึกและแก้ไขสามเวร ยกยอดและตัวชี้วัด | [VERIFIED ตามชุดทดสอบ Phase 3](phases/PHASE-03-DAILY-ENTRY.md) ยกเว้น build ปกติ BLOCKED |
| 4 | สิทธิ์ session ยืนยัน ส่งกลับ และข่าว | [VERIFIED ตามกรณี](phases/PHASE-04-WORKFLOW.md) Build ปกติและปลายทางภายนอกมีข้อจำกัด |
| 5 | รายวัน รายเดือนและคงพยาบาล R01–R05 | [VERIFIED ตามชุดอ้างอิง](phases/PHASE-05-DAILY-MONTHLY-REPORTS.md) Build ปกติ BLOCKED |
| 6 | R06–R08 ฐานเตียง LOS และปีงบประมาณ | ตรวจถึง [R08](reports/R08.md) · R08 แก้การปัดและแยกฐานที่ขาด ทดสอบ 62 backend, 71 UI, HTTP 81 รอ F15 และการอนุมัติสูตรชั่วคราว |
| 7 | R09 แยกน้ำหนักและช่องทาง | TODO |
| 8 | R10–R12 สาขา อัตรากำลังและชั่วโมง | TODO |
| 9 | R13–R15 ตัวชี้วัด | TODO |
| 10 | ตรวจเอกสารพิมพ์และ Excel จริง | TODO |
| 11 | ซ้อมนำเข้า กระทบยอด รันซ้ำและกู้คืน | TODO |
| 12 | QA สิทธิ์และ regression | TODO |
