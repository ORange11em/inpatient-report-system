# ปัญหาที่พบก่อนพัฒนา

- Google Fonts ตอบไม่สำเร็จใน `npm run build` ที่ `next/font/google` สำหรับ Sarabun
- R09 ผิดจากจอเดิมใน fixture 4/12 กรณี รายละเอียดผลรายหอใน [ผลทดสอบ](TEST_RESULTS.md)
- คำสั่ง parity แบบฐานจริงหลายตัวกำหนดชื่อ executable สำหรับ Windows เช่น initdb.exe และ PHP/XAMPP ต้องใช้ harness ที่ชี้ไปฐานทดสอบใหม่สำหรับ Linux
