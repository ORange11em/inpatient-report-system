"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthProvider";
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  Icon,
  InfoCallout,
  PageHeader,
  Skeleton,
  Toast,
} from "@/components/ui";
import {
  ApiError,
  SESSION_EXPIRED_EVENT,
  apiRequest,
  getErrorMessage,
} from "@/lib/api";
import {
  buildBackupSummaryItems,
  formatBackupTimestamp,
  parseDownloadFilename,
} from "@/lib/backup-view.mjs";
import { formatThaiNumber } from "@/lib/thai-date.mjs";
import "@/styles/backup.css";

function AdminBackupContent() {
  const { user, csrfToken } = useAuth();

  const [summary, setSummary] = useState(null);
  const [summaryState, setSummaryState] = useState("loading");
  const [summaryError, setSummaryError] = useState("");

  const [downloading, setDownloading] = useState(false);
  const [exportError, setExportError] = useState("");
  const [lastDownload, setLastDownload] = useState(null);
  const [toast, setToast] = useState(null);

  const loadSummary = useCallback(async () => {
    if (!user?.is_admin) return;
    setSummaryState("loading");
    setSummaryError("");
    try {
      const data = await apiRequest("/admin/backup/summary");
      setSummary(data);
      setSummaryState("ready");
    } catch (error) {
      setSummaryError(getErrorMessage(error, "โหลดสรุปข้อมูลในระบบไม่สำเร็จ กรุณาลองใหม่อีกครั้ง"));
      setSummaryState("error");
    }
  }, [user?.is_admin]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  async function handleDownloadBackup() {
    setExportError("");
    setDownloading(true);
    try {
      let response;
      try {
        response = await fetch("/api/v1/admin/backup/export", {
          method: "POST",
          credentials: "include",
          cache: "no-store",
          headers: csrfToken ? { "X-CSRF-Token": csrfToken } : {},
        });
      } catch {
        throw new ApiError(0, "network_connection_failed", { isProxyError: true });
      }

      if (!response.ok) {
        const contentType = response.headers.get("content-type") || "";
        const isJson = contentType.includes("application/json");
        const data = isJson ? await response.json().catch(() => null) : null;
        const detail = data && (data.code ? data : data.detail);
        const errorRefId =
          (detail && typeof detail === "object" && !Array.isArray(detail) && detail.error_ref_id) ||
          (data && data.error_ref_id) ||
          null;
        if (response.status === 401 && typeof window !== "undefined") {
          window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
        }
        throw new ApiError(response.status, detail || "backup_export_failed", {
          errorRefId,
          isProxyError: !isJson && response.status >= 500,
        });
      }

      const blob = await response.blob();
      const now = new Date();
      const filename = parseDownloadFilename(response.headers.get("content-disposition"), now);
      const objectUrl = URL.createObjectURL(blob);
      try {
        const anchor = document.createElement("a");
        anchor.href = objectUrl;
        anchor.download = filename;
        anchor.style.display = "none";
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
      } finally {
        URL.revokeObjectURL(objectUrl);
      }

      setLastDownload({ filename, downloadedAt: now });
      setToast({
        tone: "success",
        title: "ดาวน์โหลดไฟล์สำรองข้อมูลแล้ว",
        description: filename,
      });
    } catch (error) {
      setExportError(
        getErrorMessage(error, "ไม่สามารถสร้างไฟล์สำรองข้อมูลได้ กรุณาลองใหม่อีกครั้ง")
      );
    } finally {
      setDownloading(false);
    }
  }

  if (!user?.is_admin) {
    return (
      <div className="backup-page">
        <PageHeader
          title="สำรองและกู้คืนข้อมูล"
          description="ตรวจสอบจำนวนข้อมูลในระบบและดาวน์โหลดไฟล์สำรองข้อมูลสำหรับผู้ดูแลระบบ"
        />
        <Card>
          <EmptyState
            icon="lock"
            title="หน้านี้สำหรับผู้ดูแลระบบเท่านั้น"
            description="บัญชีของคุณไม่มีสิทธิ์เข้าถึงการสำรองและกู้คืนข้อมูล กรุณาติดต่อผู้ดูแลระบบหากต้องการสำรองข้อมูล"
            action={<Link className="ui-button ui-button--secondary" href="/">กลับหน้าแรก</Link>}
          />
        </Card>
      </div>
    );
  }

  const summaryItems = buildBackupSummaryItems(summary);

  return (
    <div className="backup-page">
      <PageHeader
        title="สำรองและกู้คืนข้อมูล"
        description="ตรวจสอบภาพรวมข้อมูลในระบบปัจจุบันและดาวน์โหลดไฟล์สำรองข้อมูลเพื่อเก็บรักษาอย่างปลอดภัย"
      />

      <Card
        title="ข้อมูลในระบบปัจจุบัน"
        description="สรุปจำนวนรายการล่าสุดในแต่ละหมวดข้อมูลที่จะถูกรวมไว้ในไฟล์สำรอง"
        actions={
          <Button
            variant="secondary"
            icon="refresh"
            loading={summaryState === "loading"}
            onClick={loadSummary}
          >
            รีเฟรชข้อมูลสรุป
          </Button>
        }
      >
        {summaryState === "loading" && !summary ? (
          <Skeleton lines={4} label="กำลังโหลดข้อมูลสรุปในระบบ" />
        ) : summaryState === "error" ? (
          <ErrorState
            title="โหลดข้อมูลสรุปไม่สำเร็จ"
            description={summaryError}
            onRetry={loadSummary}
            loading={summaryState === "loading"}
          />
        ) : (
          <>
            <div className="backup-meta-bar">
              <span>
                ขอบเขตการสำรองทั้งหมด{" "}
                <strong>{formatThaiNumber(summary?.total_tables ?? 0)}</strong> ตารางข้อมูล
              </span>
              <span>
                ตรวจสอบล่าสุดเมื่อ{" "}
                <strong>{formatBackupTimestamp(summary?.checked_at)}</strong>
              </span>
            </div>

            <div className="backup-summary-grid">
              {summaryItems.map(item => (
                <div key={item.key} className="backup-stat-tile">
                  <span className="backup-stat-label">{item.label}</span>
                  <span className="backup-stat-value">
                    {formatThaiNumber(item.count)}
                    <span className="backup-stat-unit">รายการ</span>
                  </span>
                </div>
              ))}
            </div>
          </>
        )}
      </Card>

      <Card
        title="ดาวน์โหลดไฟล์สำรองข้อมูล"
        description="สร้างไฟล์สำรองข้อมูลแบบบีบอัดพร้อมรหัสตรวจสอบความถูกต้องของข้อมูล"
      >
        <div className="backup-export-body">
          <p className="backup-export-desc">
            ไฟล์สำรองข้อมูลนี้ครอบคลุมข้อมูลหลักและข้อมูลรายงานทั้งหมดในระบบ
            โดยไม่รวมสถานะการเข้าสู่ระบบชั่วคราวและข้อมูลพักชั่วคราวระหว่างนำเข้า
          </p>

          <div className="backup-export-actions">
            <Button
              variant="primary"
              icon="download"
              loading={downloading}
              onClick={handleDownloadBackup}
            >
              ดาวน์โหลดไฟล์สำรองข้อมูล
            </Button>

            {lastDownload && (
              <span className="backup-last-download" role="status">
                <Icon name="check" />
                ดาวน์โหลดล่าสุดเมื่อ {formatBackupTimestamp(lastDownload.downloadedAt)}
              </span>
            )}
          </div>

          {exportError && (
            <InfoCallout tone="danger" title="ดาวน์โหลดไฟล์สำรองข้อมูลไม่สำเร็จ" role="alert">
              {exportError}
            </InfoCallout>
          )}
        </div>
      </Card>

      <InfoCallout tone="warning" title="คำแนะนำความปลอดภัยและการกู้คืนข้อมูล">
        <ul className="backup-guide-list">
          <li>
            เก็บไฟล์สำรองข้อมูลไว้ในพื้นที่จัดเก็บที่ปลอดภัยภายในหน่วยงานเท่านั้น
            <strong> ห้ามอัปโหลดไฟล์สำรองขึ้นพื้นที่สาธารณะหรือ GitHub</strong>
          </li>
          <li>
            ก่อนกู้คืนข้อมูลทุกครั้ง ให้ทดสอบตรวจสอบความถูกต้องของไฟล์ก่อน (โหมดทดสอบ ไม่แก้ไขฐานข้อมูล) ด้วยคำสั่ง:
            <div>
              <code className="backup-cmd">
                python -m app.cli.restore_backup --file &lt;ชื่อไฟล์&gt;
              </code>
            </div>
          </li>
          <li>
            เมื่อยืนยันว่าไฟล์สมบูรณ์และเตรียมฐานข้อมูลปลายทางที่ว่างเปล่าเรียบร้อยแล้ว ให้สั่งกู้คืนข้อมูลด้วยคำสั่ง:
            <div>
              <code className="backup-cmd">
                python -m app.cli.restore_backup --file &lt;ชื่อไฟล์&gt; --apply
              </code>
            </div>
          </li>
        </ul>
      </InfoCallout>

      <div className="backup-toast">
        <Toast
          open={Boolean(toast)}
          tone={toast?.tone}
          title={toast?.title}
          description={toast?.description}
          onClose={() => setToast(null)}
        />
      </div>
    </div>
  );
}

export default function AdminBackupPage() {
  return (
    <AppShell>
      <AdminBackupContent />
    </AppShell>
  );
}
