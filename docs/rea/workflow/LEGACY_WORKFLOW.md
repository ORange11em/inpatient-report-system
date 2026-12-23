# ขั้นตอนระบบ PHP

**OBSERVED จากซอร์ส 40ef242** ทุกไฟล์อยู่ใต้ php/inpatient

| ขั้น | ปลายทางและผล |
|---|---|
| เข้าเว็บ | index.php 2 เรียก sess_uin.php 2–8 ส่งกลับ login.php หาก session ไม่ตรง header.php แสดงหัวเว็บ และ account_data.php 3–4 แสดงชื่อ |
| เข้าสู่ระบบ | login.php 24–39 ตรวจช่องแล้ว POST login_check.php 20–43 อ่าน account เก็บชื่อและหอใน session แล้วไปหน้าแรก |
| เลือกเมนู | menu.php 3–35 นับค้าง แยกหอ 00 จากหอผู้บันทึก เมนูรายงานแยกตามประเภทผู้ใช้ |
| เลือกวันและเวร บันทึกและแก้ | insert_data.php และ edit_data.php เรียก myclass.php แปลงวัน myarray.php ใช้ชื่อเดือน สุดท้าย POST manage_data.php เขียน data_all และข้อมูลประกอบ |
| ยืนยันและตรวจค้าง | confirm_data.php 43–52 อ่านแถวรอยืนยันของหอ confirm_data_save.php 12–20 เพิ่ม data_confirm และตั้ง i_status=1 |
| ผู้ดูแลส่งกลับ | return.php 98–123 เลือกหอ วัน เวร และรายการยืนยัน return_save.php 10–16 ตั้ง 0 no_confirm.php 37–75 เปิดรายการค้าง |
| แก้และยืนยันซ้ำ | edit_data เปิดให้แก้แถว 0 แล้วผู้บันทึกยืนยันเพิ่ม ประวัติ data_confirm ใช้หอ วัน เวร เวลาและบัญชี |
| เปิดรายงานและข่าว | menu.php เปิดรายงานตามเมนู index.php 45–68 เปิด news_detail.php ผ่าน Facebox ส่วน news.php และ news_save.php เขียน tb_news |
| ออก | logout.php 2–5 ทำลาย session แล้วไป index.php |

```mermaid
flowchart TD
 A[หน้าแรก] --> B{ตรวจ session}
 B -->|ยังไม่มี| C[เข้าสู่ระบบและรับหอ]
 C --> A
 B -->|มี| D{บทบาทจากหอ}
 D -->|ผู้บันทึก| E[เลือกวันเวรและบันทึก]
 E --> F[รายการรอยืนยัน]
 F --> G[ยืนยันและเก็บผู้ยืนยัน]
 D -->|ผู้ดูแล| H[ตรวจและส่งกลับ]
 H --> F
 G --> I[รายงานและข่าว]
 D --> I
 I --> J[ออกจากระบบ]
```

**DERIVED** เมนูเป็นหลักฐานบทบาทที่ตั้งใจ แต่เงื่อนไขของปลายทาง PHP บางส่วนตรวจเพียง session ระบบใหม่ใช้สิทธิ์รายทรัพยากร **UNKNOWN** อายุ session และผลใน PHP 5.6 บนเครื่องเดิม
