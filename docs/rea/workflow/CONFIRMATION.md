# ยืนยันการส่งข้อมูล

confirm_data.php 43–52 แสดงแถวค้างและถามก่อนทำรายการ confirm_data_save.php 12–20 เก็บ data_confirm และตั้ง i_status ระบบใหม่ยืนยันทีละรายการจาก /entries หรือ /history

```mermaid
sequenceDiagram
 actor U as ผู้บันทึก
 participant H as หน้าประวัติ
 participant A as FastAPI
 participant D as PostgreSQL
 U->>H: ตรวจหอ วัน เวร
 H-->>U: กล่องยืนยัน
 U->>H: ตกลง
 H->>A: POST confirm พร้อมรุ่น
 A->>D: ล็อกหอ และแถว
 A->>D: เปลี่ยนสถานะและเพิ่มเหตุการณ์
 D-->>A: commit
 A-->>H: ยืนยันและส่งรุ่นใหม่
 H-->>U: แสดงผลและยอดค้าง
```

กล่องยกเลิกได้ API ล้มเหลวแสดงเหตุผลและให้โหลดล่าสุด รุ่นเก่าและยืนยันซ้ำได้ 409 สิทธิ์ข้ามหอได้ 403 จำนวนผู้ป่วยตรงก่อนและหลัง TC09–13,20,22–23
