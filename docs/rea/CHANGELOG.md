# ประวัติงาน REA

## Phase 0

ตรวจ GitHub main/setup, ตั้งสาขาพัฒนา, บันทึก environment, ทดสอบ baseline และสร้างแผนที่ source/report ก่อนลงรายละเอียดเทียบสูตร

## Phase 1

เพิ่มรายงานตรวจซอร์สและตาราง 20 หัวข้อ, แค็ตตาล็อก F01–F46, รายงาน R01–R15 แยกจอ/พิมพ์/Excel, การเทียบ schema ระดับคีย์, ช่องว่างพร้อมลำดับความสำคัญ และผลทดสอบ PHP/MariaDB, FastAPI/PostgreSQL และ Chromium ด้วยข้อมูลสมมติ

เพิ่มหลักฐานเรียงแถวฐานเตียง R06/R08, ความต่าง NB และ R09, R15 ส่งออกผิดชนิดใน PHP พร้อมสรุปงาน Phase 2

## Phase 2

- เพิ่ม 13 เอกสารฐานข้อมูล, ER Diagram, mapping 106 ฟิลด์, ผลซ้อม migration และ `PHASE-02-DATABASE.md`
- เพิ่ม Alembic 0009 และ Model/API/ตัวนำเข้าเพื่อคงวันต้นทาง รองรับหัวข่าว 255 และให้ metadata ตรงดัชนีฐาน
- แก้เวลาและ occurrence ของประวัติยืนยัน ปรับ reason code และตรวจเวลา/ผู้เขียนข่าวใน reconciliation
- เพิ่ม `backend/tests/run_phase2_database_mapping.py` สร้าง PostgreSQL สมมติ ทดสอบ constraint, upgrade/downgrade และค่าที่คงอยู่

## Phase 3 · Daily Entry and Calculation

- 352768c วิเคราะห์ PHP, REA, ฟอร์มและช่องว่างก่อนแก้
- f0cb1ec กรณีสูตรร่วม Python และ JavaScript
- 95355d8 ป้องกันเขียนทับสาขาและตัวชี้วัด ตรวจวัน คีย์ และค่า NULL
- 0563b52 ชุด PostgreSQL/HTTP สำหรับเวร การอ่านกลับและสองบัญชีพร้อมกัน
- ปิดเฟสด้วย [เอกสารรายวัน](daily-entry/README.md) และ [รายงานตรวจรับ](phases/PHASE-03-DAILY-ENTRY.md) เตรียม Phase 4 โดยยังไม่เริ่ม

## Phase 4

26057b6 เพิ่มการจัดการเซสชันหมดอายุ ตัวกรองเวรและยอดค้างที่ตรงกัน การเปิดปิดหอ กำหนดรหัสเดิม ข้อกำหนดข่าว และวงจรตรวจประวัติ [สรุป](workflow/IMPLEMENTATION_SUMMARY.md)
- 11ddc6c เพิ่มชุดทดสอบ PostgreSQL และตัวกรองประวัติ

## Phase 5

[R01–R05](report-analysis/IMPLEMENTATION_SUMMARY.md) เพิ่มการทดสอบสูตร สิทธิ์ ช่วงเดือน และช่องทางพร้อมแก้ฐานยอดและเตียงตามรายงาน 5 คอมมิตโค้ดและ 1 คอมมิตทดสอบ

## Phase 6 · 13 ธันวาคม 2569

45c5c51 เก็บ baseline · 272b96c R06 แยกลำดับ snapshot · faaf49a R07 ตรวจยอดดึกและอธิบายตัวหาร · 0216d14 R08 แก้การปัดและข้อมูลขาด · 434c1f8 เพิ่มการทดสอบ PHP สามช่องทางและหลักฐาน SQL · [สรุปงานและเกณฑ์ที่เหลือ](phases/PHASE-06-BED-STATISTICS.md)

## Phase 7 · 13 ธันวาคม 2569

[4aa0a8e](https://github.com/ORange11em/inpatient-report-system/commit/4aa0a8e12ffd8a37182c3f4223ade0ed0bb4ecc9) แก้สูตรจอ R09 รายวันและเดือน เพิ่ม unit และ HTTP tests แยกช่องทาง ตรวจค่าจอ PDF และ XML พร้อมบันทึก [หลักฐาน F33–F36](reports/R09.md) และ [ผล regression](phases/PHASE-07-PRODUCTIVITY.md) ส่งต่อ Phase 8

## Phase 8 · 13 ธันวาคม 2569

แก้ยอดคงเหลือ NB และการเรียง R10 เพิ่มป้ายช่วงและประเภทห้องในใบพิมพ์ส่วนถัดไป ให้ R11/R12 แสดง 0.00 เมื่อฐานเป็นศูนย์ เก็บผลทดสอบและเตรียมส่งต่อ [Phase 8](phases/PHASE-08-SPECIALTY-STAFFING.md)

## Phase 9 · 13 ธันวาคม 2569

เพิ่มข้อมูลตัวตั้งและตัวหารของ R13/R15 ให้เปิดรายงานได้เมื่อมีข้อมูลฐานศูนย์ เปิด R14 ตามรหัสหอ และทวนชนิดรายงาน Excel R15 จากไฟล์จริง เพิ่มชุดทดสอบและเตรียมส่งต่อ [Phase 9](phases/PHASE-09-INDICATORS.md)

## Phase 10

`ea06317` เพิ่มหัวและรูปแบบตัวเลขใน Excel XML ทวนหอและเวรเมื่อแบ่งคอลัมน์ใบพิมพ์ R02 และกำหนดพื้นขาวเฉพาะงานพิมพ์ เพิ่มชุดตรวจอ่านไฟล์จริง R01–R15 และเตรียมส่งต่อ [ผลตรวจ Phase 10](phases/PHASE-10-DOCUMENTS.md)

## Phase 11 · ข้อมูลย้อนหลัง

เพิ่มตัวอ่าน CSV ร่วมและชื่อคอลัมน์ของ PHP ตรวจบัญชีและคีย์ซ้ำ แก้ dry run ประวัติ เพิ่ม CLI กระทบยอด data_confirm และตรวจ parent/ผู้แก้/วันต้นทาง รองรับซ้อม PostgreSQL บน Linux พร้อม backup, restore, rollback และตรวจสิทธิ์ เก็บหลักฐานดิบแยกนอก repo · [ผล Phase 11](phases/PHASE-11-MIGRATION.md)

## Phase 12 · 14 ธันวาคม 2569

แก้ build ฟอนต์ไทย ขนาดข้อความแจ้งเตือน ตารางรายงานบนจอ และหัวหน้าจอที่ทับแถบเวรเมื่อเลื่อน เพิ่ม Chromium E2E สำหรับผู้ดูแล เวรบ่าย ตัวชี้วัด และ logout ขยาย viewport เป็น 7 ความกว้าง รองรับ PostgreSQL และ MariaDB บน Linux ในชุดทดสอบ ตรวจผลต่างตามหลักฐาน Phase 5 [รายละเอียด](FINAL_QA.md)

## Phase 12 Fix QA · 14 ธันวาคม 2569

- `2a98410` เสริม defensive guard ใน `ShellFrame.jsx` (null guard, `lastHeight` deduplication, `ResizeObserver` fallback) สำหรับวัดความสูงหัวหน้าจอจริง
- `800518a` ยกระดับ Regression Tests (`text-size.cjs`, `report-parity.cjs`, `verify-report-documents.py`): ตรวจ Sarabun 400–700, Login Alert 3 ระดับ (16/18/20px), Sticky Header 21/21 + Sticky News 9/9, Responsive รายงาน **315/315 กรณี** (15×7×3 รวม 360px/390px Table View), เปิดซ้ำ 22 PDF + 24 Excel XML หลังปิด Browser ครบโครงสร้าง และเพิ่ม `--negative-tests` ตรวจปฏิเสธไฟล์เสีย 8/8 กรณี ดู [PHASE12_FIX_QA.md](PHASE12_FIX_QA.md)
