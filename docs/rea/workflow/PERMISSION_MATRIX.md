# ตารางสิทธิ์

✓ อนุญาตตามเงื่อนไข · — ปฏิเสธ · หอ หมายถึงหอที่มอบหมาย

| Function | Legacy User | Admin | Ward Recorder | Report Reader | Evidence |
|---|---|---|---|---|---|
| เข้าสู่ระบบ หน้าแรก ข่าวเผยแพร่ | บัญชีใน session | ✓ | ✓ | ✓ | login_check.php 20–43 และ /news |
| ร่าง สร้าง แก้ ลบข่าว | เมนูหอ 00 | ✓ | — | — | index.php 61–66 และ require_admin |
| ดูเวร ค้าง ประวัติ | หอ session หรือผู้ดูแล | ทุกหอ | หอ | หอ | menu.php 3–8 และ scope_entry_history |
| เพิ่ม แก้ ยืนยัน | หอผู้บันทึก | หอเปิด | หอเปิด | — | manage_data.php และ lock_active_ward_for_write |
| ส่งกลับ | เมนูหอ 00 | หอเปิด | — | — | return.php และ require_admin |
| ดู/แก้ตัวชี้วัด | ฟอร์มเวรและรายงาน | ดู/แก้ | หอ ดู/แก้ | หอ ดู | ensure_ward_read และ PUT indicators |
| ดู พิมพ์ Excel รวมหลายหอ | ตามเมนู | ทุกหอที่รายงานรองรับ | หอ | หอ | summary_report และชนิด channel |
| คงพยาบาลรวม census-day/month | ผู้ดูแล | ✓ | — | — | menu.php และ summary_report |
| จัดบัญชี หอและเวร | อ้างข้อมูลหลักเดิม | ✓ | — | — | /admin/users, POST/PATCH wards/shifts |
| ดูความจุเตียง | เตียงรายเวร | ทุกหอ | หอ | หอ | GET wards/{id}/capacity |
| เพิ่มช่วงความจุ | เตียงรายเวร | หอเปิด | หอเปิดผ่าน API | — | POST wards/{id}/capacity |

API เพิ่มความจุใช้สิทธิ์เขียนหอที่กำหนดไว้ หน้าจัดการใช้เฉพาะผู้ดูแล Auditor และบัญชีไร้หอได้รายการว่าง การเปลี่ยนข้อมูลต้องผ่าน CSRF และตรวจสิทธิ์ที่ API แม้ไม่มีปุ่มบนจอ
