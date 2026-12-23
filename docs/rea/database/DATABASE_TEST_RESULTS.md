# ผลทดสอบ Phase 2

เริ่มที่ `0acf1ab27a6b744a29c40262392c161d89897c43` ตรงกับ Remote Branch ใช้ Python 3.12.14, PostgreSQL 17.12, SQLAlchemy 2.1.10, Alembic 1.20.1, asyncpg 0.32.0 และ FastAPI 0.168.0 ตรวจ dependencies 32 packages ผ่าน ฐาน test สร้างใหม่แบบ loopback จาก bin ใน Workspace และปิดเมื่อจบ ใช้ CSV สมมติที่ test สร้างเองและ DDL เท่านั้น

| Test Case | Expected | Actual | Status |
|---|---|---|---|
| Alembic 0008 ก่อนแก้ | check ไม่มี drift | พบ index legacy_key_map.migration_batch_id ในฐานและไม่มีใน Model | DIFFERENT baseline |
| Alembic head/db | single head และ check ตรง | heads/history/current ตรวจแล้ว 0009 เป็น head และ check ผ่านในฐาน fresh และฐานที่อัปเกรด | VERIFIED |
| Upgrade / downgrade 0009 | คงค่าจาก 0008 และ rollback ตามเงื่อนไข | fresh upgrade ผ่าน, ฐานย้อนเป็น 0008 และ seed ข่าว 240 ตัวกับ readmission เดิมกลับขึ้น 0009 ได้; ปฏิเสธ downgrade ที่จะสูญ provenance หรือชื่อเกินขนาด | VERIFIED |
| data_all | เก็บ 28 ตัวนับ ชุดวัน leap, เวร, เตียง NULL และสถานะ; key ซ้ำไม่ได้ | 28/28 ตรงรวม 0 และ max int32, legacy 3 map ไป PK 73, dry-run/apply/reconcile/rerun = 1/1/match/เพิ่ม 0; 7 แถวผิดถูกปฏิเสธตาม reason code | VERIFIED |
| บัญชีและ crosswalk | แยก admin/recorder และยืนยันบัญชีจริง | account dry-run พบ 2 แถวพร้อมนำเข้า + 1 หอไม่รู้จัก, apply เก็บ 2 บัญชีและ 4 alias, rerun เพิ่ม 0; ประวัติ map เป็นผู้บันทึกจาก crosswalk | VERIFIED |
| data_confirm | คงเวลา, NULL, duplicate และสถานะปัจจุบัน | 4 จาก 6 แถวถูกเก็บ รวม 2 แถวที่ต่างเพียง whitespace; 08:15 Bangkok → 01:15 UTC; ผู้ยืนยัน/เวลาไม่ทราบเป็น NULL, orphan คง entry_id NULL, rerun เพิ่ม 0 | VERIFIED |
| สาขาและสภาพ FK | กระทบ 26 ช่องและบังคับ FK/Unique/Check | อ่านกลับ 26/26; ไม่มีเวรบ่ายและ FK/PK/Check ผิดถูกปฏิเสธ | VERIFIED |
| Pressure และ readmit | คง 0, NULL และ grain; แก้เดือนเดิมคงวันต้นทาง | 0/0 อ่านกลับตรง, วันไม่มีแถวไม่ถูกสร้าง, ช่อง NULL ต้นทางถูกปฏิเสธ; readmit แก้ discharge 40→41 วันต้นทางคงเดิม; pre-0009 fallback ตรง 1 | VERIFIED |
| ข่าว | หัวข้อ 255 ตัวอักษรและวันเวลาตรง | นำเข้า/ตรวจซ้ำ/อ่าน schema รับ 255; reconciliation ตรวจ created_at และผู้ประกาศ | VERIFIED |
| Workflow FastAPI เดิม | วงจรและสิทธิ์เดิม | 683 assertions ผ่าน | VERIFIED |
| ชุดซ้อม history เดิม | ประวัติยืนยัน rerun และรายงานอ่านย้อนหลัง | รัน verification เดิมบน PostgreSQL แยกผ่าน | VERIFIED |
| Rollout rehearsal เดิม | นำเข้า 6 ตาราง, กระทบยอด, รายงาน, สำรองและกู้คืน | synthetic import, repeat, HTTP reports/news, backup/restore/rollback ผ่านด้วย pg_dump/pg_restore 17.12 | VERIFIED |
| Inventory MySQL SQL | SELECT ใช้ได้กับ schema เดิม | 20 คำสั่ง SELECT ผ่านกับ MariaDB 11.8.9 บนฐานเปล่า | VERIFIED |
| Backend unittest และ frontend regression | ผ่านเดิม | 38/38 และ 50/50, exit 0 | VERIFIED |
| Next default build | compile production routes | Turbopack โหลด Sarabun จาก fonts.googleapis.com ไม่สำเร็จ exit 1; Webpack กับ fixture ฟอนต์ท้องถิ่นสำเร็จ 12 routes | BLOCKED สำหรับ build ปกติ |
| ข้อมูลจริงและ UI rollout หลัง restore | ตรวจ export ที่ได้รับอนุญาตและ browser suite | ใช้เฉพาะข้อมูลสมมติใน Phase 2 และรัน rollout แบบ CLI/HTTP | UNVERIFIED |

## REA

รัน `codex/rea/extract_js.py` แล้วใช้ REA CLI 7.1.0 `analyze-javascript-application --detail complete --json` ครั้งใหม่ ได้ Evidence `ev_c15748d08379b36aed16410401ac6745ba23760dc784e6d2058ff4dbb23842f7` วิเคราะห์ JavaScript 7 ไฟล์โดยไม่มี parse failure ช่วยตรวจรูปแบบค่าที่ฟอร์มอ่านและส่ง เช่น ตัวนับ PT/NB และการตรวจเตียง DDL, SQL, API และการคงค่าจริงยืนยันด้วยการอ่านซอร์สและการทดสอบอีกชุด

## วิธีทำซ้ำ

จาก backend ใช้ Python venv ของ REA รัน `python -m tests.run_phase2_database_mapping --pg-bin <bin>` สคริปต์เริ่ม PostgreSQL test ใหม่ และสร้างฐาน fresh กับฐาน upgrade ภายใน cluster เดียวกัน ทดสอบ four scenarios ของ 0009 ไม่มีการใช้ DATABASE_URL ที่รับมาจากผู้เรียก ให้ใช้ PostgreSQL bin ที่มี initdb และ pg_ctl

ชุดเดิม `run_daily_workflow.py`, `run_legacy_confirmation_rehearsal.py`, `run_rollout_rehearsal.py` และ `check_rollout_inventory_sql.py` มี launcher Windows ใน repo รอบนี้ใช้สำเนา/adapter Linux ในพื้นที่งาน ชี้ executable และผลออกนอก repo กระบวนการทดสอบเดิมและค่า expected ไม่เปลี่ยน ข้อมูลดิบไม่ได้รวมใน Git
