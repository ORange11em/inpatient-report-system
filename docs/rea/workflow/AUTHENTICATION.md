# เข้าสู่ระบบและยืนยันตัวตน

login.php 24–39 ตรวจช่องก่อนส่ง ส่วน login_check.php 20–43 อ่านบัญชีและตั้ง session FastAPI ตรวจ LoginRequest, normalize username และตรวจ Argon2id คืนข้อความเดียวเมื่อชื่อ รหัส หรือสถานะบัญชีไม่ผ่าน /auth/me ส่งชื่อจริงและสถานะผู้ดูแล

```mermaid
flowchart TD
 A[กรอกบัญชี] --> B[POST auth/login]
 B --> C{บัญชีผ่าน}
 C -->|ใช่| D[สร้าง session และ cookie]
 D --> E[อ่าน auth/me และ auth/csrf]
 E --> F[หน้า entries]
 C -->|ไม่| G[แจ้งชื่อหรือรหัสไม่ถูกต้อง]
 E -->|401| H[ล้างสถานะบัญชี]
```

TC01–03 และ TC29 ตรวจการเข้า ออก การโหลดชื่อจริง บัญชีปิด อายุ session และสิทธิ์ก่อนเข้าสู่ระบบ
