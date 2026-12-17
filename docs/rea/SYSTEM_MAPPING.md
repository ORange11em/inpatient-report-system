# แผนที่ระบบใหม่

| ชั้น | หลักฐานจาก checkout และหน้าที่ |
|---|---|
| UI | Next.js App Router ใน `frontend/app/` มีหน้า login, entries, history, indicators, reports, occupancy, users, admin/master, maintenance และ UI kit |
| Component | `frontend/components/ReportViewer.jsx` ประสานการอ่านและส่งออก `frontend/lib/report-view.mjs` จับคู่ชนิดรายงาน |
| API | `frontend/next.config.mjs` rewrite `/api/v1/:path*` ไป FastAPI `backend/app/api.py:1158` ลงทะเบียน 37 เส้นทาง และแยก `/healthz` |
| ธุรกิจ | `api.py:650–899` ฟอร์ม/รายการ/เหตุการณ์, :900–1062 รายงาน, :1063–1142 ตัวชี้วัด; `reports.py` รายงานตาราง, `occupancy.py` ครองเตียงปีงบ |
| ข้อมูล | `backend/app/models.py` มี 17 โมเดล SQLAlchemy และ Alembic 8 revision ถึง `0008_user_and_ward_names` ใช้ PostgreSQL ผ่าน asyncpg |

## เส้นทางและสัญญา API

| กลุ่ม | หน้าและโค้ด UI | Backend API (prefix /api/v1) |
|---|---|---|
| ผู้ใช้และการยืนยันตัวตน | app/login, components/shell, lib/api.js | auth/login, logout, csrf, me, change-password; admin/users, password |
| ข้อมูลอ้างอิง | app/admin/master, app/users | wards, shifts, wards/{ward_id}/capacity, admin/users |
| วงจรรายการ | app/entries, app/history, lib/entry-workspace.mjs | entry-form, entries, entries/{id}, events, confirm, return, pending-count, status-counts |
| ตัวชี้วัดเสริม | app/indicators และฟอร์ม entries | indicators/pressure/{ward_id}[/{service_date}], indicators/readmission/{ward_id}[/{reporting_month}] |
| รายงาน | app/reports, app/occupancy, components/ReportViewer.jsx | reports/summary/{kind} 14 ชนิด, reports/occupancy 1 ชนิด; reports/daily สำหรับข้อมูลประกอบ |
| ข่าว | app/page.js | GET/POST /news; PUT/DELETE /news/{id} |

`ReportViewer.jsx:127–165` ดึง channel เพิ่มสำหรับ daily, monthly, census-month และ productivity ส่วน occupancy ใช้เส้นทางของตัวเอง `report-view.mjs:106–108` เลือก model ตาม channel และใช้ข้อมูลหลักเมื่อรายงานชนิดนั้นไม่มี channel เฉพาะ การพิมพ์ทำผ่าน window.print (:209) และ Excel XML มาจาก `spreadsheetXML` (:122–139 ใน report-view)

รายละเอียดบทบาทและผลทดสอบ HTTP อยู่ใน [Phase 1](phases/PHASE-01-ANALYSIS.md)

## Phase 3 · W02–W04

[ทางเดินฟิลด์](daily-entry/CURRENT_WORKFLOW.md) เริ่มจาก EntryContextBar และ state ไปถึง Pydantic, SQLAlchemy และ PostgreSQL [เทียบกับ PHP](daily-entry/LEGACY_WORKFLOW.md) คีย์เวรใช้ PK ที่เชื่อมกับ legacy_shift_id อ่านสาขาด้วย entry_id ส่วนแผลกดทับและรีแอดมิตอ่านกลับจาก entry-form และ /indicators ตามหอและวันหรือเดือน ดู [การเขียนข้ามหน้า](daily-entry/INDICATOR_ENTRY.md)

## Phase 4

เพิ่ม [เส้นทางและปลายทางของ Workflow](workflow/CURRENT_WORKFLOW.md) และ [ตารางสิทธิ์](workflow/PERMISSION_MATRIX.md) แยกประวัติหอปิดจากตัวเลือกหอเปิด จับหลักฐานเก่าตาม Phase 2

## Phase 5

[R01–05](report-analysis/REPORT_MAPPING.md) เชื่อมเมนูและไฟล์ PHP กับ /reports?kind= และ API สรุป แยก /reports/daily ที่ใช้กล่อง snapshot และสิทธิ์จาก Phase 4

## Phase 6 · 13 ธันวาคม 2569

R06/R07 ใช้ GET /api/v1/reports/summary/turnover และ /los ส่ง selected เป็น 30 ก.ย. ค.ศ. และ ward_id ถ้ามี R08 ใช้ GET /api/v1/reports/occupancy ส่ง fiscal_year_end เป็น ค.ศ. ทั้งสามใช้ status เดียวกัน ดู [เส้นทางและหลักฐาน](phases/PHASE-06-BASELINE.md) และ [สิทธิ์](bed-statistics/STATUS_AND_PERMISSIONS.md)

## Phase 11 · ข้อมูลย้อนหลัง

W07 · CSV → app/cli/import_legacy*.py → migration_batches และข้อมูลหกกลุ่ม → app/cli/reconcile_legacy*.py เพิ่ม reconcile_legacy_confirmations และตรวจ HTTP ด้วยสิทธิ์ผู้ดูแลกับผู้อ่านหอเดียวหลัง restore · [ผล Phase 11](phases/PHASE-11-MIGRATION.md)

## Phase 12 · 14 ธันวาคม 2569

[เส้นทางทดสอบ](phases/PHASE-12-QA.md) Chromium → Next.js → ส่งต่อคำขอ HTTP ของ browser ไป FastAPI บน loopback → PostgreSQL ชั่วคราว ตรวจ PHP/MariaDB อีกชุดด้วย fixture เดียวกัน ไม่มีการเปลี่ยน API ระบบจริง
