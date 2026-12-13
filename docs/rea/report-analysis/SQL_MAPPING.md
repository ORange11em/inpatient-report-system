# แผนที่ SQL และ API

| ID | คำค้น PHP ที่รันจริง | ระบบใหม่ |
|---|---|---|
| R01 | report_day.php 196 และ print 117 join wage_type ตามวัน/หอ ORDER BY เวร | DailyEntry join ShiftType กรองวัน/สิทธิ์ เรียงวัน รหัส legacy และหอ |
| R02 | report_day_all.php 137–149 และ print 107–119 join ward ตามวัน/เวร ORDER BY ordering | ขอบเขตหอก่อนอ่าน เรียงหอจาก catalog และเวรจากรหัสเดิม |
| R03 | report_month.php 228–242,883–897 และ print 117–132 DISTINCT วันก่อนอ่านเวร | อ่านเดือนหนึ่งครั้ง สร้างเซตหอ/วันที่ตรงสถานะก่อนคงเวรทั้งวัน |
| R04 | on_pt_day.php 186–233 และ print 134–183 วนหอและเลือกแถวรายวันก่อนรวม | Query ชุดเดียวใน build_report แล้วรวมต่อหอและรวมตามที่เลือก |
| R05 | on_pt.php 267–294,298,359–370,629,674–683 และ print 150–177,181,224–237,428–441 ใช้เดือนเดียวหรือ BETWEEN เดือน | คำนวณขอบวันแรก/ท้ายจากปฏิทิน กรองแถวและรวมตาม report_group |

```mermaid
flowchart LR
 A[data_all + wage_type + ward] --> B[DailyEntry + ShiftType + Ward]
 B --> C[build_report]
 C --> D[วัน หอที่อ่านได้ และรหัสเวรเดิม]
 D --> E[สรุปตามชนิด]
```
