# โครงสร้าง PostgreSQL

ตรวจ SQLAlchemy metadata, Pydantic, migration และฐาน PostgreSQL 17.12 ที่สร้างใหม่ เอกสารรายฟิลด์ระบุชนิด, PK, NULL, FK และค่าเริ่มต้น [Current data dictionary](CURRENT_DATA_DICTIONARY.md)

| ตาราง | คีย์และข้อจำกัด / ดัชนี | จุดอ่านเขียนและการใช้งาน |
|---|---|---|
| daily_entries | PK UUID; UNIQUE ward_id+service_date+shift_type_id; ดัชนี service_date; สถานะ 2 ค่า รุ่น ≥1 ตัวนับ ≥0 และเตียง NULL หรือ >0 | schemas.DailyEntryCreate/Patch → api.py:744–769,816–847 → reports.py / occupancy.py |
| submission_events | PK UUID; index entry_id; FK entry cascade; action 4 ค่า | api.py:784–815,849–898 อ่าน audit และบันทึก event ของระบบใหม่ |
| legacy_confirmation_records | PK UUID; UNIQUE source_row_hash; index entry_id; entry/ward/actor nullable แบบ SET NULL | import_legacy_confirmations.py → api.entry_events อ่านประวัติเดิมแยก event |
| specialty_counts | PK entry_id+specialty_code+category_code; FK entry cascade; รหัส 13×2 และค่าจำนวน ≥0 | api.save_specialties / import_legacy_supplements → R10 |
| pressure_daily | PK ward_id+service_date; FK ward cascade; จำนวนทั้งคู่ ≥0 | /entries เวรบ่าย, /indicators/pressure → R13/R14 |
| readmission_monthly | PK ward_id+reporting_month; FK ward cascade; วันที่ 1 และจำนวนทั้งคู่ ≥0 | /entries และ /indicators/readmission → R15; วันจาก source เป็น nullable provenance |
| announcements | PK UUID; title varchar(255); updated_by FK SET NULL; ผู้แก้เก็บ snapshot ชื่อ | /news และ importer; output ใช้ AnnouncementOut; ช่วงความยาวตรงกับ Pydantic และช่องหัวข้อ |
| wards | PK UUID; UNIQUE code และ legacy_code; short_name nullable | /wards, master data และสิทธิ์ทุกเส้นทางรายหอ |
| shift_types | PK SERIAL; UNIQUE code, legacy_shift_id; legacy id >0 หรือ NULL | /shifts; lookup รหัส 1/2/3 แยกจาก id จริง |
| users | PK UUID; UNIQUE username_normalized; username ยาว 3–80 | ระบบบัญชีและ crosswalk; password_hash ใช้ใน auth โดยอยู่ภายในบริการ |
| user_global_roles | PK user_id+role_code; FK user cascade; system_admin/auditor | api admin users และ permissions.is_system_admin |
| user_ward_roles | PK user_id+ward_id+role_code; FK user/ward cascade; ward_recorder/report_reader | permissions.can_read_ward/can_write_ward |
| auth_sessions | PK UUID; UNIQUE token_hash; index user_id; FK user cascade | auth login/logout/CSRF และ session expiry/revocation |
| ward_capacity_history | PK ward_id+effective_from; FK ward cascade; effective_to ≥ effective_from, bed_count >0 | /wards/{id}/capacity ตรวจช่วงทับกันใน API; R08 ยังใช้เตียง snapshot |
| legacy_key_map | PK UUID; UNIQUE source_system+source_table+source_key_hash; index migration_batch_id; FK batch SET NULL | importer/reconciler; target_id เป็น UUID ตามชนิดปลายทางและไม่มี FK ข้ามหลายตาราง |
| migration_batches | PK UUID; ผู้ดำเนินการเป็น FK users; checksum, counts, JSON table_results | dry-run อ่านอย่างเดียว, apply บันทึกผลของธุรกรรม |
| legacy_import_issues | PK UUID; UNIQUE source_table+source_row_hash+reason_code; index batch+table; FK batch cascade | เก็บข้อยกเว้นแบบ hash และ reason code |

มี 17 ตารางแอปพลิเคชัน 144 คอลัมน์ก่อน Phase 2 และ 146 หลังเพิ่ม provenance 2 คอลัมน์ ตารางเทคนิค `alembic_version` อยู่นอก ORM และใช้บอก revision ปัจจุบัน

## การตรวจข้ามชั้น

- Field 28 ตัวและเตียงอยู่ใน Model, Pydantic, การ serialize ของ API และ payload จาก `frontend/app/entries/page.js` ส่วน `specialties`, `pressure`, `readmission` เป็นข้อมูลอ็อบเจ็กต์ที่ API แยกเขียนลงตาราง FK หรือ composite key `previous_readmission` เป็นเงื่อนไขเปรียบเทียบก่อนเขียน ไม่ใช่ฟิลด์จัดเก็บ
- legacy_updated_at และ legacy_service_date ใช้ภายในเพื่อรักษาหลักฐาน ไม่จำเป็นต้องเป็น input ใน API ปฏิบัติงาน `updated_at` ยังเปลี่ยนได้ตามการแก้ไขปกติ
- กรณี API ใหม่เตียงต้อง >0 แต่ฐานรองรับ NULL เฉพาะประวัติที่ไม่ทราบเตียง ตัวนับ PATCH ไม่รับ null ตาม schema และ API บังคับเติมเตียงก่อนแก้รายการที่นำเข้าด้วย NULL
- Alembic 0001 อ่าน Base.metadata ปัจจุบัน ประวัติ 0002–0008 มี guard สำหรับ schema ที่สร้างไว้ใน fresh bootstrap 0002 สร้าง index ของ crosswalk อยู่แล้ว Phase 2 เพิ่มประกาศตรงดัชนีเดิมใน Model และ `alembic check` ผ่านที่ head
- ตำแหน่งคอลัมน์เลขบรรทัดและข้อจำกัดอ้างจาก `backend/app/models.py`, `schemas.py`, `api.py`, `db.py`, `reports.py`, `occupancy.py` และ migrations 0001–0009 ดู [ผลตรวจฐานจริง](DATABASE_TEST_RESULTS.md)
