# Phase 2 · Database mapping และ data structure migration

เริ่มจาก Phase 1 ที่ได้รับการยืนยันบน GitHub `0acf1ab27a6b744a29c40262392c161d89897c43` ใช้ PHP checkout `40ef242ae0a0e993b8de71bd4ff70ccb92099add` และ PostgreSQL สมมติแยก

| ช่วง | ผลส่งมอบ | สถานะ |
|---|---|---|
| 2.1 Legacy database | ตาราง MyISAM 10 ตาราง 106 ฟิลด์, DDL, PHP query, คีย์และความสัมพันธ์เชิงแอป | VERIFIED จากซอร์ส |
| 2.2 Current database | 17 ตาราง ORM, 144 คอลัมน์ก่อนแก้และ 146 หลังแก้, Alembic 0001–0009 และเส้นทาง Model → API → frontend → report | VERIFIED บนฐานใหม่ |
| 2.3 Field mapping | ครบ 106/106, map 99 ฟิลด์, เปลี่ยนชื่อ 34, เปลี่ยนโครงสร้าง 39 (SPLIT 35, MERGED 4), ตัดออกมีเหตุผล 7 | VERIFIED ตามกรณีในตาราง mapping |
| 2.4 Daily entry | ตรง 28 ตัวนับ, Gregorian/BE conversion, สถานะ, คีย์เวร, prepare/readback และแยก last_date | VERIFIED บนฐานสมมติ |
| 2.5 Specialty | 13×2 ช่อง พร้อม FK, orphan และ duplicate gate | VERIFIED บนฐานสมมติ |
| 2.6 Indicator | แยก 0/NULL และวัน/เดือน; readmit.idate คงหลังแก้ | VERIFIED บนฐานสมมติ |
| 2.7 User / status | บัญชีและบทบาท, ผู้ประกาศ/ผู้ยืนยัน, nullable และเหตุการณ์ยืนยันซ้ำ | VERIFIED บนฐานสมมติ |
| 2.8 Gaps | หลักฐานและ priority DB01–DB13 รวมข้อค้างเรื่อง export, ข้อมูลว่าง, ชื่อหอ และฐานเตียง | VERIFIED การวิเคราะห์ |
| 2.9 Implementation | Migration 0009, provenance, ความยาวหัวข่าว, index parity, timezone และ duplicate history | VERIFIED บนฐานสมมติ |
| 2.10 Testing | Baseline/Regression, metadata check, fresh/upgrade/downgrade, import/dry-run/reconcile/rerun, backup/restore/rollback | PARTIAL สำหรับ build ปกติและข้อมูลใช้งานจริง |

[เอกสารรายฟิลด์](../DATABASE_MAPPING.md) · [ER Diagram](../database/ER_DIAGRAM.md) · [ช่องว่าง](../database/DATABASE_GAPS.md) · [การทดสอบ](../database/DATABASE_TEST_RESULTS.md)

Phase 3 รอคำสั่ง เริ่มจาก [NEXT_TASK](../NEXT_TASK.md)
