# Phase 5 · รายงานประจำวันและประจำเดือน

[ฐานก่อนแก้](../phases/PHASE-05-BASELINE.md) · [ผลส่งมอบ](../phases/PHASE-05-DAILY-MONTHLY-REPORTS.md)

- [เส้นทางและสิทธิ์](REPORT_MAPPING.md) · [SQL](SQL_MAPPING.md) · [คอลัมน์](COLUMN_MAPPING.md)
- [การรวม](AGGREGATION_RULES.md) · [สถานะ](STATUS_FILTERS.md) · [ทศนิยม](ROUNDING_RULES.md)
- [ช่วงวัน](DATE_RANGE_RULES.md) · [กลุ่มหอ](WARD_GROUP_RULES.md) · [ช่องทาง](CHANNEL_DIFFERENCES.md)
- [ข้อมูลสมมติ](TEST_FIXTURES.md) · [รายเซลล์](CELL_COMPARISON.md) · [ผลทดสอบ](TEST_RESULTS.md)
- [Regression](REGRESSION_RESULTS.md) · [การเปลี่ยนแปลง](IMPLEMENTATION_SUMMARY.md)

**OBSERVED** REA 7.1.0 Evidence ID ev_88870f2923df22bef6b392ed98b1d726f0582acd6f898590e48ee735c1251519 อ่าน JS 7 ไฟล์ AST 38,035 nodes ไม่พบ parse failure ชุดนี้ประกอบด้วย script และ onsubmit ของ R01/R03, dp.js, jQuery และ datepicker แยกเส้นทางพิมพ์/Excel จาก href ของ PHP ทั้งห้ารายงาน ไม่มีการคำนวณตัวเลขตารางในส่วน JS ที่แยกออกมา

**DERIVED** กฎรวมยึด SQL และนิพจน์ของไฟล์ที่เมนูเรียก ตรวจซ้ำกับ PHP/MariaDB และ API **UNKNOWN** ผลบนฐานจริงและ runtime PHP 5.6 เดิม รวมรูปแบบกระดาษจริงใน Phase 10

```mermaid
flowchart LR
 A[ตัวกรองบนหน้า reports] --> B[FastAPI ตรวจ session และสิทธิ์หอ]
 B --> C[SQLAlchemy อ่าน DailyEntry และ ShiftType]
 C --> D[จัดแถว คำนวณ และปัด]
 D --> E[Screen]
 D --> F[Print]
 D --> G[Excel XML]
```
