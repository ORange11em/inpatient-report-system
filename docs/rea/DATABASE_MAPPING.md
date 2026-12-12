# ภาพรวมการจับคู่ฐานข้อมูล

| Legacy DDL | เป้าหมายที่มีในระบบใหม่ |
|---|---|
| data_all | daily_entries ต่อหอ วันบริการ และเวร |
| data_confirm | legacy_confirmation_records; submission_events บันทึกการเปลี่ยนสถานะในระบบใหม่ |
| data_split_patient | specialty_counts ต่อรายการเวรและสาขา |
| pressure | pressure_daily ต่อหอและวัน |
| readmit | readmission_monthly ต่อหอและเดือน |
| tb_news | announcements |
| ward | wards และ ward_capacity_history เมื่อมีวันที่มีผล |
| wage_type | shift_types จับคู่ด้วย legacy_shift_id |
| account | users และสิทธิ์แบบ global/ตามหอ พร้อม crosswalk ผู้ใช้เมื่อจำเป็น |
| tb_month | ตัวช่วยวันเดือนในโค้ดใหม่ |

อ้างอิง `db/db_inpatient.sql:22,40,89,105,144,160,177,205,224,242` และ `backend/app/models.py:34–319` การเทียบ constraints เริ่มใน Phase 2

## คีย์และความหมายข้อมูลที่ยืนยันจาก DDL

| Legacy / ที่มา | ฟิลด์และคีย์หลัก | ปลายทาง / หลักฐาน |
|---|---|---|
| data_all :40–79 | ward varchar(4), idate date, wage_type_id int; index แยก ไม่ได้ประกาศ PK/unique ร่วม; ตัวนับ nullable | daily_entries FK UUID หอ, FK integer เวร, service_date, unique 3 ฟิลด์, counter integer nonnegative, amount_bed nullable หรือ >0; models.py:136–190 |
| สถานะ/ยอดเวร | i_status 0/1, last_date, user_update; on_pt/on_nb ถึง ad_pt/ad_nb, patient_type1…5, em_* | status string, updated_at และ event provenance; เปลี่ยนชื่อ `on_pt → pt_on` ตาม schema และ CLI ตรวจ blank แยกจาก 0 |
| data_confirm :89–95 | ward/idate/wage_type_id อ้างคีย์ธุรกิจ; cdate, cuser nullable; ไม่มี PK | legacy_confirmation_records เก็บ audit เก่าและ mapping ผู้ใช้แบบ nullable; submission_events สำหรับเหตุการณ์ใหม่ models.py:237–251,288–305 |
| data_split_patient :105–134 | ward, idate, 26 คอลัมน์ *_n/*_s nullable ไม่มีคีย์ unique | specialty_counts คีย์ entry_id+specialty_code+category_code แถวต่อสาขา; จับกับเวรบ่ายก่อน import models.py:192–203 |
| pressure :144–150 | PK ward+idate, do_pressure/risk_pressure nullable | pressure_daily PK ward_id+service_date, stage2_4_cases/at_risk_patient_days เป็น int nonnegative; แถว 0/0 เป็นข้อมูล มีข้อยกเว้นสำหรับ NULL |
| readmit :160–167 | PK ward+month1 varchar(7); idate คือวันเขียน; readmit_amount/discharge_amount nullable | readmission_monthly PK ward_id+reporting_month วันแรกเดือน; readmit_count/discharge_count; การนำเข้าเก็บวันที่ต้นทางแยกตาม provenance |
| tb_news :205–214 | id PK, title_news/detail_news, status_news, date_news/time_news และ user_update | announcements UUID, published boolean, created_at และ publisher_username; mapping ผู้เผยแพร่ผ่าน crosswalk |
| ward :242–254 | ward PK, name/shortname, ward_group, ordering, bedcount, รหัสอ้างอิง | wards.legacy_code/short_name/report_group/display_order; ward_capacity_history มี effective_from/to B ของรายงานเดิมมาจาก data_all.amount_bed คนละเรื่องกับความจุอ้างอิง |
| wage_type :224–229 | wage_type_id PK, wage_type_name/names | shift_types.legacy_shift_id unique; ทดสอบใช้ surrogate id ที่ต่าง 1/2/3 |
| account :22–29 | user_login PK, id เป็นคอลัมน์แยก nullable, ward เป็น scope | users/roles/auth_sessions, ใช้บัญชีใหม่ที่จับคู่ explicit และเก็บ password hash ของระบบใหม่; ไม่ใช้ค่ารหัสจาก DDL |
| tb_month :177–183 | month_id PK, ชื่อเต็ม/ย่อ, ordering | thai-date.mjs และ occupancy.fiscal_year_months; ปี พ.ศ. แสดงโดยใช้ +543 |

Phase 2 ควรทำ field-level crosswalk และชุดทดสอบซ้ำ/NULL/คีย์ชนกันกับข้อมูลสมมติ โดยตรวจ `backend/docs/legacy_import.md` และ `docs/parity-phase-5-import.md` ก่อนเปลี่ยน migration
