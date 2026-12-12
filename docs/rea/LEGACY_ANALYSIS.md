# โครงสร้าง PHP ต้นฉบับ

`index.php` และ `menu.php` เป็นทางเข้า `insert_data.php`/`edit_data.php` เป็นฟอร์ม `manage_data.php` รับการเขียน งานยืนยันและส่งกลับใช้ไฟล์ *_save แยก เมนูเปิดหน้ารายงานที่ root ส่วนผลเอกสารอยู่ใน `report/` ปุ่มรายละเอียดแผลกดทับเริ่มใน R13 อ้าง `menu.php:13–61` และ `pressure_rate.php:126–128`

พบ 56 ไฟล์ PHP ที่ root และ report รวมถึงไฟล์สำรองและไฟล์วินิจฉัย ซึ่งจำนวนนี้เป็น inventory เท่านั้น `db/db_inpatient.sql` เป็นแหล่งโครงสร้างตาราง และ `css/`, `images/`, `facefiles/`, `js/` เป็นสินทรัพย์ประกอบ
