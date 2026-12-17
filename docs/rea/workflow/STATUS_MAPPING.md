# การจับคู่สถานะและหลักฐาน

0 ใน data_all.i_status ตรงกับ unconfirmed และ 1 ตรงกับ confirmed ต้นทาง return_save.php 10 ใช้ 0 เหมือนรายการค้าง ระบบใหม่ใช้เหตุการณ์ returned ประกอบสถานะเดิม

data_confirm ใช้ ward, idate, wage_type_id เพื่อจับคู่แถวเวร cdate และ cuser อยู่ใน confirmed_at และ legacy_account_ref เชื่อม actor_id เฉพาะเมื่อมีหลักฐาน การยืนยันใหม่ไม่เขียนทับเหตุการณ์เก่า [Phase 2](../database/USER_AND_STATUS_MAPPING.md)
