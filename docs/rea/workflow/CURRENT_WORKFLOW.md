# เส้นทางระบบใหม่

AuthProvider อ่าน /auth/me และ /auth/csrf AppShell แสดงเมนูตามบัญชี หน้า entries, history และ indicators ส่งคำขอพร้อม session และ CSRF แล้ว FastAPI ตรวจสิทธิ์ สถานะ และรุ่น จึงเขียน PostgreSQL ในธุรกรรมเดียวและส่งผลกลับให้ UI อัปเดต

```mermaid
flowchart LR
 A[กดปุ่ม] --> B[แบบฟอร์มและสถานะบัญชี]
 B --> C[API พร้อม session และ CSRF]
 C --> D[ตรวจสิทธิ์ หอ สถานะ รุ่น]
 D --> E[ล็อก PostgreSQL]
 E --> F[บันทึกแถวและเหตุการณ์]
 F --> G[commit]
 G --> H[โหลดรายการและ Badge ใหม่]
 D --> I[แจ้งข้อผิดพลาด]
```

| หน้า | บริการ |
|---|---|
| /login และโปรไฟล์ | /auth/login, /me, /csrf, /logout, /change-password |
| /entries และ /history | /entry-form, /entries, pending-count, status-counts, events, confirm และ return |
| /indicators | ตัวชี้วัดรายวันและรายเดือนตามสิทธิ์หอ |
| /reports และ /occupancy | ขอบเขตหอและชนิดรายงาน รูปแบบพิมพ์และ Excel ใช้ API เดียว |
| /users และ /admin/master | บัญชี หอ เวร และความจุเตียง |
| / และ /maintenance | ข่าว ภาพรวมและหน้าปิดปรับปรุง |

[สิทธิ์](PERMISSION_MATRIX.md) · [ช่องว่าง](WORKFLOW_GAPS.md)
