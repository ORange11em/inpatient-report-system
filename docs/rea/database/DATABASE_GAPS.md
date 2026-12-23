# ช่องว่างฐานข้อมูล Phase 2

| Gap ID | Problem | Legacy Evidence | Current Implementation | Impact | Priority | Proposed Fix | Status |
|---|---|---|---|---|---|---|---|
| DB01 | วันต้นทางถูกเขียนทับหลังแก้ไข | readmit.idate เป็น DATE; data_all.last_date เป็น DATETIME; manage_data.php:89–106 | เดิมเขียนลง updated_at; เพิ่ม legacy_service_date และ legacy_updated_at | สูญหลักฐานวันต้นทางเมื่อแก้ยอด | P0 | เก็บ provenance แบบ nullable | FIXED · ทดสอบแก้ข้อมูลแล้วยังคงวันเดิม |
| DB02 | เวลา cdate ขึ้นกับ timezone เครื่อง | sess_uin.php:2 และ connect.php:2 กำหนด Bangkok; confirm_data_save.php:11 | เดิมส่ง naive datetime ไป asyncpg; ตอนนี้กำหนด offset เมื่อเขียน | เวลา UTC คลาด 7 ชั่วโมงเมื่อ import host เป็น UTC | P1 | ตีความ naive เป็น Asia/Bangkok และคง offset ที่ระบุ | FIXED สำหรับ import ใหม่ |
| DB03 | ประวัติยืนยันเหมือนกันหลัง trim ถูกนับคนละกลุ่ม | data_confirm ไม่มี PK และยืนยันได้หลายครั้ง | เดิมนับจาก JSON ดิบแต่ hash ปลายทาง trim | แถวที่ต่างเฉพาะ whitespace ตกหล่น | P0 | ใช้ canonical hash เดียวกันสำหรับนับ occurrence และสร้างคีย์ | FIXED · 4 เหตุการณ์และ rerun เพิ่ม 0 |
| DB04 | ชื่อข่าว 241–255 อักขระถูกปฏิเสธ | tb_news.title_news varchar(255) | ก่อนแก้ schema/API/ฟอร์ม/import จำกัด 240 | ข้อความถูกกันออกตอนย้าย | P1 | รองรับ 255 และป้องกัน downgrade ที่จะตัดข้อความ | FIXED |
| DB05 | ดัชนีจริงไม่ประกาศใน ORM | ไม่มี crosswalk ใน MySQL | 0002 สร้าง index migration_batch_id | alembic check เดิมเสนอ remove_index | P3 | ประกาศ index ใน Model ให้ตรงฐานจริง | FIXED |
| DB06 | เหตุปฏิเสธ history คลุมหลายสาเหตุ | cdate, ward, wage_type_id nullable | เคยรวมข้อผิดพลาดต่างชนิดเป็นค่าเดียว | ตรวจต้นทางยาก | P2 | รายงาน reason code ที่ตรงกรณีและตรวจช่วง smallint | FIXED · ทดสอบเวลาไม่ถูกและหอไม่พบ |
| DB07 | NULL ตัวนับและเตียง 0 ใช้ไม่ได้ในระบบใหม่ | data_all/pressure/readmit/specialty nullable ใน DDL | ปลายทางตัวนับ NOT NULL; เตียงอนุญาต NULL หรือบวก | แถวเก่าบางแถวอาจต้องตรวจต้นทางก่อนนำเข้า | P0 | ตรวจ inventory และกระทบยอดจาก export ก่อนเลือกแนวทาง | PARTIAL · ทดสอบการปฏิเสธแล้ว |
| DB08 | คีย์เวร/สาขาซ้ำและ orphan | data_all, data_split_patient ไม่มี unique/FK | UNIQUE ปลายทางและ FK สำหรับสาขา; importer ปฏิเสธ duplicate ที่ parse ผ่านและแถวไม่มี parent | ต้องตรวจข้อมูลต้นทางและคีย์ซ้ำก่อน apply จริง | P0 | ใช้ inventory กลุ่มคีย์และ reconcile | PARTIAL |
| DB09 | ขาดวันที่มีผลของ bedcount | ward.bedcount ไม่มี effective date; รายงานอ่าน data_all.amount_bed | มี ward_capacity_history แยกสำหรับเตียงอ้างอิง | สร้างช่วงความจุย้อนหลังจากค่าเดียวไม่ได้ | P1 | ตรวจแหล่งวันที่มีผลและเก็บ snapshot ต่อเวร | UNVERIFIED สำหรับข้อมูลจริง |
| DB10 | ชื่อหอมีเพดานต่าง | ward.name varchar(250) | wards.name และฟอร์ม 160; catalog อ้างอิงอยู่ในขนาด | ต้องตรวจชื่อยาวก่อนขยาย catalog | P2 | ตรวจ staged export ก่อนตัดสินขยาย | UNVERIFIED สำหรับชื่อเกิน 160 ใน export |
| DB11 | ประวัติขาดบัญชีหรือเวลา | cuser, cdate nullable; user_update คือผู้แก้ล่าสุด | actor_id และ confirmed_at nullable; ผู้ดำเนินการอยู่ที่ batch | ต้องแยกผู้ดำเนินการจากผู้บันทึกเดิม | P1 | ตรวจ unmatched กับ crosswalk ก่อน backfill | PARTIAL |
| DB12 | ข่าวขาดเวลาและฟิลด์อ้างอิงบางส่วนอยู่นอก mapping | news time/date nullable; ward metadata ภายนอก; wage_type_names ชื่อย่อ | ข่าวใช้เที่ยงคืนพร้อม issue เมื่อเวลาไม่ทราบ; ปฏิเสธวันขาด; 7 ฟิลด์อยู่นอก mapping โดยตั้งใจ | ต้องระบุที่มาของวันที่/เวลาในผลกระทบยอด | P2 | บันทึก exclusions และความหมายของ fallback | PARTIAL สำหรับข้อมูลจริง |
| DB13 | เกณฑ์ฐานเตียงและสูตรบางรายงานต่าง | GROUP BY ฐานเตียงและ R09 ตาม Phase 1 | ตัวคำนวณปัจจุบัน | อัตราต่างได้แม้ย้ายตัวนับครบ | P1 | ส่งต่อเกณฑ์ไป Phase 5–9 | DEFERRED |

[Mapping รายฟิลด์](../DATABASE_MAPPING.md) · [ผลทดสอบฐานข้อมูล](DATABASE_TEST_RESULTS.md)
