# ผลก่อนและหลัง

| ชุด | ก่อน | หลัง |
|---|---|---|
| Backend | 39 | 47 |
| Frontend | 66 | 68 |
| Daily Workflow | 683 | 683 |
| Phase 2 PostgreSQL Mapping | ผ่านในเฟสก่อน | ผ่าน fresh/upgrade, reconciliation และ rollback guard |
| Phase 3 และ 4 HTTP | 123 / 166 | 123 / 166 |
| Report parity | HTTP 276 ตรง 88/94 ค่า | HTTP 278 ตรง 92/96 ค่า |
| ค่าเดิม R09 | ต่าง 4 | ต่าง 4 รายการเดิม |
| Build มาตรฐาน | Sarabun โหลดไม่ผ่าน | อาการเดิม |

R01 เดิมมี 2 assertions ที่ใช้ค่าตัวแปร NB ผิดจาก PHP การตรวจ API ปรับให้สะท้อนฟิลด์จริงตามข้อตกลงเดิม ส่วนค่าต้นฉบับยังเก็บเป็น Expected อิสระใน [ตารางรายเซลล์](CELL_COMPARISON.md) R05 rubric 1.03 จาก PHP ยังอยู่ในตาราง เป้าหมาย API 0.51 มาจาก 31 หาร 61 และเพิ่มการตรวจ print/excel 2 ข้อ

ไม่มีการแก้ summarize, closing_count, fiscal_value, productivity_report หรือ occupancy สูตรรายงาน R06–15 จึงผ่านตามขอบเขตเดิมนอกเหนือจากผลต่าง R09 ที่รอ Phase 7
