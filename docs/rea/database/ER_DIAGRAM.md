# ER Diagram

## ระบบ PHP · ความสัมพันธ์อนุมานจากซอร์ส

MyISAM DDL ไม่มี FK เส้นประแสดงคีย์ที่ PHP ใช้ร่วมกัน การ์ดินาลิตีแถวเวรและสาขาเป็นกติกาที่แอปคาดหวัง ข้อมูลซ้ำจึงยังเกิดได้

```mermaid
erDiagram
    ward o|..o{ account : "ward (00 เป็นผู้ดูแล)"
    ward ||..o{ data_all : "ward"
    wage_type ||..o{ data_all : "wage_type_id"
    data_all o|..o{ data_confirm : "ward + idate + wage_type_id"
    account o|..o{ data_confirm : "cuser เป็น user_login"
    data_all o|..o{ data_split_patient : "ward + idate + เวร 3"
    ward ||..o{ pressure : "ward + วัน"
    ward ||..o{ readmit : "ward + เดือน"
    account o|..o{ tb_news : "user_update"
    tb_month {
        varchar month_id PK
        int ordering
    }
    data_all {
        varchar ward
        date idate
        int wage_type_id
        int i_status
    }
    pressure {
        varchar ward PK
        date idate PK
    }
    readmit {
        varchar ward PK
        varchar month1 PK
        date idate
    }
```

## ระบบใหม่ · FK ที่ PostgreSQL บังคับ

เส้นประใช้กับ FK ที่ไม่เป็นส่วนของ PK และเส้นทึบใช้กับ FK ที่อยู่ใน PK ตาม Mermaid ER ทุกเส้นในแผนภาพนี้เป็น FK จริง

```mermaid
erDiagram
    wards ||..o{ daily_entries : "ward_id"
    shift_types ||..o{ daily_entries : "shift_type_id"
    users ||..o{ daily_entries : "created_by และ updated_by"
    daily_entries ||..o{ submission_events : "entry_id"
    users ||..o{ submission_events : "actor_id"
    daily_entries ||--o{ specialty_counts : "entry_id"
    wards ||--o{ pressure_daily : "ward_id"
    users ||..o{ pressure_daily : "updated_by"
    wards ||--o{ readmission_monthly : "ward_id"
    users ||..o{ readmission_monthly : "updated_by"
    wards ||--o{ ward_capacity_history : "ward_id"
    users ||..o{ ward_capacity_history : "created_by"
    users o|..o{ announcements : "updated_by"
    users ||--o{ user_global_roles : "user_id"
    users ||--o{ user_ward_roles : "user_id"
    wards ||--o{ user_ward_roles : "ward_id"
    users ||..o{ auth_sessions : "user_id"
    users ||..o{ migration_batches : "created_by"
    migration_batches o|..o{ legacy_key_map : "migration_batch_id"
    migration_batches ||..o{ legacy_import_issues : "migration_batch_id"
    migration_batches ||..o{ legacy_confirmation_records : "migration_batch_id"
    daily_entries o|..o{ legacy_confirmation_records : "entry_id"
    wards o|..o{ legacy_confirmation_records : "ward_id"
    users o|..o{ legacy_confirmation_records : "actor_id"
```

`legacy_key_map.target_id` ใช้ UUID ของปลายทาง หรือ UUIDv5 ที่คำนวณจากคีย์ composite ของ pressure/readmit การจับคู่ legacy_shift_id ของ history ผ่าน shift_types เป็นตรรกะในแอป [ข้อจำกัด PostgreSQL](CURRENT_SCHEMA.md)
