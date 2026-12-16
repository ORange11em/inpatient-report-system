#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"

generate_password() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 16
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c "import secrets; print(secrets.token_hex(16))"
  else
    LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32
  fi
}

if [ ! -f ".env" ]; then
  if [ ! -f ".env.server.example" ]; then
    echo "ERROR: .env.server.example not found." >&2
    exit 1
  fi
  GENERATED_PW="$(generate_password)"
  sed "s/CHANGE_ME_STRONG_PASSWORD/${GENERATED_PW}/" .env.server.example > .env
  chmod 600 .env
  echo "[1/3] สร้างไฟล์ .env และสุ่มรหัสผ่านฐานข้อมูลอัตโนมัติเรียบร้อยแล้ว"
else
  echo "[1/3] พบไฟล์ .env เดิมอยู่แล้ว — ใช้ค่าเดิมต่อ"
fi

if [ -f "inpatient-docker-bundle.tar.gz" ]; then
  echo "[2/3] กำลังโหลด Docker Image แบบออฟไลน์ (อาจใช้เวลา 10-30 วินาที)..."
  docker load -i inpatient-docker-bundle.tar.gz
elif [ -f "inpatient-docker-bundle.tar" ]; then
  echo "[2/3] กำลังโหลด Docker Image แบบออฟไลน์..."
  docker load -i inpatient-docker-bundle.tar
else
  echo "[2/3] ไม่พบไฟล์ inpatient-docker-bundle.tar(.gz) ข้ามขั้นโหลด image"
fi

echo "[3/3] กำลังเปิดระบบ (db + web)..."
docker compose up -d
docker compose ps

WEB_PORT_VALUE="$(grep -E '^WEB_PORT=' .env | tail -n 1 | cut -d= -f2- || true)"
WEB_PORT_VALUE="${WEB_PORT_VALUE:-7004}"

echo ""
echo "============================================================"
echo "เปิดระบบเรียบร้อยแล้ว! เข้าใช้งานในวง LAN ได้ที่:"
echo "  http://<IP-ของเซิร์ฟเวอร์>:${WEB_PORT_VALUE}"
echo ""
echo "หากเป็นการติดตั้งครั้งแรก ให้สร้างบัญชีผู้ดูแลระบบ (Admin) ด้วยคำสั่ง:"
echo "  docker compose exec web sh -c \"cd /app/backend && python -m app.cli.create_admin\""
echo "============================================================"
