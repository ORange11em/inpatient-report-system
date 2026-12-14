# โครงสร้าง PHP ต้นฉบับ

ตรวจ revision `40ef242ae0a0e993b8de71bd4ff70ccb92099add` จาก checkout แบบอ่านอย่างเดียว ไฟล์ PHP 56 ไฟล์อยู่ที่ root 41 และ `report/` 15 ผ่านการอ่าน inventory/รูปแบบ route, session, SQL หรือการออกเอกสารของแต่ละไฟล์ รายงาน 29 ไฟล์เป็นทางที่เมนูหรือ drilldown ใช้งานโดยตรง มีทางเลือกระดับรากและสำรองอีก 2 ไฟล์ที่ตรวจเทียบ รายละเอียดครอบคลุม [R01–R15](README.md#ดัชนีรายงาน)

| กลุ่ม | ไฟล์ PHP | หลักฐานและหน้าที่ |
|---|---|---|
| โครงหน้าและเมนู (6) | index, menu, header, footer, account_data, close | index รวม layout และรายการข่าวเผยแพร่ที่ :54 เมนู :3–61 แจกแจงงานหอ/ผู้ดูแลและรายงาน close เป็นหน้าแจ้งปิดชั่วคราว |
| Auth (4) | login, login_check, sess_uin, logout | login form → login_check; session scope หอ; logout ทำลาย session |
| บันทึก/แก้ (3) | insert_data, edit_data, manage_data | หอ+วัน+เวร, ฟอร์มประกอบและการเขียนตารางเวร/ตัวชี้วัด |
| ยืนยัน/ส่งกลับ/ค้าง (5) | confirm_data, confirm_data_save, return, return_save, no_confirm | นับรอยืนยันและเปลี่ยนสถานะแยกจากประวัติผู้ยืนยัน |
| ข่าว (3) | news, news_save, news_detail | แบบร่าง/เผยแพร่ แสดง/เพิ่ม/แก้/ลบ เก็บผู้แก้จาก session |
| DB และ utility (4) | connect, myclass, myarray, phpinfo.php.php | mysqli connection มีค่าตั้งเฉพาะเครื่อง, แปลงวันที่และชื่อเดือน, ไฟล์วินิจฉัย; ตรวจชนิดไฟล์โดยไม่รันการเชื่อมต่อหรือหน้าวินิจฉัย |
| รายงานจอ (14) | report_day, report_day_all, report_month, on_pt_day, on_pt, bed_turn_overrate, los, bed_rate, productivity, report_split_patient, power_rate, hour_per_sleep, pressure_rate, readmit_rate | ทางเข้าจาก menu; R14 เป็น drilldown แยกจากแถวของ R13 |
| รายงานปลายทาง (15) | report/{report_day_r,report_day_all_r,report_month_r,on_pt_day_r,on_pt_r,bed_turn_overrate_r,los_r,bed_rate_r,productivity_r,split_patient_r,power_rate_r,hour_per_sleep_r,pressure_rate_r,pressure_detail,readmit_rate_r} | ฟอร์มพิมพ์และ Excel HTML, และ R14 HTML รายละเอียดที่ไม่มี export โดยตรง |
| ทางเลือก (2) | bed_rate-backup, productivity_r | ทางสำรองอยู่นอกเส้นทางเมนู; productivity_r ระดับรากมีข้อยกเว้นหอ 28 ที่ไฟล์ linked ไม่มี |

`db/db_inpatient.sql` ให้ DDL MyISAM 10 ตาราง [แผนที่ตาราง](DATABASE_MAPPING.md) `css/`, `images/`, `facefiles/`, และ `js/` เป็นสินทรัพย์ประกอบ `menu.php:21` อ้างแอป contentment ที่อยู่นอก checkout ที่ได้รับ

## REA JavaScript

ใช้ `codex/rea/extract_js.py` เตรียม JS จาก insert/edit อย่างละสองส่วนและไลบรารีสามไฟล์ แล้วเรียก REA CLI 7.1.0 แยกนอก repo Evidence `ev_acbed703c1e4cf4f14349eb76de9a40c0bad23e4b3d8e80b79c785d9376e0891` สถิติ `parsed_javascript_files` 7 และ `parse_failures` 0

- `calPatientPT` และ `calPatientNB` แยก preview วันนอน ใช้จำนวนเต็มจากช่องกรอกและ A&D ต่างจากค่าที่เลือกเป็นยอดยกไปใน PHP (`insert_data.php:14–100,191–197`, `edit_data.php:13–99,187–193`)
- `chkData` ของ insert เป็นขั้นตรวจเตียงและยืนยันก่อนส่ง กลุ่มตรวจประเภทในสูตรถูกคอมเมนต์ การแก้ไขมี dialog และโหลดสถานะเดิมแยกจากการบันทึก (`insert_data.php:200–269`, `edit_data.php:196–260`)
- ผล REA เป็น static parse และ semantic graph ที่มีขอบเขต alias selection ผล PHP/SQL ในเอกสารนี้มาจากการอ่าน source หลักฐานดิบอยู่นอก Git

รายละเอียดวงจรอยู่ใน [กฎธุรกิจ](BUSINESS_RULES.md) และผลทดสอบจาก API ใน [TEST_RESULTS](TEST_RESULTS.md)

## Phase 11 · ข้อมูลย้อนหลัง

ตรวจ session ที่ใช้ user_login, INSERT ประวัติแยกจาก UPDATE สถานะ และ REPLACE ตามคีย์วัน/เดือนของตัวชี้วัด ไม่พบคำสั่ง INSERT ข้อมูลปฏิบัติงานใน DDL ทั้งหกตาราง ดูหลักฐานแยกรายไฟล์ · [ผล Phase 11](phases/PHASE-11-MIGRATION.md)

## Phase 12 · 14 ธันวาคม 2569

[ผลเทียบ PHP](FINAL_QA.md) บน Linux ใช้สำเนารายงานและ MariaDB ใหม่ที่ไม่มี TCP ตรวจไบต์ทุกไฟล์ที่เรียก เก็บเฉพาะผลสรุป มี 5 ครั้งที่ PHP 8.4 หยุดก่อนจบ
