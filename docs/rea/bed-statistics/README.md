# Phase 6 · สถิติเตียงและวันนอน

เริ่มจาก [ผลสรุปและข้อตัดสินใจ](../phases/PHASE-06-BED-STATISTICS.md) หรือ [ผลรายเซลล์](CELL_COMPARISON.md) หลักฐาน OBSERVED คือซอร์สและผลรันจริง DERIVED คือค่าคำนวณแยก UNKNOWN คือจุดที่ยังตัดสินไม่ได้

| หัวข้อ | เอกสาร |
|---|---|
| สูตร 40 รหัส | [R06](BED_TURNOVER_FORMULAS.md) · [R07](LOS_FORMULAS.md) · [R08](OCCUPANCY_FORMULAS.md) |
| ข้อมูลต้นทาง | [ปีงบประมาณ](FISCAL_YEAR.md) · [วันนอน](PATIENT_DAYS.md) · [สถานะและสิทธิ์](STATUS_AND_PERMISSIONS.md) |
| จำนวนเตียง | [เลือก snapshot](BED_CAPACITY.md) · [ฐานหาร](BED_DENOMINATOR.md) · [เปลี่ยนเตียง](VARIABLE_BED_CAPACITY.md) · [SQL กำกวม](LEGACY_SQL_AMBIGUITY.md) |
| การรวมข้อมูล | [ยกเว้นบางหอ](WARD_EXCLUSIONS.md) · [รวมหลายหอ](MULTI_WARD_AGGREGATION.md) · [ข้อมูลครบ](DATA_COMPLETENESS.md) · [รายปี](YEARLY_AGGREGATION.md) · [ปัดเศษ](NUMERIC_PRECISION.md) |
| ตรวจรับ | [ชุดข้อมูล](TEST_FIXTURES.md) · [วิธีรัน](TEST_RESULTS.md) · [Regression](REGRESSION_RESULTS.md) · [ไฟล์ที่เปลี่ยน](IMPLEMENTATION_SUMMARY.md) |

## การรวมรายเดือน

```mermaid
flowchart TD
 A[ข้อมูลเวรตามหอ วัน สถานะ] --> B[จัดกลุ่มตามปีเดือนและหอ]
 B --> C[รวมการเคลื่อนไหวทุกเวร]
 B --> D[ยอดยกมาเวรดึก]
 C --> E[R06 จำหน่ายหารเตียง]
 C --> F[คำนวณวันนอน]
 D --> F
 F --> G[R07 คำนวณเมื่อมีรับ]
 F --> H[R08 เทียบเวรที่บันทึกกับเป้าหมาย]
```

ระดับ A รัน PHP และระบบใหม่ด้วยข้อมูลเดียวกัน B อาศัยผลเดิมและซอร์ส C นิพจน์และการคำนวณอิสระ D ยังไม่มีหลักฐานเพียงพอ ผลของตัวแปรภายในที่ PHP ไม่แสดงอนุมานจากซอร์สและผลปลายทาง แม้ชุดรายงานเป็นระดับ A
