# การวิเคราะห์ระบบรายงานผู้ป่วยใน

[Phase 12 · สรุป QA และความพร้อมใช้งาน](FINAL_QA.md) · [วิธีทดสอบ](phases/PHASE-12-QA.md) · [สิ่งที่ต้องยืนยันต่อ](NEXT_TASK.md)

[Phase 11 · ย้ายข้อมูลย้อนหลัง 6 ตารางและกู้คืน](phases/PHASE-11-MIGRATION.md) · [คู่มือ CLI](../../backend/docs/legacy_import.md)

[Phase 10 · PDF และ Excel R01–R15](phases/PHASE-10-DOCUMENTS.md)

[Phase 9 · R13–R15 ตัวชี้วัด](phases/PHASE-09-INDICATORS.md) · [งานส่งต่อ Phase 10](NEXT_TASK.md)

[Phase 8 · R10–R12 สาขาและอัตรากำลัง](phases/PHASE-08-SPECIALTY-STAFFING.md) · [งานส่งต่อ](NEXT_TASK.md)

[Phase 7 · R09 Productivity](phases/PHASE-07-PRODUCTIVITY.md) · [สูตร ผลเทียบ และข้อจำกัด](reports/R09.md) · [ส่งต่อ Phase 8](NEXT_TASK.md)

[Phase 6 · ผลสถิติเตียง](phases/PHASE-06-BED-STATISTICS.md) · [ทะเบียนสูตร](bed-statistics/README.md) · [เทียบ 504 ช่อง](bed-statistics/CELL_COMPARISON.md) · [ส่งต่อ](NEXT_TASK.md)

[Phase 5 · ผลรายงาน](phases/PHASE-05-DAILY-MONTHLY-REPORTS.md) · [แผนที่และผลเทียบ 15 เอกสาร](report-analysis/README.md) · [ผลรายเซลล์](report-analysis/CELL_COMPARISON.md)

[Phase 4 · Workflow and Permissions](phases/PHASE-04-WORKFLOW.md) · [เอกสาร 22 ไฟล์](workflow/README.md) · [ผลทดสอบ](workflow/TEST_RESULTS.md)

**Phase 3** [สรุปการบันทึกรายเวร](phases/PHASE-03-DAILY-ENTRY.md) · [เอกสารรายวัน 18 ไฟล์](daily-entry/README.md) · [ผลทดสอบ](daily-entry/TEST_RESULTS.md) · [ข้อเปลี่ยนแปลงสำหรับผู้เรียก API](daily-entry/INDICATOR_ENTRY.md)

ฐานระบบใหม่คือ main `7ef728612be97a1a00b3826ba2ae57c5372ecd0e` พร้อมชุด REA จาก `74507b638eb710a3abd2795258895ef88dc96a3c` ฐาน PHP คือ `40ef242ae0a0e993b8de71bd4ff70ccb92099add` ภายใต้ `php/inpatient/`

เริ่มที่ [ความคืบหน้า](PROGRESS.md) และ [รายการตรวจ](MASTER_CHECKLIST.md) ตรวจ revision และเงื่อนไขตาม [Master Prompt](../../codex/rea/MASTER_PROMPT.md) รายการอ้างอิง [ระบบเดิม](LEGACY_ANALYSIS.md), [ระบบใหม่](SYSTEM_MAPPING.md), [ฐานข้อมูล](DATABASE_MAPPING.md), [กฎธุรกิจ](BUSINESS_RULES.md), [สูตร](FORMULA_CATALOG.md), [ช่องว่าง](GAP_ANALYSIS.md), [คำตัดสิน](DECISIONS.md), [ปัญหาเดิม](KNOWN_ISSUES.md), [ผลทดสอบ](TEST_RESULTS.md), [ประวัติเอกสาร](CHANGELOG.md) และ [การส่งต่องาน](NEXT_TASK.md)

Observed หมายถึงสิ่งที่เห็นในซอร์สหรือผลรันโดยระบุชนิดหลักฐาน Derived คือผลไล่นิพจน์หรือคำนวณจากตัวอย่าง Unknown คือสิ่งที่ยังไม่มีหลักฐานพอ เส้นทาง PHP ในเอกสารเริ่มที่ `php/inpatient/`

## ดัชนีรายงาน

- [R01 รายงานประจำวัน](reports/R01.md)
- [R02 รายงานประจำวันรวมทุกตึก](reports/R02.md)
- [R03 รายงานประจำเดือน](reports/R03.md)
- [R04 ยอดคงพยาบาลประจำวัน](reports/R04.md)
- [R05 ยอดคงพยาบาลประจำเดือน](reports/R05.md)
- [R06 Bed Turnover Rate](reports/R06.md)
- [R07 LOS](reports/R07.md)
- [R08 อัตราการครองเตียง](reports/R08.md)
- [R09 Productivity](reports/R09.md)
- [R10 แยกผู้ป่วยตามสาขา](reports/R10.md)
- [R11 การผสมผสานอัตรากำลัง](reports/R11.md)
- [R12 ชั่วโมงการพยาบาลต่อวันนอน](reports/R12.md)
- [R13 อัตราการเกิดแผลกดทับ](reports/R13.md)
- [R14 รายละเอียดแผลกดทับ](reports/R14.md)
- [R15 อัตราการกลับมารักษาซ้ำ](reports/R15.md)

## Phase 2 · ฐานข้อมูล

- [สรุปเฟสและขอบเขตตรวจ](phases/PHASE-02-DATABASE.md) · [Mapping 106 ฟิลด์](DATABASE_MAPPING.md)
- [Legacy schema](database/LEGACY_SCHEMA.md) · [Legacy dictionary](database/LEGACY_DATA_DICTIONARY.md) · [Legacy relationships](database/LEGACY_RELATIONSHIPS.md)
- [Current schema](database/CURRENT_SCHEMA.md) · [Current dictionary](database/CURRENT_DATA_DICTIONARY.md) · [ER Diagram](database/ER_DIAGRAM.md)
- [แถวเวร](database/DAILY_ENTRY_MAPPING.md) · [สาขา](database/SPECIALTY_MAPPING.md) · [ตัวชี้วัด](database/INDICATOR_MAPPING.md) · [บัญชีและสถานะ](database/USER_AND_STATUS_MAPPING.md)
- [Database gaps](database/DATABASE_GAPS.md) · [Migration plan](database/MIGRATION_PLAN.md) · [Database test results](database/DATABASE_TEST_RESULTS.md)
