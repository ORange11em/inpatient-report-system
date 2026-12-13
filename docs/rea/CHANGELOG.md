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
