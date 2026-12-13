# ก่อนแก้ Phase 6 · 13 ธันวาคม 2569

## OBSERVED

- GitHub ORange11em/inpatient-report-system สาขา feature/rea-inpatient-migration ที่ `2770c3bb1edb36ee5e4f0b04df5cda99d71250c5` ตรงกับ HEAD และ ls-remote หลัง fetch แบบระบุ ref ปรับ tracking ที่ค้างอยู่ 0acf1ab โดยไม่เปลี่ยนไฟล์ทำงาน ประวัติเต็ม Phase 0–5 มี cb57f78, 0acf1ab, 402c81e, 5942a23, d1d3b9b และ 2770c3b ตามลำดับ พบเอกสาร การย้ายฐาน การกรอก สิทธิ์และรายงานพร้อมชุดทดสอบเดิม
- อ่าน Master Prompt ข้อ 14 เอกสารราก กลุ่ม database, daily-entry, workflow, report-analysis และ [หลักฐานเตียง](../../bed-report-parity.md) กับ [ข้อมูลเทียบเดิม](../../bed-report-evidence.json) เทียบต้นฉบับ 40ef242 และฐานทดสอบที่สร้างจาก DDL โดยไม่ใช้ข้อมูลจริง
- REA CLI 7.1.0 วิเคราะห์ JavaScript แบบ static ก่อนแก้ Evidence ID `ev_f86749a0176c99ddcce6418a991791960676288aa20df958e76f5ae96be32d88` ด้วย analyze-javascript-application --detail complete จำนวน 8 ไฟล์ 8,710 โหนด AST ไม่มี parse failure แยก onload ด้วย wrapper จากไฟล์พิมพ์ทั้งสามบรรทัด 25 และคัดลอก ReportViewer.jsx, ReportTables.jsx, app/occupancy/page.js, report-view.mjs, thai-date.mjs ลงพื้นที่ชั่วคราว ไม่ได้เก็บผลดิบใน Git
- ตรวจ PHP โดยตรง เมนูเรียก bed_turn_overrate.php, los.php, bed_rate.php ตามลำดับ ฟอร์ม POST ปี พ.ศ. year1 และ i_status ทั้งหมด/1/0 ไม่มีตัวเลือกหอ ปุ่มบรรทัด 75,75,76 ส่ง GET ไป report/ชื่อเดิม_r.php พร้อม ac=p เรียก window.print() หรือ ac=e ส่ง HTML สำหรับ Excel วันที่และตัวเลขคำนวณบนเซิร์ฟเวอร์ header.php กับ account_data.php เป็นส่วนหัวและบริบทผู้ใช้ myarray.php มีป้ายเดือน แต่ลำดับจริงมาจาก tb_month ส่วน insert_data.php:180–197 และ manage_data.php:31,81 เก็บสถานะและ snapshot ที่นำมาใช้
- ตรวจ frontend จากหน้า reports และ occupancy ผ่าน ReportViewer ใช้ requestId กันผลเก่า มีการแปลง พ.ศ. ครั้งเดียว ไม่มีการคำนวณอัตรารายเดือนซ้ำ ส่วนต่างปีเป็นฟังก์ชันเพิ่มของระบบใหม่ การส่งออกเดิมขาดขอบเขตหอและสถานะใน XML
- Backend unittest 47 ผ่าน Frontend UI 68 ผ่าน PostgreSQL แยก HTTP 278 ตรวจค่า 92/96 ต่างเดิม R09 หน้าจอหอ 10, 12, 13, 28 ส่วน npm run build ติดการโหลด Google Fonts Sarabun ตั้งแต่ก่อนแก้

## DERIVED และ UNKNOWN

รายหอเลือกเตียงท้ายลำดับ แต่แถวรวม R06/R08 ไม่มีเกณฑ์เลือกใน SQL ต้องสลับลำดับนำเข้าและคงวิธีใหม่ระหว่างรอคำตัดสิน R07 อาจใช้ยอดยกมาค้างเมื่อไม่มีดึกวันที่ 1 และ R08 ใช้ round แบบ half-even เสี่ยงต่างจาก number_format

REA ไม่รัน PHP หรือพิสูจน์การทำงานบนเบราว์เซอร์ รายการนำเข้าที่ไม่ได้คัดลอกอยู่นอกกราฟ ประเมิน runtime แยกด้วย PHP 8.4 และตัวจำลองส่วนเชื่อมต่อ เฉพาะฐานสมมติ ไม่ยืนยัน PHP 5.6 บนเครื่องจริง
