# ปัญหาที่พบก่อนพัฒนาและผลตรวจ Phase 1

| ID | ปัญหา / ผลกระทบ | สถานะ |
|---|---|---|
| K01 | Build Turbopack ปกติดึง Sarabun จาก Google Fonts ไม่ได้ใน environment นี้ การใช้ Webpack และ fixture ของฟอนต์ที่มีในเครื่องผ่าน | BLOCKED เฉพาะ build ปกติ |
| K02 | สูตรจอ R09 ใช้น้ำหนักเอกสารในระบบใหม่ทุกช่องทาง จอผิด fixture 4/12 กรณี | DIFFERENT |
| K03 | PHP พิมพ์/Excel R09 เรียก fetch_row จากตัวแปรผิดและล้มทั้งสองช่อง | BLOCKED ผลเอกสารเต็ม พิสูจน์นิพจน์น้ำหนักแยกแล้ว |
| K04 | ยอด NB ต่างใน R01, R04 และ R05 จากชื่อ/นิพจน์เดิม รวม R03 มีจุดเสี่ยงตามบล็อก source และกรณีเดือนทดสอบไม่มีจำหน่าย PHP 8 หารศูนย์ | DIFFERENT/PARTIAL |
| K05 | R06/R08 แถวรวม PHP ผันตามลำดับแถวที่นำเข้า ความจุที่มีวันที่ใช้และฐานย้อนหลังยังต้องกำหนด | DIFFERENT |
| K06 | Excel R15 ชี้ไป R08 ใน PHP ส่วน XML ใหม่ออกตามชนิด R15 | DIFFERENT โดยรักษาชนิดที่ผู้ใช้เลือก |
| K07 | ระบบ contentment อยู่ภายนอก และไฟล์ส่งออกข้อมูลย้อนหลังจากงานจริงอยู่นอกขอบเขต | UNVERIFIED |
| K08 | ชุด integration ต้นทางมีพาธ Windows เช่น initdb.exe/XAMPP รอบนี้ใช้ Linux harness และ runtime ในพื้นที่ส่วนตัวเทียบได้ ผล PHP ยังใช้ PHP 8 และ shim ไม่ใช่การรับรอง runtime PHP 5/MySQL production | PARTIAL |
