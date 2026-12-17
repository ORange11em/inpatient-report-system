# ความสัมพันธ์ของข้อมูล PHP

| จาก → ไป | คีย์ตรรกะและ cardinality | หลักฐาน / ผลเมื่อนำเข้า |
|---|---|---|
| account → ward | account.ward → ward.ward, หลายบัญชีต่อหอ | login_check.php:20 และ menu.php:14–45; 00 เป็นระบบผู้ดูแล แอปจึงมีเงื่อนไขนอก FK |
| data_all → ward / wage_type | data_all.ward, wage_type_id; รายการหลายวันและเวรต่อหอ | report_day_all.php:137–149 INNER JOIN ward; report_day.php:196 JOIN wage_type; insert_data.php:180,191 ใช้คีย์ร่วมกับวัน |
| data_confirm → data_all | ward + idate + wage_type_id; หนึ่งรายการมีประวัติยืนยันหลายแถว | confirm_data_save.php:12–14 เขียน event แล้วเปลี่ยนสถานะ; return_save.php:10 เปลี่ยนสถานะโดยไม่เขียน event แบบเดียวกัน |
| data_confirm.cuser → account.user_login | หลาย event ต่อบัญชี; source อาจว่าง | confirm_data_save.php:12 อ่าน session username; ใช้ crosswalk แยกจาก actor ที่รันนำเข้า |
| data_split_patient → data_all | ward + idate + เวร 3; ตรรกะ 0..1 แถวสาขาต่อแถวเวรบ่าย | manage_data.php:82–84,96–98; ไม่มี unique บังคับใน source จึงต้องตรวจแถวซ้ำและ orphan |
| pressure → ward / data_all | หอและวัน; เวร 3 เป็นจุดเขียนเชิงแอป ไม่ใช่ส่วน PK | manage_data.php:86,100 REPLACE, report/pressure_detail.php:64–107 อ่านตามหอและวัน |
| readmit → ward | ward + month1; idate เป็นวันที่จากฟอร์มที่ใช้เขียนล่าสุด | manage_data.php:89–92,105–107; รายงาน R15 ใช้ month1 ไม่ใช่ idate |
| tb_news.user_update → account.user_login | ผู้แก้ล่าสุดจาก session; อาจหาบัญชีไม่เจอ | news_save.php:15,18; ข่าวร่างและเผยแพร่ใช้คอลัมน์สถานะแยก |
| tb_month → ช่วงรายงาน | month_id เป็นป้ายเดือน/การจัดลำดับ ไม่มีแถวธุรกรรมที่อ้าง FK | bed_rate.php:87, report/pressure_detail.php:26–33; ต.ค.–ธ.ค. อยู่ปีก่อนหน้าของปีงบที่เลือก |

## รูปแบบ SQL ที่มีผลต่อ mapping

- SELECT/WHERE และ JOIN แยก scope หอ วัน เวรกับสถานะ ตัวอย่าง `report_day.php:196` และ `report_day_all.php:137–149` ใช้ตัวนับจาก data_all โดยตรง
- INSERT/UPDATE แถวเวรและสาขาอยู่ใน `manage_data.php:81–107` ส่วน REPLACE ของ pressure/readmit อาศัย PK composite จึงคงค่าล่าสุดต่อคีย์ ผู้แก้ข่าวลบด้วย DELETE ที่ `news_save.php:20–22`
- GROUP BY ward กับ ORDER BY ใน `bed_turn_overrate.php:201–209` และ `bed_rate.php:361–369` ไม่รับรองแถวฐานเตียง fallback เมื่อนำเข้าต้องคงเตียง snapshot ต่อเวร
- SUM `patient_type* / em_*` ใน `productivity.php:133–201` และ COUNT/DISTINCT ใน `menu.php:3–8` / `los.php:110–118` ต้องคงความหมายของศูนย์และคีย์ชุดเดิม จากการค้น `HAVING` ใน PHP 56 ไฟล์รอบนี้ไม่พบคำสั่งที่ใช้ในเส้นทางเหล่านี้

ดู [ER diagram](ER_DIAGRAM.md) แยกความสัมพันธ์จาก DDL ออกจากสัญญาที่อนุมานจากโค้ด
