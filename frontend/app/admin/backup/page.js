"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthProvider";
import {
  Button,
  Card,
  ConfirmDialog,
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

function isAllowedBackupFile(file) {
  const name = (file?.name || "").trim().toLowerCase();
  return name.endsWith(".json.gz") || name.endsWith(".json");
}

function AdminBackupContent() {
  const { user, csrfToken } = useAuth();
  const restoreInputRef = useRef(null);

  const [summary, setSummary] = useState(null);
  const [summaryState, setSummaryState] = useState("loading");
  const [summaryError, setSummaryError] = useState("");

  const [downloading, setDownloading] = useState(false);
  const [exportError, setExportError] = useState("");
  const [lastDownload, setLastDownload] = useState(null);

  const [restoreFile, setRestoreFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [previewing, setPreviewing] = useState(false);
  const [restorePreview, setRestorePreview] = useState(null);
  const [restoreError, setRestoreError] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [restoring, setRestoring] = useState(false);
  const [restoreResult, setRestoreResult] = useState(null);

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

  function handleSelectRestoreFile(file) {
    setRestoreError("");
    setRestorePreview(null);
    setRestoreResult(null);
    if (!file) {
      setRestoreFile(null);
      return;
    }
    if (!isAllowedBackupFile(file)) {
      setRestoreFile(null);
      setRestoreError("กรุณาเลือกไฟล์สำรองนามสกุล .json.gz หรือ .json เท่านั้น");
      return;
    }
    setRestoreFile(file);
  }

  async function handlePreviewRestore() {
    if (!restoreFile) return;
    setRestoreError("");
    setRestorePreview(null);
    setRestoreResult(null);
    setPreviewing(true);
    try {
      const formData = new FormData();
      formData.append("file", restoreFile);
      const preview = await apiRequest("/admin/backup/restore/preview", {
        method: "POST",
        csrfToken,
        body: formData,
      });
      setRestorePreview(preview);
      setToast({
        tone: "success",
        title: "ตรวจสอบไฟล์สำรองผ่านแล้ว",
        description: `พบข้อมูลทั้งหมด ${formatThaiNumber(preview.total_rows)} รายการ`,
      });
    } catch (error) {
      setRestoreError(
        getErrorMessage(error, "ตรวจสอบไฟล์สำรองไม่สำเร็จ กรุณาตรวจสอบว่าไฟล์ไม่เสียหาย")
      );
    } finally {
      setPreviewing(false);
    }
  }

  async function handleConfirmRestore() {
    if (!restoreFile || !restorePreview?.checksum_sha256) return;
    setRestoreError("");
    setRestoring(true);
    try {
      const formData = new FormData();
      formData.append("file", restoreFile);
      formData.append("expected_checksum", restorePreview.checksum_sha256);
      const result = await apiRequest("/admin/backup/restore", {
        method: "POST",
        csrfToken,
        body: formData,
      });
      setConfirmOpen(false);
      setRestoreResult(result);
      setRestorePreview(null);
      setRestoreFile(null);
      if (restoreInputRef.current) restoreInputRef.current.value = "";
      setToast({
        tone: "success",
        title: "กู้คืนข้อมูลเรียบร้อยแล้ว",
        description: "กรุณาเข้าสู่ระบบใหม่อีกครั้งเพื่อเริ่มใช้งานข้อมูลที่กู้คืน",
      });
      if (result?.requires_relogin && typeof window !== "undefined") {
        window.setTimeout(() => {
          window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
        }, 1800);
      }
    } catch (error) {
      setConfirmOpen(false);
      setRestoreError(
        getErrorMessage(error, "ไม่สามารถกู้คืนข้อมูลจากไฟล์สำรองได้ ข้อมูลเดิมในระบบยังคงปลอดภัย")
      );
    } finally {
      setRestoring(false);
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
  const previewItems = restorePreview ? buildBackupSummaryItems(restorePreview) : [];

  return (
    <div className="backup-page">
      <PageHeader
        title="สำรองและกู้คืนข้อมูล"
        description="ตรวจสอบภาพรวมข้อมูลในระบบปัจจุบัน ดาวน์โหลดไฟล์สำรอง และกู้คืนข้อมูลจากไฟล์สำรองอย่างปลอดภัย"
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

      <Card
        title="กู้คืนข้อมูลจากไฟล์สำรอง (.json / .json.gz)"
        description="อัปโหลดไฟล์สำรองที่ได้จากหน้านี้เพื่อตรวจสอบความถูกต้องก่อนกู้คืนข้อมูลกลับเข้าสู่ระบบ"
      >
        <div className="backup-restore-body">
          <div
            className={`backup-file-zone${dragOver ? " backup-file-zone--active" : ""}`}
            onDragOver={event => {
              event.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={event => {
              event.preventDefault();
              setDragOver(false);
              handleSelectRestoreFile(event.dataTransfer.files?.[0] || null);
            }}
          >
            <input
              ref={restoreInputRef}
              type="file"
              accept=".json,.gz,.json.gz,application/json,application/gzip"
              className="backup-file-input"
              onChange={event => handleSelectRestoreFile(event.target.files?.[0] || null)}
            />

            <p className="backup-export-desc">
              ลากไฟล์สำรองข้อมูลมาวางที่นี่ หรือกดปุ่มเลือกไฟล์ (รองรับไฟล์นามสกุล .json.gz และ .json ขนาดไม่เกิน 50 MB)
            </p>

            {restoreFile && (
              <div className="backup-file-picked">
                <Icon name="database" />
                <strong>{restoreFile.name}</strong>
              </div>
            )}

            <div className="backup-export-actions">
              <Button
                variant="secondary"
                icon="upload"
                disabled={previewing || restoring}
                onClick={() => restoreInputRef.current?.click()}
              >
                เลือกไฟล์สำรอง (.json / .json.gz)
              </Button>
              <Button
                variant="primary"
                icon="check"
                disabled={!restoreFile || restoring}
                loading={previewing}
                onClick={handlePreviewRestore}
              >
                ตรวจสอบไฟล์สำรอง
              </Button>
            </div>
          </div>

          {restoreError && (
            <InfoCallout tone="danger" title="ไม่สามารถดำเนินการกู้คืนข้อมูลได้" role="alert">
              {restoreError}
            </InfoCallout>
          )}

          {restoreResult && (
            <InfoCallout tone="success" title="กู้คืนข้อมูลเรียบร้อยแล้ว" role="status">
              กู้คืนข้อมูลสำเร็จทั้งหมด {formatThaiNumber(restoreResult.total_rows)} รายการ จาก{" "}
              {formatThaiNumber(restoreResult.total_tables)} ตารางข้อมูล ระบบกำลังพาไปหน้าเข้าสู่ระบบใหม่
            </InfoCallout>
          )}

          {restorePreview && (
            <div className="backup-preview-box">
              <div className="backup-preview-header">
                <h3>ผลการตรวจสอบไฟล์สำรอง (ผ่านการตรวจสอบความถูกต้องแล้ว)</h3>
                <span className="ui-muted">
                  สร้างเมื่อ {formatBackupTimestamp(restorePreview.created_at)} โดย{" "}
                  <strong>{restorePreview.created_by || "ผู้ดูแลระบบ"}</strong>
                </span>
              </div>

              <div className="backup-meta-bar">
                <span>
                  จำนวนตารางในไฟล์สำรอง{" "}
                  <strong>{formatThaiNumber(restorePreview.total_tables)}</strong> ตาราง
                </span>
                <span>
                  จำนวนรายการทั้งหมด{" "}
                  <strong>{formatThaiNumber(restorePreview.total_rows)}</strong> รายการ
                </span>
              </div>

              <div className="backup-summary-grid">
                {previewItems.map(item => (
                  <div key={item.key} className="backup-stat-tile">
                    <span className="backup-stat-label">{item.label}</span>
                    <span className="backup-stat-value">
                      {formatThaiNumber(item.count)}
                      <span className="backup-stat-unit">รายการ</span>
                    </span>
                  </div>
                ))}
              </div>

              <div className="backup-preview-actions">
                <Button
                  variant="destructive"
                  icon="restore"
                  loading={restoring}
                  onClick={() => setConfirmOpen(true)}
                >
                  กู้คืนข้อมูลจากไฟล์นี้
                </Button>
                <Button
                  variant="secondary"
                  disabled={restoring}
                  onClick={() => {
                    setRestorePreview(null);
                    setRestoreFile(null);
                    if (restoreInputRef.current) restoreInputRef.current.value = "";
                  }}
                >
                  ยกเลิกไฟล์ที่เลือก
                </Button>
              </div>
            </div>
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
            ก่อนกู้คืนข้อมูลบนหน้าเว็บ แนะนำให้กดดาวน์โหลดไฟล์สำรองข้อมูลชุดปัจจุบันเก็บไว้ก่อนทุกครั้ง
          </li>
          <li>
            หากต้องการกู้คืนลงฐานข้อมูลใหม่ผ่านบรรทัดคำสั่ง สามารถตรวจสอบไฟล์ก่อนด้วยคำสั่ง:
            <div>
              <code className="backup-cmd">
                python -m app.cli.restore_backup --file &lt;ชื่อไฟล์&gt;
              </code>
            </div>
            และสั่งกู้คืนลงฐานข้อมูลเปล่าด้วยคำสั่ง:
            <div>
              <code className="backup-cmd">
                python -m app.cli.restore_backup --file &lt;ชื่อไฟล์&gt; --apply
              </code>
            </div>
          </li>
        </ul>
      </InfoCallout>

      <ConfirmDialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={handleConfirmRestore}
        destructive
        loading={restoring}
        title="ยืนยันการกู้คืนข้อมูลทั้งหมดจากไฟล์สำรอง"
        confirmLabel="ยืนยันกู้คืนข้อมูล"
        description="การดำเนินการนี้จะแทนที่ข้อมูลทั้งหมดในระบบด้วยข้อมูลจากไฟล์สำรองที่เลือก และผู้ใช้งานทุกคนจะต้องเข้าสู่ระบบใหม่อีกครั้ง"
      >
        {restorePreview && (
          <InfoCallout tone="warning" title="ตรวจสอบข้อมูลก่อนยืนยัน">
            ไฟล์สำรองที่สร้างเมื่อ {formatBackupTimestamp(restorePreview.created_at)} มีข้อมูลทั้งหมด{" "}
            <strong>{formatThaiNumber(restorePreview.total_rows)}</strong> รายการ หากเกิดข้อผิดพลาดระหว่างกู้คืน
            ระบบจะยกเลิกทั้งหมดอัตโนมัติและคงข้อมูลเดิมไว้
          </InfoCallout>
        )}
      </ConfirmDialog>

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
