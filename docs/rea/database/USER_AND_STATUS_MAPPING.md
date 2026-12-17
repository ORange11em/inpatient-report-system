# Mapping บัญชี สถานะ ประวัติ และข่าว

| หัวข้อ | กติกาการแปลง | หลักฐาน |
|---|---|---|
| บัญชี | legacy id และ username เป็น alias ใน CSV → username_normalized และ users UUID; ชื่อเต็ม nullable | `import_legacy_accounts.py`, `models.User`, `login_check.php:20–37` |
| สิทธิ์ | ward 00 → system_admin ตามเมนูเดิม; หออื่นต้อง map ward ก่อนสร้าง ward_recorder; reader/auditor เป็นบทบาทใหม่ | `menu.php:14–45`, `account importer`, `permissions.py` |
| หอและเวร | หอใช้ legacy_code และกลุ่ม/ลำดับอ้างอิง; เวรใช้ legacy_shift_id แยกจาก id | `0003`, `0005`, `0008` |
| สถานะ | i_status 0 หรือ normalized blank → unconfirmed; 1 → confirmed; ยืนยันซ้ำเป็นเหตุการณ์แยก | `confirm_data_save.php:12–14`, `return_save.php:10`, `import_legacy.py` |
| เวลา/ผู้ยืนยัน | cdate มี offset ใช้ตามที่ส่งมา; แบบไม่มี offset ตีความ Asia/Bangkok ตาม sess_uin.php:2 และ connect.php:2; ค่าว่างเป็น NULL; ผู้ใช้ไม่ทราบ actor เป็น NULL | `import_legacy_confirmations.py`, `LegacyConfirmationRecord`, `api.entry_events` |
| ประวัติซ้ำ | แฮชแถวที่ trim แล้วร่วมกับเลข occurrence ทำให้เก็บประวัติครบและ rerun ข้ามแถวเดิม; แถวที่หาเวรบริการไม่ได้คง entry_id NULL เมื่อหอและเวร map ได้ | `safe_row_hash`, `legacy_import_issues` |
| ข่าว | id → hash crosswalk, status 0/1 → published, รวม date+time Bangkok, user_update คือผู้แก้ล่าสุด ถ้าจับคู่ไม่ได้เก็บ NULL และ issue | `news_save.php:14–24`, `parse_news_row`, `reconcile_table` |

ข้อมูลรับรองเดิมอยู่นอก crosswalk ตัวนำเข้าบัญชีตรวจคอลัมน์ต้องห้าม สร้าง hash ของรหัสสุ่มตามกระบวนการเดิม ผู้ดูแลตั้งรหัสให้บัญชีผ่านระบบใหม่ รายการ `submission_events` เป็น audit ของระบบใหม่ ส่วน `legacy_confirmation_records` เป็นหลักฐานเก่าแม้สถานะปัจจุบันเปลี่ยน

การแก้ timezone ใช้กับการนำเข้าใหม่ ประวัติที่เคยแปลงด้วย timezone ของเครื่องเดิมต้องเทียบ export ก่อนแก้ย้อนหลัง การรันไฟล์ซ้ำยังใช้ hash เดิมและรักษา event ที่มีอยู่ [แผนรักษาข้อมูลเดิม](MIGRATION_PLAN.md)
