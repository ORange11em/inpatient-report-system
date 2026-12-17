# โครงสร้าง MySQL ต้นฉบับ

อ้าง `php/inpatient/db/db_inpatient.sql` ที่ revision `40ef242ae0a0e993b8de71bd4ff70ccb92099add` อ่านเฉพาะ DDL สำหรับ schema และใช้แหล่งอ้างอิงแบบอ่านอย่างเดียว โครงสร้าง 10 ตารางใช้ MyISAM และประกาศ `DEFAULT CHARSET=utf8` โดยไม่มี COLLATE ระบุใน DDL จึงยังไม่ทราบ collation ของฐานจริง ไม่มี FOREIGN KEY ประกาศในทั้ง 10 ตาราง

| ตาราง | เลขบรรทัด DDL | PK / Unique | Index อื่น | Auto increment | ระดับข้อมูลและการอ่าน/เขียนจาก PHP |
|---|---|---|---|---|---|
| account | 22–29 | user_login | — | — | login_check.php:20 ตรวจบัญชีและอ่าน id/ชื่อ/หอ เป็นแหล่งตัวตนของงานต่าง ๆ ผ่าน session |
| data_all | 40–79 | — | BTREE แยก ward, idate, wage_type_id | — | manage_data.php:81,95 เขียนต่อหอ+วัน+เวร; confirm_data_save.php:14 และ return_save.php:10 เปลี่ยนสถานะ; insert_data.php:180–197 และ edit_data.php:176 อ่าน; ฐาน R01–R12 ยกเว้น R10 ที่อ่านข้อมูลสาขาร่วม |
| data_confirm | 89–95 | — | — | — | confirm_data_save.php:12 INSERT ทุกครั้งที่ยืนยัน เก็บชื่อบัญชีและเวลายืนยัน; สถานะปัจจุบันอ่านจาก data_all |
| data_split_patient | 105–134 | — | — | — | manage_data.php:82–84,96–98 เขียนเฉพาะเวร 3; report_split_patient.php:216,252,390,531 ใช้ R10 |
| pressure | 144–150 | ward,idate | — | — | manage_data.php:86,100 REPLACE เฉพาะเวร 3; pressure_rate.php:115–176, report/pressure_detail.php:64–117 ใช้ R13–R14 |
| readmit | 160–167 | ward,month1 | — | — | manage_data.php:89–92,105–107 REPLACE รายเดือน; readmit_rate.php:116–166 และ report/readmit_rate_r.php ใช้ R15 |
| tb_month | 177–183 | month_id | — | — | bed_rate.php:87 และรายงานปีงบเรียง ordering; pressure_detail.php:30 อ่านชื่อเต็ม; ตารางอ้างอิงเดือน |
| tb_news | 205–214 | id | — | id | news_save.php:14–23 INSERT/UPDATE/DELETE; index.php:54 กับ news_detail.php:14 อ่านเฉพาะที่เผยแพร่ |
| wage_type | 224–229 | wage_type_id | — | — | insert_data.php:154–162 และ edit_data.php:153–162 เลือกเวร; report_day.php:196 JOIN เพื่อแสดงชื่อเวร |
| ward | 242–254 | ward | — | — | report_day.php:66,108 และ bed_rate.php:108 เลือกหอและกลุ่ม; no_confirm.php:69 JOIN กับแถวเวร; รหัส 00 ใน account เป็นบทบาทใน PHP |

DDL นี้ไม่มีฟิลด์ผู้ป่วยรายบุคคลในตารางปฏิบัติงานที่ตรวจ ฟิลด์รายแถวคือยอดสรุป วัน หอ เวร หรือข้อมูลอ้างอิง การอ่านซอร์สในขอบเขต `php/inpatient/` พบลิงก์แอป contentment ที่ `menu.php:21` โดยไม่มี DDL หรือคำค้นฐานของแอปนั้นในขอบเขตนี้ ดู [พจนานุกรมรายฟิลด์](LEGACY_DATA_DICTIONARY.md) และ [ความสัมพันธ์](LEGACY_RELATIONSHIPS.md)
