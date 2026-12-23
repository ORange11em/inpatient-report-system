# Phase 4 · Workflow and Permissions

- [ระบบ PHP](LEGACY_WORKFLOW.md) · [ระบบใหม่](CURRENT_WORKFLOW.md) · [ผลต่าง](WORKFLOW_GAPS.md)
- [บทบาท](ROLE_MAPPING.md) · [ตารางสิทธิ์](PERMISSION_MATRIX.md) · [เมนู](MENU_MAPPING.md)
- [เข้าระบบ](AUTHENTICATION.md) · [เซสชัน](SESSION_MANAGEMENT.md) · [จัดการผู้ใช้](USER_MANAGEMENT.md)
- [สถานะ](ENTRY_STATE_MACHINE.md) · [การจับคู่](STATUS_MAPPING.md) · [ยืนยัน](CONFIRMATION.md) · [ส่งกลับ](RETURN_FOR_CORRECTION.md)
- [ประวัติและค้าง](PENDING_AND_HISTORY.md) · [หลักฐานย้อนหลัง](AUDIT_TRAIL.md)
- [ข้อมูลหลัก](MASTER_DATA_WORKFLOW.md) · [ข่าว](NEWS_WORKFLOW.md) · [ระบบภายนอกและปิดปรับปรุง](EXTERNAL_AND_MAINTENANCE.md)
- [การเปลี่ยนแปลง](IMPLEMENTATION_SUMMARY.md) · [กรณีทดสอบ](TEST_CASES.md) · [ผลทดสอบ](TEST_RESULTS.md)

**OBSERVED** REA 7.1.0 วิเคราะห์ JavaScript 23 ไฟล์ AST 40,842 nodes parse failures 0 นำจาก index, login, confirm_data, return, news, insert_data, edit_data และไฟล์ JavaScript ที่อ้างถึง โดยห่อ handler ของ HTML เป็นฟังก์ชันก่อน parse พบ chkData, Facebox, datepicker และ handler ถามยืนยันในซอร์ส Evidence ID ev_105d3e640c653f88ac8ff5c98e48289c37a217ac3b8584d2bc89fde5c5f865b7

**DERIVED** อ่าน PHP และ SQL โดยตรงเพื่อยืนยัน redirect, menu, form action และ session ที่ประกอบ HTML **UNKNOWN** เงื่อนไข dynamic บางส่วนและผลบน PHP 5.6 เดิม การวิเคราะห์ static มีข้อจำกัด alias และไม่รันหน้า PHP หลักฐานดิบเก็บนอก Git
