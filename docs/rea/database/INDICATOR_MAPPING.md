# Mapping แผลกดทับและการกลับมารักษาซ้ำ

| ต้นทาง | ปลายทาง | ระดับและกติกา |
|---|---|---|
| pressure.ward + idate | pressure_daily.ward_id + service_date | PK หอ+วัน ไม่มีรหัสเวรในแถว แต่ฟอร์มเดิมเขียนด้วยเวรบ่าย |
| pressure.do_pressure, risk_pressure | stage2_4_cases, at_risk_patient_days | จำนวนครั้งและวันนอนเสี่ยงตามชื่อ API; IS NULL ต่างจาก 0 |
| readmit.ward + month1 | readmission_monthly.ward_id + reporting_month | PK หอ+เดือน; ตัวอย่าง 2028-02 → 2028-02-01 ผ่านตรวจปฏิทิน |
| readmit.idate | readmission_monthly.legacy_service_date | วันที่บริการที่ใช้ตอน REPLACE ล่าสุดเป็น date ของต้นทาง แยกจากวันเวลาแก้ในระบบใหม่ |
| readmit.readmit_amount, discharge_amount | readmit_count, discharge_count | ฟอร์มระบุการกลับด้วยโรค/อาการเดิมภายใน 28 วัน และจำนวนจำหน่ายเดือนก่อน ข้อมูลเก็บเป็นตัวนับรายเดือน |

PHP `manage_data.php:86,89–92,100,105–107` ใช้ REPLACE ตามคีย์ของตาราง API `api.py:621–647,1063–1137` เพิ่มหรือแก้แถวเดียวกันด้วย `save_counts` และรักษาเกณฑ์ช่วงเดือน ค่า 0/0 มีแถวที่มีความหมาย วันที่ไม่มีแถวและช่อง NULL จาก CSV จัดการต่างกัน ค่า null ของตัวนับถูกปฏิเสธเพื่อรักษาสัญญากับรายงาน

ก่อน 0009 ตัวนำเข้า readmit เก็บ `idate` ใน `updated_at` ที่ถูกเขียนทับเมื่อแก้ไข ภายหลังเก็บ Date ในคอลัมน์เฉพาะ ปล่อย existing rows เป็น NULL จนมีหลักฐานจาก export เดิม Reconciliation เก่ารองรับเฉพาะกรณีเวลาตรง UTC midnight ของวันต้นทางและนับ fallback แยก ค่า updated_at ตั้งครั้งแรกแบบเดิมเพื่อความเข้ากันได้

ทดสอบ pressure ศูนย์, วันไม่มีข้อมูล, NULL ถูกปฏิเสธ, readmit leap date และแก้เดือนเดิมผ่านฟังก์ชันเดียวกับ API แล้วพบความต่างเฉพาะตัวนับที่แก้ หลักฐานวันต้นทางยังคงเดิม [ผลตรวจ](DATABASE_TEST_RESULTS.md)
