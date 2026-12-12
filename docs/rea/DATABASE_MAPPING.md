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
