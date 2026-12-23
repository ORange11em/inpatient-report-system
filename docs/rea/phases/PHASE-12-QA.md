# Phase 12 · วิธีทวนผล

ดู [ผลตรวจรับและขอบเขต](../FINAL_QA.md) และ [สถานะล่าสุด](../PROGRESS.md) ขั้นตอนนี้ใช้เฉพาะ fixture ที่สร้างเอง ทดสอบด้วย Node 24.22.3, npm 11.19.1, Python 3.12, SQLAlchemy 2.1.10, PostgreSQL 17, Playwright 1.57.0 และ Chromium 156 บน Linux

## เริ่มจาก root สาขาพัฒนา

เตรียม dependency ตามคู่มือโครงการ รวม Playwright, PyMuPDF และ pdfplumber ในเครื่องทดสอบ PATH ของ PHP CLI ต้องมี mysqli, calendar และ short_open_tag สำหรับการอ่านระบบเดิม ตั้ง PG_BIN เป็นโฟลเดอร์ initdb/pg_ctl และ PG_CLIENT_BIN เป็นโฟลเดอร์ createdb/pg_dump/pg_restore เวอร์ชันเดียวกัน ใช้ไดเรกทอรีชั่วคราวที่สร้างใหม่ทุกครั้งและชื่อพาธสั้นสำหรับ Unix socket

```bash
set -eu
umask 077
root="$PWD"
py="$root/../.inpatient-rea/venv/bin/python"
qa="$(mktemp -d)"
export TMPDIR="$qa" TEMP="$qa" UI_TEST_OUT="$qa/daily"
export CHROMIUM_BIN=/usr/bin/chromium UI_BASE_URL=http://127.0.0.1:3000
# ระบุ PLAYWRIGHT_MODULE เป็นพาธโมดูลถ้า Playwright อยู่ภายนอก frontend
unset DATABASE_URL DB_SSL_CA_FILE
(cd backend && "$py" -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm ci && npm run test:ui && npm run build)
"$py" codex/rea/check_productivity.py
for test in backend/tests/run_phase{2,3,4,5,6_statistics,7,8,9}*.py; do
  mod="$(basename "$test" .py)"
  (cd backend && "$py" -m "tests.$mod" --pg-bin "$PG_BIN")
done
```

## บริการชั่วคราวและ browser

ใช้พอร์ต 3000 ที่ว่างสำหรับชุดจำลอง UI ซึ่งกำหนด localhost ไว้ และให้ทุกคำขอ API เข้าบริการแยกผ่านตัวส่งต่อของชุดทดสอบ คำสั่ง Phase 10 เปิด Next ที่พอร์ตชั่วคราวเอง เก็บผลดิบและไฟล์บัญชีจำลองไว้นอก Git เสมอ

```bash
(cd frontend && exec node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3000) &
ui=$!
(cd backend && exec "$py" tests/run_daily_workflow.py --pg-bin "$PG_BIN" --pg-client-bin "$PG_CLIENT_BIN") &
api=$!
stop_qa() {
  if test -f "$qa/inpatient-phase3-test-pointer.json"; then
    "$py" -c 'import json,sys,pathlib; pathlib.Path(json.load(open(sys.argv[1]))["stop"]).touch()' "$qa/inpatient-phase3-test-pointer.json"
  fi
  wait "$api" || true
  kill "$ui" || true
}
trap stop_qa EXIT
until test -s "$qa/inpatient-phase3-test-pointer.json"; do kill -0 "$api"; sleep 1; done
for test in daily-workflow daily-readback phase12; do
  (cd frontend && node "tests/browser/$test.cjs")
done
for test in entry-editing history indicators reports text-size; do
  (cd frontend && UI_TEST_OUT="$qa/$test" REPORT_PDF_OUT="$qa/mockpdf" node "tests/browser/$test.cjs")
done
(cd backend && "$py" tests/run_rollout_rehearsal.py --pg-bin "$PG_BIN" --pg-client-bin "$PG_CLIENT_BIN" --out "$qa/rollout" --with-browser --ui-base-url "$UI_BASE_URL")
```

ใช้ daily-workflow ก่อน daily-readback เพราะอ้างรายการที่เพิ่งสร้าง รัน phase12 เพียงครั้งเดียวต่อฐานเพื่อให้วันที่ 29 ก.พ. 2571 เริ่มจากไม่มีเวรบ่าย โฟลเดอร์ TMPDIR แต่ละชุดต้องแยกกัน หากต้องการเก็บภาพทั้ง 98 จุดของ text-size เพิ่ม QA_SCREENSHOTS=1

## รายงานและตัวเทียบ PHP

ติดตั้ง MariaDB ที่มี mariadb-install-db, mariadb และ mariadbd หรือระบุ MARIADB_BASEDIR ไปที่โฟลเดอร์ที่มี bin และ sbin ถ้า PHP ต้องโหลด extension จากพาธเฉพาะ ใช้ PHP_BIN ชี้ CLI wrapper ที่ตั้งค่าไว้ ไม่ส่งค่าเชื่อมต่อระบบเดิมให้เครื่องมือ

```bash
export REPORT_PARITY_OUT="$qa/documents"
export PHP_BIN="${PHP_BIN:-php}" MARIADB_BASEDIR="${MARIADB_BASEDIR:-/usr}"
(cd backend && "$py" -m tests.run_phase10_documents --pg-bin "$PG_BIN" --out "$REPORT_PARITY_OUT" --responsive)
"$py" frontend/tests/browser/verify-report-documents.py "$REPORT_PARITY_OUT/browser-results.json" --negative-tests
(cd backend && "$py" tests/check_legacy_daily.py --php "$PHP_BIN")
(cd backend && "$py" tests/legacy_report_probe.py)
(cd backend && "$py" tests/compare_report_evidence.py)
(cd backend && "$py" -m tests.run_phase6_legacy)
```

ให้รัน `verify-report-documents.py --negative-tests` หลัง browser ปิดเสมอ เก็บ manifest พร้อมโฟลเดอร์ exports และ pdf ในตำแหน่งเดิม โปรแกรมจะเปิด XML ทั้ง 22 ฉบับและอีก 2 ฉบับที่แยกสิทธิ์ ตรวจโครงสร้างครบทุกช่อง (3,393 ช่อง, 2,527 numeric, ขอบเขตสิทธิ์, ไม่มี NUL bytes), ตรวจเนื้อหา PDF ทั้ง 22 ฉบับ (64 หน้า, 4,047 ช่อง) อีกครั้ง และรัน Negative Tests 8 กรณีบนสำเนาชั่วคราวแยก ผลผ่านของ browser เพียงอย่างเดียวไม่ได้ยืนยันไฟล์ที่เก็บลงดิสก์ หากไฟล์เสียให้เก็บผลล้มเหลวนั้นแยกและสร้างหลักฐานใหม่ในไดเรกทอรีใหม่ ห้ามคัดลอกเอกสารเก่ามาทับ ดูผลทวนซ้ำล่าสุด (315 responsive cases, 0/21 sticky header overlap, 8/8 negative tests) ใน [PHASE12_FIX_QA](../PHASE12_FIX_QA.md)

ตัวเทียบใช้หลักฐาน P1 สองระบบในไดเรกทอรีเดียวกัน ตรวจจำนวนรายการและค่าคู่ตามทะเบียน Phase 5 ส่วนช่องที่ PHP เดิมล้มให้ดู exit ของเอกสารรายฉบับใน [FINAL_QA](../FINAL_QA.md) ด้วย การรัน probe สำเร็จไม่ได้รับรองว่า PHP สร้างรายงานครบทุกฉบับ
