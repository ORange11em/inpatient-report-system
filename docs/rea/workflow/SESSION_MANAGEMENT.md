# เซสชันและออกจากระบบ

auth_sessions เก็บ token hash, CSRF hash, expires_at, revoked_at คุกกี้ HttpOnly และ SameSite=Lax ใช้ Secure ตาม config ระบบตรวจ session และ is_active ทุกครั้ง การเขียนใช้ X-CSRF-Token

- logout ยกเลิกเซสชันและส่งลบคุกกี้ เมื่อพบ 401 authentication_required จาก API หน้าจอล้างชื่อและ CSRF แล้วไป login
- AuthProvider ใช้หมายเลขคำขอป้องกันผล refresh ที่เก่ากว่ากลับมาเปิดสถานะเดิม ข้อมูลเข้าสู่ระบบผิดยังขึ้นข้อความในหน้า login
- เปลี่ยนรหัสผ่านตรวจรหัสปัจจุบัน ยกเลิกเซสชันอื่น Reset โดยผู้ดูแลใช้สัญญาเดิม การเปลี่ยนสิทธิ์มีผลกับการตรวจครั้งถัดไป
- Backend ทดสอบ expiry ด้วยเวลาสมมติ Chromium ทดสอบการตอบสนองของหน้าเว็บด้วย 401 ที่ควบคุมได้

sess_uin.php 2–8 และ logout.php 2–5 เป็นหลักฐานฝั่งเดิม ค่า TTL เดิมยังไม่ทราบ
