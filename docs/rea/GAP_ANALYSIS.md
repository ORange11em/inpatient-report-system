# ช่องว่างเบื้องต้น

| ID | Feature | Legacy File | New File | API | Status | Gap | Priority |
|---|---|---|---|---|---|---|---|
| R09 | Productivity | productivity.php:183–222 | backend/app/reports.py:219–237 | GET reports/summary/productivity | DIFFERENT | ผลต่างจอ 4 จาก 12 กรณีทดสอบรวมสามช่อง | P1 |
| W11 | ความพึงพอใจ | menu.php:21 | frontend/lib/satisfaction.mjs | ระบบภายนอก | UNVERIFIED | ตัวสร้างลิงก์มีทดสอบ แต่การจับคู่บัญชีปลายทางต้องใช้สัญญาจริง | P2 |
