# Mapping แถวเวร data_all

| กลุ่ม | ต้นทาง → ปลายทาง | ขอบเขต |
|---|---|---|
| ตัวระบุ | ward → ward_id, idate → service_date, wage_type_id → shift_type_id | map ด้วย legacy_code และ legacy_shift_id คงปี ค.ศ. ของ SQL; PK UUID + UNIQUE หอ/วัน/เวร |
| ผู้ป่วย PT/NB | on/in/move/home/move_b/send/dead/non_voluntary/ad ต่อกลุ่ม | เปลี่ยน suffix เช่น on_pt → pt_on รักษาผลจากตารางต้นทางและชื่อเพื่อคำนวณ |
| ประเภท/บุคลากร | patient_type1–5, em_hn/em_rn/em_tn/em_pn/em_aid | ใช้ชื่อและค่าเดิม 10 ฟิลด์ |
| เตียง | amount_bed → amount_bed | positive integer หรือ NULL ผ่าน CSV; 0 ถูกปฏิเสธตาม DDL ใหม่ เตียงต่อเวรเป็น snapshot |
| สถานะ | i_status → status | 0/ช่องว่าง → unconfirmed; 1 → confirmed; สถานะส่งกลับเป็น unconfirmed พร้อม event ของระบบใหม่ |
| หลักฐาน | last_date → legacy_updated_at; user_update → updated_by ผ่าน crosswalk | เก็บเวลาเดิมพร้อม timezone Bangkok ถ้าไม่มี offset; updated_at ถูกตั้งจากวันเดิมในการนำเข้าเพื่อความเข้ากันได้ แล้วเปลี่ยนตามการแก้; created_by เป็นค่าอ้างอิงจากการนำเข้า จึงไม่ใช้ยืนยันผู้สร้างเดิม |

DDL เดิมมี index แยกแต่ไม่บังคับ natural-key unique `manage_data.php:81,95` ใช้หอ วัน เวรสำหรับ insert/update ชุดนำเข้า normalize ก่อนตรวจคีย์ซ้ำของแถวที่ผ่าน validation และข้าม crosswalk เดิมหรือคีย์เป้าหมายที่มีอยู่โดยคงข้อมูลเดิม `report_day.php:196–210` และ `reports.py:44–79` อ่านตัวนับไปคำนวณคงเหลือ วันนอน รับรวม และจำหน่ายรวม ค่าคำนวณเหล่านี้ไม่เก็บซ้ำ

CSV รองรับตัวนับ 0 ถึง 2,147,483,647 ช่องว่างหรือ NULL ของตัวนับถูกปฏิเสธเพื่อให้ตรวจต้นทาง เตียงย้อนหลังว่างเก็บ SQL NULL แยกจากศูนย์ ฟอร์มเดิมส่งวันที่ พ.ศ. แล้ว `myclass.php:6–9` ลบ 543 ก่อนเขียน MySQL ส่วน export ใช้ ISO ค.ศ. ตามวันที่จัดเก็บ ห้ามลบ 543 ซ้ำจากไฟล์ ISO

ชุด synthetic ตรวจ 28 ค่าไม่ซ้ำกันรวมค่า 0 และ max int32, วัน leap ISO, เตียง NULL, orphan ward/shift, วันผิด, คีย์ซ้ำ และการอ่านกลับ ตรวจเลขบรรทัดรายคอลัมน์ใน [Database mapping](../DATABASE_MAPPING.md)
