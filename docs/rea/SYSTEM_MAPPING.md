# แผนที่ระบบใหม่

| ชั้น | หลักฐานจาก checkout และหน้าที่ |
|---|---|
| UI | Next.js App Router ใน `frontend/app/` มีหน้า login, entries, history, indicators, reports, occupancy, users, admin/master, maintenance และ UI kit |
| Component | `frontend/components/ReportViewer.jsx` ประสานการอ่านและส่งออก `frontend/lib/report-view.mjs` จับคู่ชนิดรายงาน |
| API | `frontend/next.config.mjs` rewrite `/api/v1/:path*` ไป FastAPI `backend/app/api.py:1158` ลงทะเบียน 37 เส้นทาง และแยก `/healthz` |
| ธุรกิจ | `api.py:650–899` ฟอร์ม/รายการ/เหตุการณ์, :900–1062 รายงาน, :1063–1142 ตัวชี้วัด; `reports.py` รายงานตาราง, `occupancy.py` ครองเตียงปีงบ |
| ข้อมูล | `backend/app/models.py` มี 17 โมเดล SQLAlchemy และ Alembic 8 revision ถึง `0008_user_and_ward_names` ใช้ PostgreSQL ผ่าน asyncpg |
