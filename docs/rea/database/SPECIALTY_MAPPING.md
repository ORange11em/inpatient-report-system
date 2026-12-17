# Mapping สาขาผู้ป่วย

`data_split_patient` มี 26 ช่องจาก 13 รหัส `obs, nb, gyn, surg, med, psych, skin, ped, ortho, eye, ent, dent, neuro_surg` แต่ละรหัสมีสามัญ `_n` และพิเศษ `_s` ตัวอย่าง `med_s` → `(entry_id, 'med', 's', count_value)`

- `manage_data.php:37–65,82–84,96–98` อ่านและเขียนเฉพาะเวรบ่าย รหัสอ้างอิง 3 คีย์ต้นทาง ward+idate ต้องจับคู่ `daily_entries.id` ของเวรนั้นด้วย FK จริง `specialty_counts.entry_id`
- PK สามคอลัมน์บังคับหนึ่งจำนวนต่อสาขาและประเภท รหัสและค่าจำนวนมี CHECK แถวที่ไม่มีเวรบ่ายอ้างอิงถูกบันทึกเป็นข้อยกเว้นโดยไม่มีการสร้างเวรแทน ช่องว่างปฏิเสธทั้งแถว ศูนย์เก็บเป็น 0
- การเลือกมุมมองหลายหอใช้ขอบเขต `api.summary_report` และ `reports.specialty_report` ข้อมูลสาขาอ่านจาก entry_id และจับก่อนทำยอดรวม ลดการรวมข้ามหอผิด สถานะควบคุมผ่านตัวกรองแถวเวร
- ชื่อ POST ของ GYN และค่า SKIN สามัญผิดใน PHP บางเส้นทาง (`manage_data.php:41,55,83`) import คงสิ่งที่ปรากฏในคอลัมน์ export และไม่อนุมานตัวเลขที่บันทึกผิดไปแล้ว
- ทดสอบ 26 ค่าต่างกัน รวม 0, duplicate slot, FK ไม่พบ และ category check พร้อมทดสอบ reconciliation และ rerun

ดู [รายการ mapping ทั้ง 26 ช่อง](../DATABASE_MAPPING.md#data_split_patient) และ [ผลตรวจ](DATABASE_TEST_RESULTS.md)
