# สถานะและการเปลี่ยนสถานะ

```mermaid
stateDiagram-v2
 [*] --> unconfirmed: สร้าง
 unconfirmed --> unconfirmed: แก้ไข
 unconfirmed --> confirmed: ยืนยันหรือยืนยันซ้ำ
 confirmed --> unconfirmed: ผู้ดูแลส่งกลับพร้อมเหตุผล
```

| Action | เงื่อนไข | ผล |
|---|---|---|
| CREATE | หอเขียนได้ เวรเปิด คีย์ไม่ซ้ำ | unconfirmed รุ่น 1 และ created |
| EDIT | หอเขียนได้ รุ่นตรง สถานะรอยืนยัน | เพิ่มรุ่นและ updated |
| CONFIRM / RESUBMIT | หอเขียนได้ รุ่นตรง สถานะรอยืนยัน | confirmed เพิ่มรุ่นและเหตุการณ์ confirmed |
| RETURN | ผู้ดูแล หอเปิด รุ่นตรง สถานะยืนยัน เหตุผลไม่ว่าง | unconfirmed เพิ่มรุ่นและ returned |

API คืน 409 เมื่อรุ่นหรือสถานะไม่ตรง การเขียนสถานะและเหตุการณ์ใช้ธุรกรรมเดียว การเปิดอ่านประวัติของหอที่ปิดยังทำได้ตามสิทธิ์
