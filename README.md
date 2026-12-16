# ระบบรายงานจำนวนผู้ป่วยใน (Inpatient Aggregate Reporting System)

[ดาวน์โหลดชุดติดตั้ง Docker (Releases)](https://github.com/ORange11em/inpatient-report-system/releases) · [คู่มือติดตั้งแบบออฟไลน์](DEPLOYMENT_DOCKER_TH.md) · [ผลตรวจรับ Phase 12](docs/rea/FINAL_QA.md) · [คำสั่งทดสอบซ้ำบนฐานแยก](docs/rea/phases/PHASE-12-QA.md)

ระบบเว็บสำหรับ **บันทึกจำนวนผู้ป่วยในรายหอผู้ป่วย → ยืนยัน/ส่งกลับแก้ไข → ออกรายงานและพิมพ์/ส่งออก PDF และ Excel** สำหรับพยาบาลและหัวหน้าหอผู้ป่วย ใช้แทนขั้นตอนเดิมที่ทำในระบบ PHP และ Excel

- **Frontend:** Next.js 16 (Standalone) + React 19 (JavaScript) — ทำหน้าที่เป็นหน้าจอและ proxy คำขอไป API
- **Backend:** FastAPI + SQLAlchemy (async) + Alembic บน PostgreSQL
- **ข้อมูลที่เก็บ:** เป็น **ตัวเลขสรุป** (จำนวนเตียง ผู้ป่วยแยกประเภท บุคลากร แผลกดทับ รีแอดมิท) ไม่ได้ออกแบบให้เก็บชื่อหรือ HN ของผู้ป่วย
- **ความปลอดภัย:** ยืนยันตัวตนด้วย session cookie แบบ opaque, รหัสผ่านเก็บเป็น Argon2id hash, ทุกคำสั่งที่เขียนข้อมูลต้องมี CSRF token และรองรับการสำรอง/กู้คืนข้อมูลพร้อมตรวจ SHA-256 checksum

> **สถานะ:** ใช้ภายในโรงพยาบาล อยู่ระหว่างตรวจรับเทียบกับระบบเดิม (`inpatient/`) ผลตรวจและช่องว่างที่ยังเหลือดูใน [INPATIENT_PARITY_TH.md](INPATIENT_PARITY_TH.md) — ยังไม่ถือเป็นการรับรองให้เลิกใช้ระบบเดิมทั้งระบบ

---

## ดาวน์โหลดชุดติดตั้งเซิร์ฟเวอร์ (Docker Offline Bundle)

สำหรับติดตั้งบนเซิร์ฟเวอร์โรงพยาบาล (`linux/amd64`) โดยไม่ต้องให้เซิร์ฟเวอร์ต่ออินเทอร์เน็ต ดาวน์โหลดเพียง **3 ไฟล์** ด้านล่างไปวางในโฟลเดอร์เดียวกันบนเซิร์ฟเวอร์ (ไฟล์ชุดนี้มีเฉพาะโปรแกรมเปล่า ไม่มีฐานข้อมูลจริง ข้อมูลผู้ป่วย หรือรหัสผ่านใด ๆ):

| ไฟล์ดาวน์โหลด | รายละเอียด |
|---|---|
| **[⬇ inpatient-docker-bundle.tar.gz](https://github.com/ORange11em/inpatient-report-system/releases/latest/download/inpatient-docker-bundle.tar.gz)** | ชุด Docker Image รวมเว็บและฐานข้อมูล (`inpatient-web:latest` + `postgres:17-alpine`, `linux/amd64`) |
| **[⬇ docker-compose.yml](https://github.com/ORange11em/inpatient-report-system/releases/latest/download/docker-compose.yml)** | ไฟล์เปิดบริการ `db` และ `web` (ค่าเริ่มต้นพอร์ต `7004`) |
| **[⬇ env.server.example](https://github.com/ORange11em/inpatient-report-system/releases/latest/download/env.server.example)** | ไฟล์ตัวอย่างตั้งค่าเซิร์ฟเวอร์ (เปลี่ยนชื่อเป็น `.env` แล้วแก้ `POSTGRES_PASSWORD` ก่อนรัน) |
| [SHA256SUMS.txt](https://github.com/ORange11em/inpatient-report-system/releases/latest/download/SHA256SUMS.txt) · [ดูทุกเวอร์ชัน (Releases)](https://github.com/ORange11em/inpatient-report-system/releases) | ค่า SHA-256 สำหรับตรวจความสมบูรณ์ของไฟล์ และหน้ารวมรุ่นทั้งหมด |

### คำสั่งเปิดใช้งานด่วนบนเซิร์ฟเวอร์

```bash
# 1. เตรียมไฟล์ตั้งค่าและเปลี่ยนรหัสผ่านฐานข้อมูลใน .env
cp env.server.example .env
nano .env   # แก้ POSTGRES_PASSWORD เป็นรหัสผ่านจริงที่ปลอดภัย

# 2. โหลด Docker Image จากไฟล์ .tar.gz แบบออฟไลน์ และเปิดบริการ
docker load -i inpatient-docker-bundle.tar.gz
docker compose up -d

# 3. สร้างบัญชีผู้ดูแลระบบ (Admin) คนแรก
docker compose exec web sh -c "cd /app/backend && python -m app.cli.create_admin"
```

เปิดใช้งานผ่านเบราว์เซอร์ในวง LAN ได้ที่ `http://<IP-เซิร์ฟเวอร์>:7004` — ดูขั้นตอนฉบับเต็ม การสร้างไฟล์ `.tar` เอง และการสำรอง/กู้คืนข้อมูลได้ที่ **[DEPLOYMENT_DOCKER_TH.md](DEPLOYMENT_DOCKER_TH.md)**

---

## ความต้องการของเครื่อง (สำหรับพัฒนาในเครื่อง)

| สิ่งที่ต้องมี | เวอร์ชัน |
|---|---|
| Node.js | 20.9 ขึ้นไป (แนะนำ 22 LTS) |
| Python | 3.11 ขึ้นไป |
| PostgreSQL | ฐานข้อมูลสำหรับพัฒนา (แยกจาก production, แนะนำ 17) |

## เริ่มใช้งานในเครื่อง (โหมดพัฒนา)

ต้องเปิด **สองหน้าต่าง terminal**: หนึ่งสำหรับ backend (port 8000) และหนึ่งสำหรับ frontend (port 3000)

### 1) Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:APP_ENV = "development"
$env:DATABASE_URL = "postgresql://<ผู้ใช้>:<รหัสผ่าน>@127.0.0.1:5432/<ชื่อฐานข้อมูลพัฒนา>"

.\.venv\Scripts\python.exe -m alembic upgrade head          # สร้าง/ปรับ schema
.\.venv\Scripts\python.exe -m app.cli.create_admin          # สร้างผู้ดูแลระบบคนแรก (ถามรหัสผ่าน)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

ตรวจว่า API ตอบ: <http://127.0.0.1:8000/healthz> — เอกสาร OpenAPI อยู่ที่ `/docs` (เปิดเฉพาะตอน `APP_ENV` ไม่ใช่ production)

> ถ้ามี `uv` อยู่แล้วใช้ `uv sync` / `uv run` แทนได้
> ถ้า username/password มีอักขระสงวนใน URL ต้อง percent-encode ก่อนใส่ `DATABASE_URL`

### 2) Frontend (Next.js)

```powershell
cd frontend
npm install
$env:BACKEND_API_URL = "http://127.0.0.1:8000"
npm run dev
```

เปิด <http://localhost:3000> — Next.js rewrite คำขอ `/api/v1/*` ไปที่ backend ตาม `frontend/next.config.mjs` (ใช้ `INPATIENT_DEV_API_URL` แทนได้เมื่อต้องสลับไป backend คนละพอร์ตในเครื่องเดียว)

### ตัวแปรสภาพแวดล้อม

`backend/.env.example` (backend ไม่อ่านไฟล์ `.env` อัตโนมัติ ต้องตั้งใน shell, Docker Compose หรือ secret manager)

| ตัวแปร | ความหมาย |
|---|---|
| `APP_ENV` | `development` / `production` |
| `DATABASE_URL` | connection string ของ PostgreSQL |
| `DATABASE_SSL_REQUIRED` | บังคับ TLS ไปยังฐานข้อมูล (`true` ใน production เมื่อไม่ได้เปิด `ALLOW_LAN_HTTP`) |
| `DB_SSL_CA_FILE` | path ของ CA certificate |
| `SESSION_TTL_MINUTES` | อายุ session (ค่าเริ่มต้น 480 นาที) |
| `ALLOW_LAN_HTTP` | เปิดโหมดใช้งานผ่าน HTTP ในวง LAN โรงพยาบาลโดยไม่มี TLS (`false` เป็นค่าเริ่มต้น) |
| `COOKIE_SECURE` | กำหนดค่า `Secure` ของ session cookie แยกต่างหาก (ถ้าไม่ระบุจะอิงตาม `APP_ENV` และ `ALLOW_LAN_HTTP`) |

`frontend/.env.example`

| ตัวแปร | ความหมาย |
|---|---|
| `BACKEND_API_URL` | address ของ API สำหรับ rewrite (ไม่ใช่ credential) |
| `NEXT_PUBLIC_SATISFACTION_URL` | URL ระบบความพึงพอใจภายนอก (ถ้ามี) |
| `NEXT_PUBLIC_MAINTENANCE_MODE` | เปิดหน้าปิดปรับปรุงชั่วคราว |

`.env.server.example` (สำหรับ `docker-compose.yml` บนเซิร์ฟเวอร์)

| ตัวแปร | ความหมาย |
|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | ชื่อผู้ใช้ รหัสผ่าน และชื่อฐานข้อมูลใน container `db` |
| `WEB_PORT` | พอร์ตที่เปิดออกหน้าเว็บ (ค่าเริ่มต้น `7004` เพื่อไม่ชนพอร์ต `7001–7003` ของระบบเดิม) |

**ห้าม commit ค่า `.env` จริงหรือไฟล์สำรองข้อมูล** — `.gitignore` ระดับรากปิด `.env*`, ไฟล์ฐานข้อมูล/สำรองข้อมูล (`*.db`, `*.sqlite`, `*.dump`, `*.sql`, `*.csv`, `*inpatient-backup*.json*`, `*.tar`, `*.tar.gz`) และโฟลเดอร์ `data/`, `db/`, `backups/` ไว้แล้ว

## หน้าจอหลัก

| เส้นทาง | ใช้ทำอะไร |
|---|---|
| `/login` | เข้าสู่ระบบ |
| `/` | หน้าแรกและข่าวประกาศ |
| `/entries` | เลือกหอ/วันที่/เวร บันทึก แก้ไข และยืนยันรายการ |
| `/history` | ตรวจสอบประวัติ ยืนยันรายการที่ค้าง และติดตามการส่งกลับแก้ไข |
| `/indicators` | แผลกดทับรายวัน และรีแอดมิท/จำหน่ายรายเดือน |
| `/reports` | เปิด/พิมพ์/ส่งออกรายงานรายวันและรายเดือน |
| `/occupancy` | รายงานอัตราการครองเตียงตามปีงบประมาณ |
| `/users` | จัดการผู้ใช้และสิทธิ์ (ผู้ดูแลระบบ) |
| `/admin/master` | จัดการหอผู้ป่วย ประเภทเวร และความจุเตียงมาตรฐาน (ผู้ดูแลระบบ) |
| `/admin/import` | นำเข้าและตรวจสอบไฟล์ `.sql` จากระบบเก่าผ่านตารางพักข้อมูล (ผู้ดูแลระบบ) |
| `/admin/backup` | สำรองข้อมูลทั้งระบบเป็น `.json.gz` และกู้คืนข้อมูลจากไฟล์สำรอง (ผู้ดูแลระบบ) |

API ใช้ base path `/api/v1` (auth, wards, shifts, entries, reports, indicators, news, admin/users, admin/import, admin/backup) รายการ endpoint ฉบับเต็มอยู่ใน [backend/README.md](backend/README.md)

## โครงสร้างโฟลเดอร์

```text
inpatient-report-system/
├─ frontend/                  หน้าจอ Next.js 16 (JavaScript, Standalone output)
│  ├─ app/                    หน้าจอตามเส้นทาง (login, entries, indicators, history, reports, occupancy, users, admin/*)
│  ├─ components/             คอมโพเนนต์ใช้ร่วม (AppShell, Shared UI primitives, ReportViewer ฯลฯ)
│  ├─ lib/                    ตัวช่วยฝั่งหน้าจอ (api client, วันที่ พ.ศ., มุมมองรายงาน, นำเข้า/สำรองข้อมูล)
│  ├─ styles/                 design tokens และ CSS ของแต่ละหน้า
│  ├─ tests/                  ชุดทดสอบด้วย node:test
│  └─ next.config.mjs         standalone build + rewrite /api/v1 ไปยัง backend
├─ backend/                   API ด้วย FastAPI
│  ├─ app/                    api.py, import_api.py, backup_api.py, backup_service.py, models, schemas, security, reports
│  ├─ app/cli/                create_admin, restore_backup, นำเข้า/กระทบยอดข้อมูลเดิม
│  ├─ alembic/                migration 0001–0011
│  ├─ docs/                   เอกสารนำเข้าข้อมูลเดิม + template CSV
│  └─ tests/                  unittest + สคริปต์ซ้อมย้ายข้อมูลและตรวจความตรงกันของรายงาน
├─ docker/                    entrypoint.sh สำหรับรัน migration และเปิด backend + frontend ใน container เดียว
├─ scripts/                   build_docker_bundle.ps1 / .sh สำหรับแพ็ก Docker image เป็นไฟล์ .tar แบบออฟไลน์
├─ Dockerfile                 Multi-stage image รวม Next.js standalone + FastAPI (inpatient-web:latest)
├─ docker-compose.yml         เปิดบริการ PostgreSQL 17 + เว็บแอปบนเซิร์ฟเวอร์
├─ .env.server.example        แม่แบบไฟล์ตั้งค่า .env บนเซิร์ฟเวอร์
├─ DEPLOYMENT_DOCKER_TH.md    คู่มือติดตั้งบนเซิร์ฟเวอร์ด้วย Docker แบบออฟไลน์
├─ docs/                      สเปก UI, ผลตรวจเทียบระบบเดิม, ภาพหน้าจอ, บันทึกการซ้อมย้ายข้อมูล
├─ output/pdf/                ตัวอย่าง PDF ที่ระบบสร้าง (ข้อมูลสมมติ)
├─ INPATIENT_PARITY_TH.md     ผลตรวจเทียบระบบใหม่กับระบบเดิมทีละเฟส
├─ OPERATIONS_GUIDE_TH.md     คู่มือเปิดระบบและข้อห้ามเกี่ยวกับ production
└─ LICENSE                    สัญญาอนุญาต MIT
```

## การทดสอบ

```powershell
# backend (unittest, ไม่ต้องใช้ฐานข้อมูลจริง)
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -t .

# frontend (node:test)
cd frontend
npm run test:ui

# ตรวจว่า build ผ่าน (สร้าง .next/standalone)
cd frontend
npm run build
```

สคริปต์ใน `backend/tests/` ที่มีคำว่า `run_` / `check_` เป็นเครื่องมือซ้อมย้ายข้อมูลและตรวจความตรงกันของรายงาน ต้องใช้ฐานข้อมูลทดสอบและสำเนาข้อมูลที่ได้รับอนุญาต — ดู [OPERATIONS_GUIDE_TH.md](OPERATIONS_GUIDE_TH.md) และ [backend/docs/legacy_import.md](backend/docs/legacy_import.md)

## เอกสารเพิ่มเติม

- [DEPLOYMENT_DOCKER_TH.md](DEPLOYMENT_DOCKER_TH.md) — คู่มือแพ็กและติดตั้งระบบด้วย Docker แบบออฟไลน์
- [docs/ui-spec.md](docs/ui-spec.md) — สเปก UX/UI และ design tokens
- [docs/ui-progress.md](docs/ui-progress.md) — ความคืบหน้าและคำถามที่ค้างของงาน UI
- [docs/system-architecture-and-flow.md](docs/system-architecture-and-flow.md) — สถาปัตยกรรมและลำดับการทำงาน
- [INPATIENT_PARITY_TH.md](INPATIENT_PARITY_TH.md) — ผลตรวจเทียบระบบเดิม (สูตรรายงาน สิทธิ์ ข้อมูลที่ต่าง)

## ข้อควรระวัง

- รีโปนี้เป็น **public**: ห้าม commit ข้อมูลผู้ป่วยจริง ภาพหน้าจอจากฐานข้อมูลจริง ไฟล์ฐานข้อมูล ไฟล์สำรองข้อมูล หรือ credential ใด ๆ ภาพ/PDF ใน `docs/` และ `output/` สร้างจากข้อมูลสมมติ
- ไฟล์ชุดติดตั้งใน GitHub Releases มีเฉพาะโค้ดแอปพลิเคชันและอิมเมจฐานข้อมูลเปล่า ไม่มีข้อมูลโรงพยาบาลหรือรหัสผ่านใด ๆ
- ระบบนี้เป็นเครื่องมือช่วยสรุปรายงาน ไม่ใช่เครื่องมือวินิจฉัยหรือตัดสินใจทางคลินิก

## สัญญาอนุญาต

เผยแพร่ภายใต้ [MIT License](LICENSE) — ใช้ แก้ไข และแจกจ่ายได้ โดยระบุลิขสิทธิ์เดิมและไม่มีภาระรับประกันใด ๆ (ผู้ถือลิขสิทธิ์คือ `ORange11em`; แก้ชื่อใน `LICENSE` ได้ตามหน่วยงานที่เป็นเจ้าของงาน)
