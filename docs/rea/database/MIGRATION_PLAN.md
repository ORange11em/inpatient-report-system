# แผน migration และรักษาข้อมูล

## Revision 0009_legacy_field_fidelity

ฐานเดิมเริ่มจาก `0008_user_and_ward_names` Upgrade เพิ่ม `daily_entries.legacy_updated_at TIMESTAMPTZ NULL` และ `readmission_monthly.legacy_service_date DATE NULL` ขยาย `announcements.title` จาก 240 เป็น 255 ตรวจคอลัมน์ก่อนสร้างเพราะ 0001 ใช้ ORM metadata ในฐานเปล่า ดัชนี `ix_legacy_key_map_migration_batch_id` มีมาตั้งแต่ 0002 การเพิ่มประกาศใน Model จึงใช้ดัชนีเดิม

- คงแถว ค่า คีย์ และเวลาที่มีอยู่ คอลัมน์ใหม่เริ่ม NULL สำหรับประวัติที่มีอยู่ เพราะ updated_at อาจถูกเปลี่ยนโดยการแก้ในระบบใหม่ไปแล้ว
- Import หลัง upgrade เก็บวันต้นทางแยก การตรวจรายเดือนก่อน 0009 ใช้ checksum/crosswalk และ fallback เฉพาะ UTC midnight ที่ตรงวันใน CSV พร้อมตัวนับ fallback
- การตีความเวลาเดิมแบบไม่มี timezone เป็น Asia/Bangkok ใช้กับการนำเข้าใหม่ ทบทวน timestamp เก่าด้วย export ต้นทางก่อนพิจารณาแก้ย้อนหลัง
- Downgrade ล็อกสามตารางในธุรกรรมและหยุดก่อนแก้ DDL เมื่อพบ title เกิน 240 หรือ provenance มีค่า ฐานที่ผ่าน guard ย้อนกลับได้และคงข้อมูลที่รองรับ เมื่อมีข้อมูลใหม่แล้วให้ใช้ snapshot ก่อน upgrade หรือแก้ไปข้างหน้าด้วย migration ที่ผ่านการทบทวน
- ชุดทดสอบแยกตรวจ fresh → head, downgrade head → 0008 เมื่อยังไม่มีข้อมูลเสี่ยง, seed ตัวอย่างโครงสร้าง 0008 → head และปฏิเสธ downgrade หลังมีค่าที่ต้องรักษา

## การจัดลำดับเมื่อเข้าสู่การย้ายข้อมูลจริง

1. ตรวจ export แบบอ่านอย่างเดียวจากแหล่งที่ได้รับอนุญาต ตรวจ charset, Gregorian ISO, วัน, คีย์ซ้ำ, NULL/ศูนย์, รหัสหอ/เวรและบัญชี
2. ตรวจ catalog และ crosswalk บัญชี ทำ dry-run บน PostgreSQL แยก ก่อน apply ใช้ snapshot ที่ซ้อม restore แล้ว
3. นำเข้า data_all ก่อน data_split_patient และ data_confirm จากนั้น pressure/readmit/tb_news เก็บ checksum, batch id, จำนวนและ reason code
4. กระทบยอดต่อหอ/วัน/เวรหรือหอ/เดือน ตรวจความต่างรายฟิลด์และตรวจซ้ำว่าไม่เพิ่มแถว
5. การทดลองในเฟสนี้ใช้ข้อมูลสมมติ ขั้นตอนเปลี่ยนระบบจริงและการย้ายครบอยู่ที่ Phase 11

[ผลการทดสอบ](DATABASE_TEST_RESULTS.md)
