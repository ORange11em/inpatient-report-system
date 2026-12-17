# Phase 12 Fix QA · รายงานการตรวจสอบและเสริมชุด Regression Tests

14 ธันวาคม 2569 · สาขา `feature/rea-inpatient-migration` · ฐานก่อนตรวจสอบ [`a59704e`](https://github.com/ORange11em/inpatient-report-system/commit/a59704e) · คอมมิตงานโค้ดและชุดทดสอบรอบนี้: [`2a98410`](https://github.com/ORange11em/inpatient-report-system/commit/2a98410), [`800518a`](https://github.com/ORange11em/inpatient-report-system/commit/800518a)

**สถานะความพร้อมใช้งานจริง:** **ยังไม่อนุมัติให้ใช้จริง (BLOCKED ทางธุรกิจ)** — ประเด็นทางเทคนิคด้าน Build, UX/UI Responsive, Sticky Header, Login Alert, PDF/Excel Disk Re-verification และ Negative Tests ผ่านครบตามขอบเขตจำลองแล้ว แต่ยังรอคำตัดสินทางธุรกิจของเจ้าของรายงานสำหรับ R06/R08 ฐานเตียงรวม, R07 ยอดดึกวันที่ 1 ขาด, R09 F36 และการทำ UAT บนข้อมูลจริง

---

## สรุปสถานะงานทั้ง 5 Tasks

| Task | หัวข้อ | สถานะ | สรุปผล |
|---|---|---|---|
| Task 1 | แก้ Build โหลดฟอนต์ Sarabun ไม่สำเร็จ | ALREADY VERIFIED | โค้ดเดิมใช้ `@fontsource/sarabun` 5.3.1 (400/500/600/700 ไทย+อังกฤษ) แล้ว; ทดสอบซ้ำ `npm ci`, `test:ui` 76/76, `build` Turbopack 12/12 Routes และ Chromium ตรวจโหลดฟอนต์ในเครื่อง 8 ไฟล์ HTTP 200, 0 Google Fonts request |
| Task 2 | แก้ข้อความแจ้งเตือนหน้าเข้าสู่ระบบ | ALREADY VERIFIED | โค้ดเดิมกำหนด `.login-panel [role="alert"] { font-size: var(--text-base); }` แล้ว; ทดสอบซ้ำครบ 3 ระดับ × 7 ขนาดจอ (21/21): 100%=16px, 112.5%=18px, 125%=20px ไม่ล้น ไม่ทับปุ่ม Login และ Login/Logout ผ่าน |
| Task 3 | แก้ตารางรายงานล้นและข้อความถูกตัด | ALREADY VERIFIED | โค้ดเดิมปรับ `reports.css` (`table-layout: auto`, `min-width: 5em`, `white-space: nowrap` ตัวเลข, `--compact-column-width: 7rem` บนมือถือ) แล้ว; ทดสอบขยายครบ **315/315 กรณี** (15 รายงาน × 7 ขนาดจอ × 3 ระดับข้อความ รวม 360px/390px Table View) ผ่าน 0 failed |
| Task 4 | แก้หัวหน้าจอบังแถบข้อมูลเวร | FIXED | โค้ดเดิมแก้ overlap เหลือ 0/21 แล้ว; เสริม defensive guard ใน `ShellFrame.jsx` (null ref guard, `lastHeight` deduplication ป้องกันเขียน style ซ้ำ/loop, และ `ResizeObserver` fallback ไป `--header-height`) ทดสอบครบ 21/21 กรณี (0/21 ทับกัน) + Sticky News 9/9 + Sidebar/Focus Mode/Live Resize |
| Task 5 | ปรับ Regression Tests และตรวจ PDF/Excel | FIXED | ขยาย `text-size.cjs` (Sarabun 400–700, Login Alert 3 ระดับ, Sticky Header 21/21, Sticky News 9/9), ขยาย `report-parity.cjs` (315/315 กรณี รวม 112.5% และ 390px Table View + XML metadata), ยกระดับ `verify-report-documents.py` (ตรวจ PDF 22 ฉบับ 64 หน้า 4,047 ช่อง + เปิดซ้ำ Excel XML 24 ฉบับครบ 3,393 ช่อง/2,527 numeric + Negative Tests 8/8 กรณี) |

---

## รายละเอียดการตรวจสอบและแก้ไขรายหัวข้อ

### งานที่ 1 · Build โหลดฟอนต์ Sarabun (`ALREADY VERIFIED`)

1. **ปัญหาที่พบ**: ในอดีต `next/font/google` ดึงฟอนต์ Sarabun จาก Google Fonts ระหว่าง build ไม่ได้ในสภาพแวดล้อมปิดเครือข่าย (K01)
2. **สาเหตุที่ตรวจสอบได้**: ตรวจซอร์สล่าสุดพบว่าโครงการเปลี่ยนมาใช้ `@fontsource/sarabun` เวอร์ชัน `5.3.1` ที่ bundle ในเครื่องแล้ว และไม่เหลือการ import `next/font/google` หรือ `fonts.googleapis.com`
3. **ไฟล์ที่เกี่ยวข้อง**: `frontend/app/layout.js`, `frontend/app/globals.css`, `frontend/styles/tokens.css`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/next.config.mjs`
4. **วิธีแก้ไข**: ไม่มีการแก้ไขโค้ดซ้ำ (รักษางานเดิมที่ถูกต้อง); ทดสอบซ้ำครบทั้ง Build และ Chromium Runtime และเพิ่ม assertion อัตโนมัติใน `text-size.cjs` (งานที่ 5)
5. **ผลทดสอบก่อนแก้ (Baseline รอบนี้)**: `npm ci` exit 0, `npm run test:ui` 76/76 exit 0, `npm run build` (Next.js 16.4.6 Turbopack) 12/12 Routes exit 0
6. **ผลทดสอบหลังตรวจซ้ำใน Chromium**: โหลดฟอนต์ Sarabun ภายในเครื่อง 8 ไฟล์ HTTP 200; น้ำหนัก 400, 500, 600, 700 ภาษาไทย (`ผู้ป่วยน้ำเกลือ ปัจจุบัน ก่อให้เกิด`) และอังกฤษ (`Inpatient 0123456789`) `status === 'loaded'` ครบ; `googleFontReqs = []`; `errorFaces = []`; `body` และ `@media print` ใช้ `Sarabun, "Leelawadee UI", Tahoma, sans-serif`
7. **คำสั่งที่ใช้ทดสอบ**: `(cd frontend && npm ci && npm run test:ui && npm run build)` และสคริปต์ตรวจ Chromium บน `next start`
8. **Exit Code**: `0` ทุกคำสั่ง
9. **ข้อจำกัดที่ยังเหลือ**: ไม่มีสำหรับ Build และ Chromium headless
10. **สิ่งที่ยังไม่ได้ทดสอบ**: เครื่องพิมพ์จริงและเบราว์เซอร์ Safari/Firefox

---

### งานที่ 2 · ข้อความแจ้งเตือนหน้าเข้าสู่ระบบ (`ALREADY VERIFIED`)

1. **ปัญหาที่พบ**: เดิม `.ui-callout` ใช้ `font-size: var(--text-sm)` ทำให้ข้อความแจ้งเตือนใน `.login-panel [role="alert"]` มีขนาด 14px/17.5px แทนที่จะเป็น 16px/18px/20px ตามระดับข้อความ
2. **สาเหตุที่ตรวจสอบได้**: `frontend/app/globals.css:152` มีกฎ `.login-panel [role="alert"] { margin: 0; font-size: var(--text-base); }` ซึ่งชนะ `.ui-callout` (`foundation.css:59`) ด้วย specificity ที่สูงกว่า และอ้างอิง `--text-base: calc(1rem * var(--text-scale, 1))` แต่ชุดทดสอบ `text-size.cjs` เดิมตรวจเพียง 2 ระดับ (100% และ 125%) ยังไม่ครอบคลุม 112.5% (18px) และตำแหน่งเทียบปุ่มเข้าสู่ระบบ
3. **ไฟล์ที่เกี่ยวข้อง**: `frontend/app/login/page.js`, `frontend/app/globals.css`, `frontend/styles/foundation.css`, `frontend/styles/tokens.css`, `frontend/tests/browser/text-size.cjs`
4. **วิธีแก้ไข**: คง CSS เดิมที่ถูกต้องไว้ และขยาย Regression Test ใน `text-size.cjs` (งานที่ 5) ให้ตรวจครบ 3 ระดับ (16/18/20px) และ geometry
5. **ผลทดสอบก่อนแก้ (Baseline รอบนี้)**: วัดจริงด้วย `getComputedStyle()` บน Chromium ครบ 7 ขนาดจอ (360–1920px) × 3 ระดับ = 21/21 กรณี: 100%=`16px` (`line-height: 26.4px`), 112.5%=`18px` (`29.7px`), 125%=`20px` (`33px`), ระยะห่างถึงปุ่มเข้าสู่ระบบ `20px`, `scrollWidth === clientWidth`, ข้อความยาวขึ้นบรรทัดใหม่ได้ไม่ถูกตัดที่ 360px/125%, Login (`/entries`) และ Logout (`/login`) ทำงานถูกต้อง
6. **ผลทดสอบหลังปรับ Regression Test**: `text-size.cjs` ผ่าน `[16, 18, 20]` และ Fault-Injection จำลอง `14px` ตรวจจับ `FAIL` (`14 !== 16`) ได้จริง
7. **คำสั่งที่ใช้ทดสอบ**: สคริปต์ตรวจ 21 กรณีบน Chromium และ `(cd frontend && node tests/browser/text-size.cjs)`
8. **Exit Code**: `0`
9. **ข้อจำกัดที่ยังเหลือ**: ไม่มีในขอบเขต Chromium
10. **สิ่งที่ยังไม่ได้ทดสอบ**: โปรแกรมอ่านหน้าจอจริง (NVDA/VoiceOver) และอุปกรณ์มือถือจริง

---

### งานที่ 3 · ตารางรายงานล้นและข้อความถูกตัด (`ALREADY VERIFIED`)

1. **ปัญหาที่พบ**: เดิมตารางรายงานที่ใช้ `table-layout: fixed` ทำให้หัวตารางภาษาไทยและตัวเลขถูกตัดบนจอแคบ และ `report-parity.cjs` เดิมตรวจเพียง 210 กรณี (15 รายงาน × 7 ขนาดจอ × 2 ระดับ: 100%, 125%) และสลับปุ่ม "ตาราง" เฉพาะ `width === 360`
2. **สาเหตุที่ตรวจสอบได้**: `frontend/styles/reports.css` แก้เป็น `table-layout: auto`, `thead th:not(:first-child) { min-width: 5em; }`, `td.ui-numeric { white-space: nowrap; }`, และลด `--compact-column-width: 7rem` บนมือถือแล้ว จึงต้องทดสอบยืนยันเพิ่มให้ครบทั้ง 3 ระดับข้อความ (รวม 112.5%) และรวมโหมดตารางที่ `390px` เป็น **315 กรณี**
3. **ไฟล์ที่เกี่ยวข้อง**: `frontend/styles/reports.css`, `frontend/styles/foundation.css`, `frontend/components/reports/ReportTables.jsx`, `frontend/lib/report-view.mjs`, `frontend/tests/browser/report-parity.cjs`, `frontend/tests/browser/reports.cjs`
4. **วิธีแก้ไข**: ไม่พบข้อบกพร่อง CSS เพิ่มเติมทั้ง 315 กรณี จึงคง CSS เดิมไว้และขยาย `report-parity.cjs` (งานที่ 5) ให้ตรวจครบ 315 กรณี (รวม `112.5%`, `width < 768` ทั้ง 360px/390px, sticky column overlap และ last column visibility)
5. **ผลทดสอบก่อนปรับชุดทดสอบ (ตรวจตรง 315 กรณีด้วย fixture หลายหอ)**: ผ่าน **315/315 กรณี** (`0` page overflow, `0` cell overflow, `0` wrapped numeric cells จาก `Range.getClientRects()`, `0` tfoot misalignment, `0` sticky overlap, เลื่อนแนวนอนได้ทุกตารางกว้าง)
6. **ผลทดสอบหลังปรับ `report-parity.cjs` บนฐาน FastAPI/PostgreSQL P1 จริง**: ผ่าน **315/315 กรณี** (`PASS 22 report/channel cases; 315 responsive cases; 2 permission/export scopes`) และ Fault-Injection จำลอง `table-layout: fixed; width: 300px` ตรวจจับ `FAIL` (`detected 2967 clipped cells`) ได้จริง
7. **คำสั่งที่ใช้ทดสอบ**: `(cd backend && "$py" -m tests.run_phase10_documents --pg-bin "$PG_BIN" --out "$REPORT_PARITY_OUT" --responsive)` และ `(cd frontend && node tests/browser/reports.cjs)`
8. **Exit Code**: `0`
9. **ข้อจำกัดที่ยังเหลือ**: คอลัมน์ชื่อหอผู้ป่วยยังคงย่อด้วย `ellipsis` + `abbr`/`title` ตาม Design System เดิมเมื่อพื้นที่จำกัด
10. **สิ่งที่ยังไม่ได้ทดสอบ**: อุปกรณ์มือถือจริง (iOS Safari / Android Chrome) และเครื่องพิมพ์จริง

---

### งานที่ 4 · หัวหน้าจอบังแถบข้อมูลเวร (`FIXED`)

1. **ปัญหาที่พบ**: เมื่อ `.shell-header` ขึ้นหลายบรรทัดบนจอแคบหรือเมื่อขยายขนาดตัวอักษร ความสูงจริงเกิน `--header-height` ทำให้บังแถบข้อมูลเวร (ผลอ้างอิงเดิมก่อน Phase 12 เคยทับ 7/14 สูงสุด ~80px) และโค้ด `ShellFrame.jsx` ยังไม่มี null guard, `ResizeObserver` feature guard และการกันการเขียน `--shell-header-height` ซ้ำเมื่อความสูงคงเดิม
2. **สาเหตุที่ตรวจสอบได้**: `frontend/components/shell/ShellFrame.jsx:38-50` วัดความสูงด้วย `ResizeObserver` แล้ว แต่เรียก `header.parentElement` และ `main.style.setProperty(...)` โดยไม่ตรวจ null, ไม่ตรวจ `typeof ResizeObserver`, และไม่เทียบค่าความสูงเดิม (`lastHeight`) อีกทั้ง `text-size.cjs` ตรวจเพียง 14 กรณี (ขาด 112.5% และ Sticky News)
3. **ไฟล์ที่เกี่ยวข้อง**: `frontend/components/shell/ShellFrame.jsx`, `frontend/styles/shell.css`, `frontend/styles/entries.css`, `frontend/styles/home.css`, `frontend/styles/tokens.css`, `frontend/tests/browser/text-size.cjs`
4. **วิธีแก้ไข**: เพิ่ม `header?.parentElement` null guard, ตัวแปร `lastHeight` เพื่อเลี่ยงการเขียน CSS Custom Property ซ้ำ/ป้องกัน ResizeObserver loop, และ `if (typeof ResizeObserver === "undefined") return;` fallback ไปยัง `--header-height` ใน `ShellFrame.jsx` (commit `2a98410`) พร้อมขยาย `text-size.cjs` ให้ตรวจครบ 21 กรณีและ Sticky News 9 กรณี (commit `800518a`)
5. **ผลทดสอบก่อนแก้ (บนฐาน `a59704e`)**: Overlap **0/21 กรณี** (7 ขนาดจอ × 3 ระดับ: 100%, 112.5%, 125%), ระยะห่าง `8.05–8.81px`; Sticky News **0/9 ทับกัน** (`24.25–24.52px`)
6. **ผลทดสอบหลังแก้ (บน commit `2a98410`)**: Overlap **0/21 กรณี** (ระยะห่าง `8.05–8.81px`, กดปุ่มบนแถบเวร hit-test ผ่านทุกกรณี), เลื่อนขึ้น/ลงซ้ำผ่าน, Live Resize ขณะเลื่อน (`1440→360→768→1024→390` ที่ 125%) ผ่าน, ย่อ/ขยาย Sidebar (1024px/125%, ระยะห่าง `8.25px / 8.38px`) ผ่าน, Mobile Focus Mode + Input Focus + ปุ่มบันทึกด้านล่างผ่าน, Sticky News **0/9 ทับกัน**, และ Fault-Injection จำลอง `top: 40px` ตรวจจับ `FAIL` (`header.bottom=158.28125 > context.top=40`) ได้จริง
7. **คำสั่งที่ใช้ทดสอบ**: `(cd frontend && npm run test:ui && npm run build)`, สคริปต์ตรวจ 21 กรณี + โหมดเสริมบน Chromium, และ `(cd frontend && node tests/browser/text-size.cjs)`
8. **Exit Code**: `0`
9. **ข้อจำกัดที่ยังเหลือ**: ไม่มีในขอบเขต Chromium headless
10. **สิ่งที่ยังไม่ได้ทดสอบ**: แป้นพิมพ์สัมผัสจริงบนมือถือ (virtual keyboard) และ Safari/Firefox

---

### งานที่ 5 · ปรับ Regression Tests และตรวจ PDF/Excel (`FIXED`)

1. **ปัญหาที่พบ**:
   - `text-size.cjs` ยังไม่ตรวจการโหลดฟอนต์ Sarabun ครบ 4 น้ำหนัก, ตรวจ Login Alert เพียง 2 ระดับ (ขาด 112.5%), ตรวจ Sticky Header เพียง 14 กรณี (ขาด 112.5% และ Sticky News)
   - `report-parity.cjs` ตรวจ Responsive เพียง 210 กรณี (ขาด 112.5% และไม่ได้สลับปุ่ม "ตาราง" ที่ 390px) และไม่ได้ส่งโครงสร้าง XML คาดหวังให้ตัวตรวจหลังปิด Browser
   - `verify-report-documents.py` เดิมตรวจ Excel XML หลังปิด Browser เพียง parse + root tag + มี Row อย่างน้อย 1 แถว ยังไม่ได้ตรวจโครงสร้างเต็ม (`Styles`, `Worksheet`, `Table`, แถว/คอลัมน์, `String`/`Number`, ทศนิยม, พ.ศ., ผลรวม, ขอบเขตสิทธิ์, NUL bytes) และยังไม่มีชุด Negative Tests 8 กรณีอัตโนมัติ
2. **สาเหตุที่ตรวจสอบได้**: ชุดทดสอบเดิมถูกออกแบบในรอบ Phase 10–12 ก่อนขยายเกณฑ์เป็น 3 ระดับข้อความครบชุดและ Negative Tests 8 กรณี
3. **ไฟล์ที่เกี่ยวข้อง**: `frontend/tests/browser/text-size.cjs`, `frontend/tests/browser/report-parity.cjs`, `frontend/tests/browser/verify-report-documents.py`
4. **วิธีแก้ไข** (commit `800518a`):
   - `text-size.cjs`: เพิ่มการตรวจ Sarabun 400/500/600/700 ไทย+อังกฤษ + 0 Google Fonts request; ขยาย Sticky Header เป็น 21/21 + Sticky News 9/9; ขยาย Login Alert เป็น 3 ระดับ (`[16, 18, 20]`) พร้อมตรวจไม่ล้น/ไม่ทับปุ่ม
   - `report-parity.cjs`: ขยาย `level(n)` และ responsive matrix เป็น **315 กรณี (15×7×3)**; เปลี่ยนเงื่อนไข Table View เป็น `width < 768` (ทั้ง 360px และ 390px); ตรวจ sticky column และคอลัมน์สุดท้าย; บันทึก expected XML metadata (`xmlHeaderIndex`, `xmlHeader`, `xmlBody`, `xmlNumericCells`, `xmlBytes`) ลง manifest
   - `verify-report-documents.py`: เพิ่ม `verify_pdf_file()` ตรวจ raw bytes (`>0`, ไม่ขึ้นต้น NUL, `%PDF-`, `%%EOF`) ก่อนเปิดด้วย PyMuPDF/pdfplumber; เพิ่ม `verify_xml_workbook()` ตรวจ Excel XML ครบ 24 ฉบับหลังปิด Browser (raw bytes ไม่มี NUL, syntax/namespace, `Styles`, `Worksheet`, `Table`, แถว/คอลัมน์, `String`/`Number` 2,527 ช่อง, ทศนิยม, พ.ศ./ชื่อโรงพยาบาล, ผลรวม, ขอบเขตสิทธิ์ `scope-reader`/`scope-multi`); เพิ่ม `--negative-tests` รัน Negative Tests 8 กรณีบนสำเนาชั่วคราวแยก
5. **ผลทดสอบก่อนแก้**: `text-size.cjs` 8 groups / 14 sticky / 2 login alert; `report-parity.cjs` 210 responsive cases; ไม่มี Negative Tests 8 กรณี
6. **ผลทดสอบหลังแก้**: ทุกชุดทดสอบผ่านครบ exit 0 (รายละเอียดในตารางด้านล่าง)
7. **คำสั่งที่ใช้ทดสอบ**: ตามหมวด "คำสั่งทดสอบที่ใช้จริง" ด้านล่าง
8. **Exit Code**: `0` ทุกชุด
9. **ข้อจำกัดที่ยังเหลือ**: ไม่ได้เปิดไฟล์ `.xml` บน Microsoft Excel เดสก์ท็อปจริง; ผล PHP เปรียบเทียบยังใช้ PHP 8.3 + MariaDB 10.11 shim แยก (5/61 กรณีของ PHP เดิมจบ exit 255 ตามเดิมคือ R09 print/excel และ R03 bed-edge-zero)
10. **สิ่งที่ยังไม่ได้ทดสอบ**: ข้อมูลผู้ป่วยจริง, Production DB, เครื่องพิมพ์จริง, Microsoft Excel เดสก์ท็อปจริง, Load/Performance test

---

## ตารางผลทดสอบรวม (แยก Mock HTTP และ Real E2E ชัดเจน)

| Test Case | Expected | Actual | Status |
|---|---|---|---|
| Backend unit tests (`unittest discover`) | 73/73 ผ่าน | 73/73, exit 0 | PASS |
| Frontend unit tests (`npm run test:ui`) | 76/76 ผ่าน | 76/76, exit 0 | PASS |
| Frontend Production Build (`npm run build`, Turbopack) | 12/12 Routes, exit 0, ไม่พึ่ง Google Fonts | 12/12 Routes, exit 0 (Next.js 16.4.6 Turbopack) | ALREADY VERIFIED |
| Sarabun Font Loading ใน Chromium (400/500/600/700 ไทย+อังกฤษ) | โหลดครบ 0 error, 0 Google Fonts req | โหลด 8 ไฟล์ในเครื่อง HTTP 200, 0 error, 0 Google req | ALREADY VERIFIED |
| R09 Productivity (`codex/rea/check_productivity.py`) | 0/12 differences | `R09 differences: 0/12`, exit 0 | PASS |
| Real E2E · `run_daily_workflow.py` (PostgreSQL 16 + FastAPI) | 683 assertions + migration upgrade/downgrade | 683 assertions ผ่าน, exit 0 | PASS |
| Real E2E · `daily-workflow.cjs` | 8 groups, 35 responsive, 0 errors | 8 groups, 35 responsive, 0 page errors, exit 0 | PASS |
| Real E2E · `daily-readback.cjs` | 5 groups, 14 responsive | 5 groups, 14 responsive, exit 0 | PASS |
| Real E2E · `phase12.cjs` (users, master, leap-day, logout) | 105 responsive + CRUD + logout 401 | 105 checks ผ่าน, 0 page errors, exit 0 | PASS |
| Mock HTTP · `entry-editing.cjs` | 20 groups, 0 errors | 20 groups, 0 errors, exit 0 | PASS |
| Mock HTTP · `history.cjs` | 16 groups, 0 errors | 16 groups, 0 errors, exit 0 | PASS |
| Mock HTTP · `indicators.cjs` | 18 groups, 0 errors | 18 groups, 0 errors, exit 0 | PASS |
| Mock HTTP · `reports.cjs` | 18 groups, 15 XML, 2 A4 PDFs | 18 groups, 15 XML, 2 PDFs, 0 errors, exit 0 | PASS |
| Mock HTTP · `text-size.cjs` (ปรับปรุงใหม่) | Sarabun + Login Alert 16/18/20px + Sticky 21/21 + News 9/9 + 15 print/XML | 9 groups, 21/21 sticky header, 9/9 sticky news, `[16, 18, 20]` alert, 15 print/XML, exit 0 | FIXED |
| Real E2E · `run_phase10_documents --responsive` | 278 HTTP, 96 values, 22 คู่เอกสาร, 315 responsive, 2 scopes | 278 HTTP, 96 values, 22 report cases, **315/315 responsive**, 2 scopes, exit 0 | FIXED |
| Post-Browser Disk Verification · PDF (`verify-report-documents.py`) | 22 PDFs, 64 หน้า, 4,047 ช่อง, A4 แนวนอน | 22 PDFs, 64 pages, 4,047 body cells, exit 0 | PASS |
| Post-Browser Disk Verification · Excel XML (`verify-report-documents.py`) | 24 XMLs (22 หลัก 3,393 ช่อง / 2,527 numeric + 2 สิทธิ์) | 24 XML workbooks (22 main: 3,393 cells, 2,527 numeric + 2 scopes), exit 0 | FIXED |
| Negative Tests · ไฟล์เสีย 8 กรณี (`--negative-tests`) | ปฏิเสธครบ 8/8 บนสำเนาแยก | ปฏิเสธครบ 8/8 (4 PDF + 4 XML), exit 0 | FIXED |
| Fault-Injection Regression Proof (3 UI faults) | จับ Failed ได้ครบ 3/3 | จับได้ 3/3 (`14!==16`, overlap `158.28>40`, `2967` clipped cells), exit 0 | PASS |
| PHP Legacy Daily (`check_legacy_daily.py`) | 13 arithmetic + 11 source contracts | 13 arithmetic + 11 source contracts, exit 0 | PASS |
| PHP Legacy Report Probe (`legacy_report_probe.py`, MariaDB 10.11) | 61 reports (56 exit 0, 5 known exit 255) | 56/61 exit 0, 5/61 exit 255 (R09 print/excel, R03 bed-edge-zero), exit 0 | PASS |
| PHP Comparison (`compare_report_evidence.py`) | 1,882 checks, 207 documented, 0 unexpected | `Compared 1882 cells/cases; explained differences 207 unexpected 0`, exit 0 | PASS |

---

## ตารางผล Responsive แยกตามขนาดหน้าจอ

### 1. ตารางรายงาน 15 ฉบับ × 7 ขนาดจอ × 3 ระดับข้อความ (315 กรณี)

| ความกว้าง (px) | จำนวนกรณี (15 รายงาน × 3 ระดับ) | ผ่าน | ไม่ผ่าน | หมายเหตุการตรวจ |
|---:|---:|---:|---:|---|
| 360 | 45 | 45 | 0 | ตรวจทั้ง Card View และ Table View (สลับปุ่ม "ตาราง"), เลื่อนในกรอบได้, ไม่ล้นหน้า, ไม่ตัดเซลล์ |
| 390 | 45 | 45 | 0 | ตรวจทั้ง Card View และ Table View (สลับปุ่ม "ตาราง"), เลื่อนในกรอบได้, ไม่ล้นหน้า, ไม่ตัดเซลล์ |
| 768 | 45 | 45 | 0 | แท็บเล็ต rail, ไม่มี page/cell overflow, sticky column ไม่บังข้อมูล |
| 1024 | 45 | 45 | 0 | เดสก์ท็อป, ไม่มี page/cell overflow, แถวรวมตรงคอลัมน์ |
| 1280 | 45 | 45 | 0 | จอกว้าง, ไม่มี page/cell overflow, ตัวเลขบรรทัดเดียว |
| 1440 | 45 | 45 | 0 | จอกว้าง, ไม่มี page/cell overflow, คอลัมน์แรก/สุดท้ายชัด |
| 1920 | 45 | 45 | 0 | แสดงครบทุกคอลัมน์รวมตารางอัตราครองเตียง 16 คอลัมน์ |
| **รวม** | **315** | **315** | **0** | ผ่านทั้งชุดจำลองหลายหอและชุด E2E FastAPI/PostgreSQL P1 |

### 2. Sticky Header & Entry Context Bar (21 กรณี) และ Login Alert (21 กรณี)

| ความกว้าง (px) | Login Alert (100% / 112.5% / 125%) | Sticky Header Overlap (100% / 112.5% / 125%) | ระยะห่าง Header→Context Bar |
|---:|---|---|---|
| 360 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | 8.72 / 8.05 / 8.38 px |
| 390 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | 8.81 / 8.05 / 8.38 px |
| 768 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | ≥ 8 px |
| 1024 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | ≥ 8 px (Sidebar collapse/expand: 8.25 / 8.38 px) |
| 1280 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | ≥ 8 px (Sticky News: 24.52 / 24.33 / 24.25 px) |
| 1440 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | ≥ 8 px (Sticky News: ≥ 24 px) |
| 1920 | 16px / 18px / 20px (PASS) | 0/3 ทับกัน (PASS) | ≥ 8 px (Sticky News: ≥ 24 px) |

---

## ผล Negative Tests (8/8 กรณีปฏิเสธไฟล์เสียครบ)

| Test Case | ประเภทการจำลองเสีย | ผลจากตัวตรวจ (`verify-report-documents.py`) | Status |
|---|---|---|---|
| `pdf-zero-bytes` | PDF ขนาด 0 bytes | ปฏิเสธ: `empty PDF file (0 bytes)` | PASS |
| `pdf-corrupt-header` | PDF Header ไม่ใช่ `%PDF-` | ปฏิเสธ: `invalid PDF signature` | PASS |
| `pdf-truncated` | PDF ถูกตัดข้อมูลเหลือ 1/3 | ปฏิเสธ: `truncated PDF missing %%EOF trailer` | PASS |
| `pdf-nul-prefix` | PDF มี NUL bytes แทนต้นไฟล์ 4,096 bytes | ปฏิเสธ: `PDF starts with NUL bytes` | PASS |
| `xml-zero-bytes` | XML ขนาด 0 bytes | ปฏิเสธ: `Empty XML workbook` | PASS |
| `xml-invalid-syntax` | XML แท็กผิดโครงสร้าง `<BrokenTag>` | ปฏิเสธ: `Invalid exported workbook` | PASS |
| `xml-truncated` | XML ถูกตัดกลางไฟล์เหลือ 1/2 | ปฏิเสธ: `Invalid exported workbook` | PASS |
| `xml-nul-bytes` | XML มี NUL bytes แทรก 128 bytes | ปฏิเสธ: `Corrupt NUL bytes` | PASS |

---

## คำสั่งทดสอบที่ใช้จริง (เก็บหลักฐานดิบทั้งหมดไว้นอก Git ใน `/tmp/qa-*`)

```bash
# 1. Unit tests & Production build
(cd backend && ../../.inpatient-rea/venv/bin/python -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm ci && npm run test:ui && npm run build)
../.inpatient-rea/venv/bin/python codex/rea/check_productivity.py

# 2. Real E2E Workflow + Mock HTTP Browser Tests (บน /tmp/qa-e2e-*)
# รัน next start -H 127.0.0.1 -p 3000 และ run_daily_workflow.py --pg-bin /usr/lib/postgresql/16/bin
# แล้วรัน daily-workflow.cjs, daily-readback.cjs, phase12.cjs, entry-editing.cjs, history.cjs, indicators.cjs, reports.cjs, text-size.cjs

# 3. Phase 10 Documents (--responsive 315 cases) + Disk Re-verification + 8 Negative Tests + PHP Comparison
(cd backend && "$py" -m tests.run_phase10_documents --pg-bin /usr/lib/postgresql/16/bin --out "$REPORT_PARITY_OUT" --responsive)
"$py" frontend/tests/browser/verify-report-documents.py "$REPORT_PARITY_OUT/browser-results.json" --negative-tests
(cd backend && "$py" tests/check_legacy_daily.py --php /usr/bin/php)
(cd backend && "$py" tests/legacy_report_probe.py)
(cd backend && "$py" tests/compare_report_evidence.py)
```
