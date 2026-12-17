# คู่มือการติดตั้งระบบรายงานจำนวนผู้ป่วยในด้วย Docker (แบบออฟไลน์)

คู่มือนี้ใช้สำหรับแพ็กระบบทั้งหมด (หน้าเว็บ Next.js + หลังบ้าน FastAPI + ฐานข้อมูล PostgreSQL 17) เป็นไฟล์เดียวเพื่อนำไปเปิดใช้งานบนเซิร์ฟเวอร์โรงพยาบาลผ่านวง LAN โดยไม่จำเป็นต้องให้เซิร์ฟเวอร์ต่ออินเทอร์เน็ต

> **ทางลัด (โหลดไฟล์เดียวจบ ไม่ต้อง build หรือแก้ `.env` เอง):** ดาวน์โหลด **[inpatient-server-kit.zip](https://github.com/ORange11em/inpatient-report-system/releases/latest/download/inpatient-server-kit.zip)** จากหน้า [GitHub Releases ล่าสุด](https://github.com/ORange11em/inpatient-report-system/releases/latest) แล้วรัน `unzip inpatient-server-kit.zip && cd inpatient-server-kit && bash start.sh` (สคริปต์จะสุ่มรหัสผ่านฐานข้อมูลลง `.env`, โหลด Image และเปิดระบบให้ทันที) จากนั้นสร้างผู้ดูแลคนแรกด้วย `docker compose exec web sh -c "cd /app/backend && python -m app.cli.create_admin"`

---

## ขั้นที่ 1: สร้างไฟล์ `inpatient-docker-bundle.tar` บนเครื่องพัฒนา (กรณีต้องการ build เอง)

ตรวจสอบว่าเปิดใช้งาน Docker Desktop / Docker Engine แล้ว จากนั้นรันสคริปต์จากโฟลเดอร์รากของโปรเจกต์:

**บน Windows (PowerShell):**
```powershell
.\scripts\build_docker_bundle.ps1
```

**บน Linux / macOS:**
```bash
bash scripts/build_docker_bundle.sh
```

สคริปต์จะสร้าง image `inpatient-web:latest` (สถาปัตยกรรม `linux/amd64`), ดึง `postgres:17-alpine` และรวมทั้งสอง image บันทึกไว้ที่ **`../inpatient-docker-bundle.tar`** (อยู่นอกโฟลเดอร์ repo เพื่อป้องกันการเผลอ commit ขึ้น Git)

---

## ขั้นที่ 2: ไฟล์ที่ต้องอัปโหลดขึ้นเซิร์ฟเวอร์

สร้างโฟลเดอร์สำหรับระบบบนเซิร์ฟเวอร์ (เช่น `/opt/inpatient-report-system`) แล้วคัดลอกไฟล์เพียง **3 ไฟล์** ไปวาง:

1. `inpatient-docker-bundle.tar` (ไฟล์ที่ได้จากขั้นที่ 1)
2. `docker-compose.yml`
3. `.env.server.example` (คัดลอก/เปลี่ยนชื่อเป็น `.env` บนเซิร์ฟเวอร์)

จากนั้นเปิดแก้ไขไฟล์ `.env` บนเซิร์ฟเวอร์:
```bash
cp .env.server.example .env
```

- เปลี่ยนค่า `POSTGRES_PASSWORD=CHANGE_ME_STRONG_PASSWORD` เป็นรหัสผ่านที่ปลอดภัยเฉพาะของเซิร์ฟเวอร์
- ตรวจสอบ `WEB_PORT=7004` (ค่าเริ่มต้นคือพอร์ต `7004` เพื่อไม่ให้ชนพอร์ต `7001–7003` ของระบบเดิม ปรับได้ตามต้องการ)
- คงค่า `APP_ENV=production` และ `ALLOW_LAN_HTTP=true` สำหรับการใช้งานผ่าน HTTP ในวง LAN ภายในโรงพยาบาล
- หากต้องการใช้รหัสผ่านที่มีอักขระพิเศษใน `DATABASE_URL` แนะนำให้ใช้ตัวอักษรและตัวเลขที่ปลอดภัยกับ URL (หลีกเลี่ยง `@`, `:`, `/`, `#`, `?`, `%`)

> **ข้อควรระวัง:** ห้ามนำไฟล์ `.env` จริง หรือไฟล์สำรองข้อมูลอัปโหลดขึ้น GitHub หรือพื้นที่สาธารณะเด็ดขาด

---

## ขั้นที่ 3: โหลด Image และเปิดระบบบนเซิร์ฟเวอร์

รันคำสั่งต่อไปนี้ในโฟลเดอร์ที่วางไฟล์ทั้ง 3 ไฟล์บนเซิร์ฟเวอร์:

```bash
# 1. โหลด Docker images จากไฟล์ .tar แบบออฟไลน์
docker load -i inpatient-docker-bundle.tar

# 2. เปิดบริการฐานข้อมูลและหน้าเว็บ (รัน migration อัตโนมัติตอนเริ่มระบบ)
docker compose up -d

# 3. ตรวจสถานะ container ทั้ง 2 ตัว (รอจนขึ้น healthy)
docker compose ps

# 4. สร้างบัญชีผู้ดูแลระบบ (Admin) คนแรก
docker compose exec web sh -c "cd /app/backend && python -m app.cli.create_admin"
```

เมื่อสร้างผู้ดูแลระบบเสร็จแล้ว เปิดเบราว์เซอร์ในวง LAN ไปที่:
```text
http://<IP-ของเซิร์ฟเวอร์>:7004
```

*(หากต้องการอัปเดตเวอร์ชันในภายหลัง ให้โหลดไฟล์ `.tar` ใหม่ด้วย `docker load -i inpatient-docker-bundle.tar` แล้วรัน `docker compose up -d` ข้อมูลใน volume `inpatient_pgdata` จะยังคงอยู่ครบถ้วน)*

---

## ขั้นที่ 4: การนำเข้าข้อมูลเก่า และการสำรอง/กู้คืนข้อมูล

### 1) นำเข้าข้อมูลจากระบบเก่า (`.sql`)
1. เข้าสู่ระบบด้วยบัญชีผู้ดูแลระบบ
2. ไปที่เมนู **การจัดการระบบ → นำเข้าข้อมูลระบบเก่า** (`/admin/import`)
3. อัปโหลดไฟล์ `.sql` จากระบบเดิม ตรวจสอบรายการในตารางพักข้อมูล แก้ไขหรือข้ามรายการที่มีปัญหา แล้วกดยืนยันนำเข้า

### 2) สำรองและกู้คืนข้อมูลผ่านหน้าเว็บ (`/admin/backup`)
- **สำรองข้อมูล:** ไปที่เมนู **การจัดการระบบ → สำรองและกู้คืนข้อมูล** (`/admin/backup`) ตรวจจำนวนรายการปัจจุบัน แล้วกด **ดาวน์โหลดไฟล์สำรองข้อมูล** เพื่อรับไฟล์ `inpatient-backup-YYYYMMDD-HHMMSS.json.gz` เก็บไว้ในที่ปลอดภัยภายในหน่วยงาน
- **กู้คืนข้อมูลผ่านหน้าเว็บ:** อัปโหลดไฟล์ `.json` หรือ `.json.gz` ในการ์ด **กู้คืนข้อมูลจากไฟล์สำรอง** กด **ตรวจสอบไฟล์สำรอง** เพื่อดูสรุปข้อมูล แล้วกดยืนยันกู้คืน (ระบบจะแทนที่ข้อมูลทั้งหมดภายใน Transaction เดียว และให้เข้าสู่ระบบใหม่)

### 3) กู้คืนข้อมูลผ่านบรรทัดคำสั่ง (CLI) ลงฐานข้อมูลใหม่ที่ยังว่างเปล่า
หากต้องการกู้คืนไฟล์สำรองลงฐานข้อมูลเปล่าบนเซิร์ฟเวอร์โดยใช้ CLI ให้คัดลอกไฟล์สำรองเข้า container หรือ mount ชั่วคราว แล้วรัน:

```bash
# ขั้นแรก: โหมดทดสอบ (Dry-run) ตรวจ checksum และดูสรุปจำนวนรายการโดยไม่แก้ฐานข้อมูล
docker compose exec -T web sh -c "cd /app/backend && python -m app.cli.restore_backup --file /tmp/inpatient-backup.json.gz"

# ขั้นที่สอง: สั่งกู้คืนจริงลงฐานข้อมูลเปล่า (ระบบจะปฏิเสธทันทีหากฐานข้อมูลปลายทางมีข้อมูลอยู่แล้ว)
docker compose exec -T web sh -c "cd /app/backend && python -m app.cli.restore_backup --file /tmp/inpatient-backup.json.gz --apply"
```
