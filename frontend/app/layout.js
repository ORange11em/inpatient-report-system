import "./globals.css";
import "@/styles/foundation.css";
import "@/styles/text-size.css";
import "@fontsource/sarabun/400.css";
import "@fontsource/sarabun/500.css";
import "@fontsource/sarabun/600.css";
import "@fontsource/sarabun/700.css";
import { AuthProvider } from "@/components/AuthProvider";
import { MaintenanceNotice } from "@/components/MaintenanceNotice";
import { TextSizeSync } from "@/components/TextSizeControl";
import { isMaintenanceModeEnabled } from "@/lib/maintenance.mjs";

export const metadata = {
  title: "ระบบรายงานจำนวนผู้ป่วยใน",
  description: "ระบบบันทึกและทบทวนข้อมูลรายหอผู้ป่วย"
};

export default function RootLayout({ children }) {
  const maintenance = isMaintenanceModeEnabled(process.env.NEXT_PUBLIC_MAINTENANCE_MODE);
  return (
    <html lang="th">
      {/* ส่วนขยายเบราว์เซอร์อาจเติมแอตทริบิวต์บน body ก่อน React เริ่มทำงาน */}
      <body suppressHydrationWarning>
        <TextSizeSync />
        {maintenance ? <MaintenanceNotice /> : <AuthProvider>{children}</AuthProvider>}
      </body>
    </html>
  );
}
