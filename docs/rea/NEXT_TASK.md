# ส่งต่องาน Phase 2

เมื่อได้รับคำสั่งให้เริ่ม Phase 2 ให้ sync `feature/rea-inpatient-migration` และตรวจ SHA กับ GitHub จากนั้นอ่าน `PROGRESS.md`, `MASTER_CHECKLIST.md`, `DECISIONS.md`, `FORMULA_CATALOG.md`, `phases/PHASE-01-ANALYSIS.md` และความต่างทั้งหมดใน `GAP_ANALYSIS.md`

1. เริ่มจาก W07 และ crosswalk ใน `DATABASE_MAPPING.md` ตรวจ `db/db_inpatient.sql` เทียบ `models.py`, `backend/app/cli/import_legacy*.py`, `reconcile_legacy*.py` และ Alembic head `0008_user_and_ward_names` สร้าง mapping รายฟิลด์ระบุ PK/FK, uniqueness, defaults, NULL, legacy ward/shift codes, วันที่ พ.ศ./ค.ศ. และประวัติยืนยัน
2. ใช้ fixture สมมติให้มีคีย์เวรซ้ำ, ตัวนับว่าง, เตียง NULL, เวร 1–3 ที่ PK ใหม่ไม่เท่ารหัสเดิม, หอไม่รู้จักและประวัติผู้ยืนยันที่จับคู่ไม่ได้ ทดสอบ dry-run → import → reconcile → rerun คาดผลรวมเท่าเดิมและรันซ้ำไม่เพิ่มรายการ บันทึก reason code ของแถวที่ต้องตัดสิน
3. ตรวจ key และความหมายของความจุเตียงย้อนหลังแยกจาก `daily_entries.amount_bed` บันทึกผล R06/R08 order test ไว้เป็น fixture สำหรับ Phase 6 เก็บข้อ R01/R03–R05 NB สำหรับ Phase 5 และ R09 สำหรับ Phase 7
4. รัน backend unittest และ frontend unit ตาม baseline คาด 38 และ 50 ผ่านบน revision เดิม รัน `../.inpatient-rea/venv/bin/python codex/rea/check_productivity.py` คาด exit 1 และ R09 ต่าง 4/12 เพราะสูตรยังไม่อยู่ในขอบเขต Phase 2

ผลและวิธีทำซ้ำของ Phase 1 อยู่ใน [TEST_RESULTS](TEST_RESULTS.md) และ [Known issues](KNOWN_ISSUES.md)
