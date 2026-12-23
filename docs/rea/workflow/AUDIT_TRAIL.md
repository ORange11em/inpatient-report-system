# ประวัติการทำรายการ

```mermaid
flowchart LR
 A[created] --> B[updated]
 B --> C[confirmed]
 C --> D[returned พร้อมเหตุผล]
 D --> E[updated]
 E --> F[confirmed ครั้งใหม่]
```

submission_events เก็บ entry, action, สถานะก่อนและหลัง, actor_id, occurred_at และ reason ระบบใช้เวลา insert หลังได้ lock แสดงเวลา Asia/Bangkok และอ่านชื่อเมื่อบัญชีถูกปิดได้ DailyEntry.version ใช้ป้องกันการบันทึกซ้ำ Event ไม่มี snapshot ของตัวนับแต่ละรุ่น

legacy_confirmation_records แยกหลักฐานนำเข้า เหตุการณ์เวลา NULL แสดงท้ายรายการและระบุว่าข้อมูลไม่ครบ ไม่สร้างผู้ยืนยันขึ้นเอง TC19/30 ตรวจลำดับและอ่านเหตุการณ์หลังบัญชีปิด
