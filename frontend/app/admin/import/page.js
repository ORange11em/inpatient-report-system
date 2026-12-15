"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/components/AuthProvider";
import {
  Button,
  Card,
  ConfirmDialog,
  Dialog,
  EmptyState,
  ErrorState,
  Icon,
  InfoCallout,
  PageHeader,
  Select,
  Skeleton,
  StatusBadge,
  TableScroll,
  TextInput,
  Toast,
} from "@/components/ui";
import { apiRequest, getErrorMessage } from "@/lib/api";
import {
  PROGRESS_STEPS,
  ROW_STATUS_FILTER_OPTIONS,
  TABLE_FILTER_OPTIONS,
  formatElapsedSeconds,
  formatFileSize,
  formatThaiTimestamp,
  getBatchStatusMeta,
  getProgressStepState,
  getRowStatusMeta,
  groupEditableFields,
  isBatchInProgress,
} from "@/lib/import-view.mjs";
import { formatThaiNumber } from "@/lib/thai-date.mjs";
import "@/styles/import.css";

function syncBatchUrl(batchId) {
  if (typeof window === "undefined") return;
  const url = new URL(window.location.href);
  if (batchId) url.searchParams.set("batch", batchId);
  else url.searchParams.delete("batch");
  window.history.replaceState(window.history.state, "", url.pathname + url.search + url.hash);
}

function readBatchIdFromUrl() {
  if (typeof window === "undefined") return "";
  return new URLSearchParams(window.location.search).get("batch") || "";
}

function SqlImportContent() {
  const { user, csrfToken } = useAuth();
  const fileInputRef = useRef(null);
  const pollTimerRef = useRef(null);

  const [toast, setToast] = useState(null);

  // Upload state
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [uploadErrorRef, setUploadErrorRef] = useState("");

  // History batches state
  const [batches, setBatches] = useState([]);
  const [batchesState, setBatchesState] = useState("loading");
  const [batchesError, setBatchesError] = useState("");

  // Active staging batch state
  const [activeBatchId, setActiveBatchId] = useState("");
  const [activeBatch, setActiveBatch] = useState(null);
  const [liveStatus, setLiveStatus] = useState(null);
  const [rows, setRows] = useState([]);
  const [rowsState, setRowsState] = useState("empty");
  const [totalFiltered, setTotalFiltered] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  // Filters
  const [statusFilter, setStatusFilter] = useState("all");
  const [tableFilter, setTableFilter] = useState("all");
  const [searchTerm, setSearchTerm] = useState("");

  // Row selection
  const [selectedRowIds, setSelectedRowIds] = useState([]);

  // Action busy flags
  const [validating, setValidating] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [downloading, setDownloading] = useState(false);

  // Edit modal
  const [editTarget, setEditTarget] = useState(null);
  const [editValues, setEditValues] = useState({});
  const [editSaving, setEditSaving] = useState(false);
  const [editError, setEditError] = useState("");

  // Duplicate comparison modal
  const [compareOpen, setCompareOpen] = useState(false);
  const [compareLoading, setCompareLoading] = useState(false);
  const [compareError, setCompareError] = useState("");
  const [compareData, setCompareData] = useState(null);
  const [compareRow, setCompareRow] = useState(null);

  // Confirm dialogs
  const [commitDialogOpen, setCommitDialogOpen] = useState(false);
  const [cancelDialogOpen, setCancelDialogOpen] = useState(false);

  const selectBatch = useCallback(batchId => {
    setActiveBatchId(batchId);
    syncBatchUrl(batchId);
  }, []);

  const loadBatches = useCallback(async ({ autoSelectFirst = false } = {}) => {
    if (!user?.is_admin) return;
    setBatchesState("loading");
    setBatchesError("");
    try {
      const items = await apiRequest("/admin/import/batches");
      setBatches(items);
      setBatchesState(items.length ? "ready" : "empty");
      if (autoSelectFirst && items.length > 0) {
        const urlBatchId = readBatchIdFromUrl();
        const urlMatch = urlBatchId && items.find(item => item.id === urlBatchId);
        const runningMatch = items.find(item => isBatchInProgress(item.status));
        const chosen = urlMatch || runningMatch || items[0];
        if (chosen) {
          setActiveBatchId(prev => prev || chosen.id);
          setActiveBatch(prev => prev || chosen);
          syncBatchUrl(chosen.id);
        }
      }
    } catch (error) {
      setBatchesError(getErrorMessage(error, "โหลดประวัติการนำเข้าไม่สำเร็จ"));
      setBatchesState("error");
    }
  }, [user?.is_admin]);

  const loadBatchRows = useCallback(async (batchId, opts = {}) => {
    if (!user?.is_admin || !batchId) {
      setActiveBatch(null);
      setRows([]);
      setRowsState("empty");
      return;
    }
    const targetStatus = opts.status ?? statusFilter;
    const targetTable = opts.table ?? tableFilter;
    const targetSearch = opts.search ?? searchTerm;
    const targetPage = opts.page ?? page;

    setRowsState("loading");
    try {
      const params = new URLSearchParams({
        status: targetStatus,
        page: String(targetPage),
        page_size: "25",
      });
      if (targetTable && targetTable !== "all") params.set("source_table", targetTable);
      if (targetSearch.trim()) params.set("search", targetSearch.trim());

      const data = await apiRequest(`/admin/import/batches/${batchId}/rows?${params.toString()}`);
      setActiveBatch(data.batch);
      setRows(data.items);
      setTotalFiltered(data.total_filtered);
      setPage(data.page);
      setTotalPages(data.total_pages);
      setSelectedRowIds([]);
      setRowsState(data.items.length ? "ready" : "empty");
    } catch {
      setRowsState("error");
    }
  }, [user?.is_admin, statusFilter, tableFilter, searchTerm, page]);

  useEffect(() => {
    loadBatches({ autoSelectFirst: true });
  }, [loadBatches]);

  // Poll real backend progress whenever the active batch is queued or processing
  const batchProcessing = isBatchInProgress(activeBatch?.status);

  useEffect(() => {
    if (!user?.is_admin || !activeBatchId) return;
    if (batchProcessing) return;
    loadBatchRows(activeBatchId);
  }, [user?.is_admin, activeBatchId, batchProcessing, loadBatchRows]);

  useEffect(() => {
    if (pollTimerRef.current) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    if (!user?.is_admin || !activeBatchId || !batchProcessing) return;

    let cancelled = false;
    async function pollStatus() {
      try {
        const statusPayload = await apiRequest(`/admin/import/batches/${activeBatchId}/status`);
        if (cancelled) return;
        setLiveStatus(statusPayload);
        setActiveBatch(prev => (prev && prev.id === activeBatchId ? { ...prev, ...statusPayload } : prev));

        if (!isBatchInProgress(statusPayload.status)) {
          await loadBatches();
          if (statusPayload.status === "failed") {
            setToast({
              tone: "danger",
              title: "ประมวลผลไฟล์ .sql ไม่สำเร็จ",
              description: statusPayload.error_ref_id
                ? `${statusPayload.error_message || "เกิดข้อผิดพลาด"} (รหัสอ้างอิง: ${statusPayload.error_ref_id})`
                : statusPayload.error_message || "เกิดข้อผิดพลาดระหว่างประมวลผลไฟล์",
            });
          } else {
            await loadBatchRows(activeBatchId, { status: "all", table: "all", search: "", page: 1 });
            setToast({
              tone: "success",
              title: "ประมวลผลและตรวจสอบข้อมูลสำเร็จ",
              description: `พบทั้งหมด ${formatThaiNumber(statusPayload.total_rows)} รายการ (ถูกต้อง ${formatThaiNumber(statusPayload.valid_rows)} / ผิดพลาด ${formatThaiNumber(statusPayload.error_rows)} / ซ้ำ ${formatThaiNumber(statusPayload.duplicate_rows)})`,
            });
          }
          return;
        }
      } catch {
        // Keep polling on transient read hiccup
      }
      if (!cancelled) {
        pollTimerRef.current = setTimeout(pollStatus, 650);
      }
    }

    pollStatus();
    return () => {
      cancelled = true;
      if (pollTimerRef.current) {
        clearTimeout(pollTimerRef.current);
        pollTimerRef.current = null;
      }
    };
  }, [user?.is_admin, activeBatchId, batchProcessing, loadBatches, loadBatchRows]);

  const selectableRows = useMemo(
    () => rows.filter(row => row.status !== "imported"),
    [rows]
  );

  const selectedSkippedIds = useMemo(
    () => selectedRowIds.filter(id => rows.some(row => row.id === id && row.status === "skipped")),
    [selectedRowIds, rows]
  );

  const selectedSkippableIds = useMemo(
    () => selectedRowIds.filter(id => rows.some(row => row.id === id && row.status !== "skipped" && row.status !== "imported")),
    [selectedRowIds, rows]
  );

  const allSelectableChecked =
    selectableRows.length > 0 && selectableRows.every(row => selectedRowIds.includes(row.id));

  function handleSelectFile(file) {
    setUploadError("");
    setUploadErrorRef("");
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith(".sql")) {
      setSelectedFile(null);
      setUploadError("กรุณาเลือกไฟล์นามสกุล .sql เท่านั้น");
      return;
    }
    if (file.size === 0) {
      setSelectedFile(null);
      setUploadError("ไฟล์ .sql ว่างเปล่า ไม่มีข้อมูลสำหรับนำเข้า");
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setSelectedFile(null);
      setUploadError("ไฟล์ .sql มีขนาดใหญ่เกินขีดจำกัด 25 MB");
      return;
    }
    setSelectedFile(file);
  }

  async function handleUploadSubmit(event) {
    event.preventDefault();
    setUploadError("");
    setUploadErrorRef("");
    if (!selectedFile) {
      setUploadError("กรุณาเลือกไฟล์ .sql ก่อนอัปโหลด");
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      const created = await apiRequest("/admin/import/upload", {
        method: "POST",
        csrfToken,
        body: formData,
      });
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      setStatusFilter("all");
      setTableFilter("all");
      setSearchTerm("");
      setPage(1);
      setRows([]);
      setLiveStatus({
        ...created,
        elapsed_seconds: 0,
      });
      setActiveBatch(created);
      selectBatch(created.id);
      await loadBatches();
      if (!isBatchInProgress(created.status)) {
        await loadBatchRows(created.id, { status: "all", table: "all", search: "", page: 1 });
      }
    } catch (error) {
      setUploadError(getErrorMessage(error, "อัปโหลดไฟล์ .sql ไม่สำเร็จ กรุณาตรวจสอบรูปแบบไฟล์"));
      setUploadErrorRef(error?.errorRefId || "");
    } finally {
      setUploading(false);
    }
  }

  async function handleValidateBatch() {
    if (!activeBatchId || validating) return;
    setValidating(true);
    try {
      const updated = await apiRequest(`/admin/import/batches/${activeBatchId}/validate`, {
        method: "POST",
        csrfToken,
      });
      setActiveBatch(updated);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      setToast({
        tone: "success",
        title: "ตรวจสอบข้อมูลเรียบร้อยแล้ว",
        description: `ถูกต้อง ${formatThaiNumber(updated.valid_rows)} / ผิดพลาด ${formatThaiNumber(updated.error_rows)} / ซ้ำ ${formatThaiNumber(updated.duplicate_rows)} รายการ`,
      });
    } catch (error) {
      setToast({
        tone: "danger",
        title: "ตรวจสอบข้อมูลไม่สำเร็จ",
        description: getErrorMessage(error),
      });
    } finally {
      setValidating(false);
    }
  }

  function toggleRowSelection(rowId) {
    setSelectedRowIds(prev => (prev.includes(rowId) ? prev.filter(id => id !== rowId) : [...prev, rowId]));
  }

  function toggleSelectAll() {
    if (allSelectableChecked) {
      setSelectedRowIds([]);
    } else {
      setSelectedRowIds(selectableRows.map(row => row.id));
    }
  }

  async function handleSkipRows(rowIds) {
    if (!activeBatchId || !rowIds.length || actionBusy) return;
    setActionBusy(true);
    try {
      const result = await apiRequest(`/admin/import/batches/${activeBatchId}/rows/skip`, {
        method: "POST",
        csrfToken,
        body: { row_ids: rowIds },
      });
      setActiveBatch(result.batch);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      setToast({
        tone: "success",
        title: "ข้ามรายการที่เลือกแล้ว",
        description: `ข้ามข้อมูลจำนวน ${formatThaiNumber(result.affected_rows)} รายการ`,
      });
    } catch (error) {
      setToast({ tone: "danger", title: "ข้ามรายการไม่สำเร็จ", description: getErrorMessage(error) });
    } finally {
      setActionBusy(false);
    }
  }

  async function handleSkipAllErrors() {
    if (!activeBatchId || actionBusy) return;
    setActionBusy(true);
    try {
      const result = await apiRequest(`/admin/import/batches/${activeBatchId}/rows/skip-errors`, {
        method: "POST",
        csrfToken,
      });
      setActiveBatch(result.batch);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      setToast({
        tone: "success",
        title: "ข้ามข้อมูลผิดพลาดทั้งหมดแล้ว",
        description: `ข้ามรายการผิดพลาดจำนวน ${formatThaiNumber(result.affected_rows)} รายการ`,
      });
    } catch (error) {
      setToast({ tone: "danger", title: "ข้ามข้อมูลผิดพลาดไม่สำเร็จ", description: getErrorMessage(error) });
    } finally {
      setActionBusy(false);
    }
  }

  async function handleRestoreRows({ rowIds = null, restoreAll = false } = {}) {
    if (!activeBatchId || actionBusy) return;
    setActionBusy(true);
    try {
      const result = await apiRequest(`/admin/import/batches/${activeBatchId}/rows/restore`, {
        method: "POST",
        csrfToken,
        body: restoreAll ? { restore_all: true } : { row_ids: rowIds, restore_all: false },
      });
      setActiveBatch(result.batch);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      setToast({
        tone: "success",
        title: "คืนค่ารายการที่ข้ามแล้ว",
        description: `คืนค่าและตรวจสอบใหม่จำนวน ${formatThaiNumber(result.affected_rows)} รายการ`,
      });
    } catch (error) {
      setToast({ tone: "danger", title: "คืนค่ารายการไม่สำเร็จ", description: getErrorMessage(error) });
    } finally {
      setActionBusy(false);
    }
  }

  function openEditDialog(row) {
    setEditTarget(row);
    const initial = {};
    for (const meta of row.editable_fields || []) {
      const raw = row.edited_data?.[meta.field];
      initial[meta.field] = raw === null || raw === undefined ? "" : String(raw);
    }
    setEditValues(initial);
    setEditError("");
  }

  async function submitEditRow(event) {
    event.preventDefault();
    if (!editTarget || !activeBatchId || editSaving) return;
    setEditSaving(true);
    setEditError("");
    try {
      const result = await apiRequest(`/admin/import/batches/${activeBatchId}/rows/${editTarget.id}`, {
        method: "PATCH",
        csrfToken,
        body: { edited_data: editValues },
      });
      setActiveBatch(result.batch);
      setEditTarget(null);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      const statusMeta = getRowStatusMeta(result.row.status);
      setToast({
        tone: result.row.status === "valid" ? "success" : "warning",
        title: "บันทึกการแก้ไขข้อมูลแล้ว",
        description: `แถวที่ ${result.row.row_index} เปลี่ยนสถานะเป็น "${statusMeta.label}"`,
      });
    } catch (error) {
      setEditError(getErrorMessage(error, "บันทึกการแก้ไขไม่สำเร็จ"));
    } finally {
      setEditSaving(false);
    }
  }

  async function openCompareDialog(row) {
    if (!activeBatchId) return;
    setCompareRow(row);
    setCompareOpen(true);
    setCompareLoading(true);
    setCompareError("");
    setCompareData(null);
    try {
      const data = await apiRequest(`/admin/import/batches/${activeBatchId}/rows/${row.id}/compare`);
      setCompareData(data);
    } catch (error) {
      setCompareError(getErrorMessage(error, "โหลดข้อมูลเปรียบเทียบไม่สำเร็จ"));
    } finally {
      setCompareLoading(false);
    }
  }

  async function handleCommitValidRows() {
    if (!activeBatchId || actionBusy) return;
    setActionBusy(true);
    try {
      const result = await apiRequest(`/admin/import/batches/${activeBatchId}/commit`, {
        method: "POST",
        csrfToken,
      });
      setActiveBatch(result.batch);
      setCommitDialogOpen(false);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      setToast({
        tone: "success",
        title: "นำเข้าข้อมูลที่ถูกต้องสำเร็จ",
        description: `นำเข้าข้อมูลเข้าสู่ฐานข้อมูลจริงแล้ว ${formatThaiNumber(result.imported_count)} รายการ`,
      });
    } catch (error) {
      setCommitDialogOpen(false);
      setToast({ tone: "danger", title: "นำเข้าข้อมูลไม่สำเร็จ", description: getErrorMessage(error) });
    } finally {
      setActionBusy(false);
    }
  }

  async function handleCancelBatch() {
    if (!activeBatchId || actionBusy) return;
    setActionBusy(true);
    try {
      const updated = await apiRequest(`/admin/import/batches/${activeBatchId}/cancel`, {
        method: "POST",
        csrfToken,
      });
      setActiveBatch(updated);
      setCancelDialogOpen(false);
      await loadBatches();
      await loadBatchRows(activeBatchId);
      setToast({
        tone: "success",
        title: "ยกเลิกการนำเข้าทั้งหมดแล้ว",
        description: `ล้างข้อมูลพักของไฟล์ ${updated.filename} เรียบร้อยโดยไม่กระทบฐานข้อมูลจริง`,
      });
    } catch (error) {
      setCancelDialogOpen(false);
      setToast({ tone: "danger", title: "ยกเลิกการนำเข้าไม่สำเร็จ", description: getErrorMessage(error) });
    } finally {
      setActionBusy(false);
    }
  }

  async function handleDownloadErrorReport(targetBatchId = activeBatchId) {
    if (!targetBatchId || downloading) return;
    setDownloading(true);
    try {
      const response = await fetch(`/api/v1/admin/import/batches/${targetBatchId}/errors/download`, {
        method: "GET",
        credentials: "include",
        cache: "no-store",
      });
      if (!response.ok) {
        let message = "ดาวน์โหลดรายงานข้อผิดพลาดไม่สำเร็จ";
        try {
          const errJson = await response.json();
          if (errJson?.detail?.message) message = errJson.detail.message;
          if (errJson?.detail?.error_ref_id) message += ` (รหัสอ้างอิง: ${errJson.detail.error_ref_id})`;
        } catch {
          // Non-JSON response
        }
        throw new Error(message);
      }
      const blob = await response.blob();
      const disposition = response.headers.get("content-disposition") || "";
      const match = disposition.match(/filename="([^"]+)"/);
      const filename = match ? match[1] : `import-error-report-${String(targetBatchId).slice(0, 8)}.csv`;

      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);

      setToast({
        tone: "success",
        title: "ดาวน์โหลดรายงานข้อผิดพลาดแล้ว",
        description: `บันทึกไฟล์ ${filename} เรียบร้อยแล้ว`,
      });
    } catch (error) {
      setToast({
        tone: "danger",
        title: "ดาวน์โหลดรายงานข้อผิดพลาดไม่สำเร็จ",
        description: error?.message || "กรุณาลองใหม่อีกครั้ง",
      });
    } finally {
      setDownloading(false);
    }
  }

  if (!user?.is_admin) {
    return (
      <div className="import-page">
        <PageHeader
          title="นำเข้าข้อมูลระบบเก่า"
          description="อัปโหลดไฟล์ .sql เข้าตารางพักข้อมูล (Staging) เพื่อตรวจสอบ แก้ไข และยืนยันนำเข้าอย่างปลอดภัย"
        />
        <Card>
          <EmptyState
            icon="lock"
            title="หน้านี้สำหรับผู้ดูแลระบบเท่านั้น"
            description="บัญชีของคุณไม่มีสิทธิ์นำเข้าข้อมูลระบบเก่า กรุณาติดต่อผู้ดูแลระบบ (System Admin)"
            action={<Link className="ui-button ui-button--secondary" href="/">กลับหน้าแรก</Link>}
          />
        </Card>
      </div>
    );
  }

  const isCancelled = activeBatch?.status === "cancelled";
  const isFailed = activeBatch?.status === "failed";
  const isBusyProcessing = isBatchInProgress(activeBatch?.status);
  const progressInfo = (liveStatus && liveStatus.id === activeBatch?.id) ? liveStatus : activeBatch;
  const elapsedSeconds = (() => {
    if (progressInfo && typeof progressInfo.elapsed_seconds === "number") return progressInfo.elapsed_seconds;
    if (activeBatch?.processing_started_at && activeBatch?.processing_finished_at) {
      return Math.max(0, (new Date(activeBatch.processing_finished_at) - new Date(activeBatch.processing_started_at)) / 1000);
    }
    return 0;
  })();

  const tableSummaryList = activeBatch?.table_summary ? Object.values(activeBatch.table_summary) : [];
  const fileWarnings = activeBatch?.ignored_tables?.file_warnings || [];
  const editGroups = editTarget ? groupEditableFields(editTarget.source_table, editTarget.editable_fields) : [];

  return (
    <div className="import-page">
      <PageHeader
        title="นำเข้าข้อมูลระบบเก่า"
        description="อัปโหลดไฟล์ .sql เข้าตารางพักข้อมูล (Staging Database) เพื่อตรวจสอบความถูกต้อง แก้ไขข้อผิดพลาด เปรียบเทียบข้อมูลซ้ำ และนำเข้าเฉพาะข้อมูลที่ถูกต้อง"
      />

      {/* 1. อัปโหลดไฟล์ .sql */}
      <Card
        title="1. อัปโหลดไฟล์ .sql จากระบบเก่า"
        description="ระบบอ่านเฉพาะคำสั่ง INSERT ของตารางผู้ป่วยในเข้าตารางพักข้อมูล (Staging) แบบเบื้องหลังโดยไม่รัน SQL Dump กับฐานข้อมูลจริงโดยตรง และข้ามตารางรหัสผ่านอัตโนมัติ"
      >
        <form className="import-upload-form" onSubmit={handleUploadSubmit}>
          <div
            className={`import-dropzone ${dragOver ? "is-dragover" : ""}`}
            onDragOver={event => { event.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={event => {
              event.preventDefault();
              setDragOver(false);
              const dropped = event.dataTransfer?.files?.[0];
              if (dropped && !uploading && !isBusyProcessing) handleSelectFile(dropped);
            }}
          >
            <div className="import-dropzone-meta">
              <strong>ลากไฟล์ .sql มาวางที่นี่ หรือกดปุ่มเลือกไฟล์</strong>
              <span className="ui-muted">
                สูงสุด 25 MB และ 50,000 แถว · รองรับ UTF-8 หรือ TIS-620/Windows-874
              </span>
              <span className="ui-muted">
                ตารางที่รองรับ ได้แก่ data_all, data_split_patient, pressure, readmit, tb_news และ data_confirm
              </span>
            </div>

            {selectedFile && (
              <div className="import-file-pill" role="status">
                <strong>ไฟล์ที่เลือก:</strong>
                <span>{selectedFile.name}</span>
                <span className="ui-muted">({formatFileSize(selectedFile.size)})</span>
                <Button
                  variant="ghost"
                  icon="close"
                  disabled={uploading}
                  onClick={() => {
                    setSelectedFile(null);
                    if (fileInputRef.current) fileInputRef.current.value = "";
                  }}
                >
                  ล้างไฟล์
                </Button>
              </div>
            )}

            <div className="import-action-group">
              <input
                ref={fileInputRef}
                id="sql-import-file-input"
                type="file"
                accept=".sql"
                hidden
                disabled={uploading || isBusyProcessing}
                onChange={event => {
                  const file = event.target.files?.[0];
                  if (file) handleSelectFile(file);
                  event.target.value = "";
                }}
              />
              <Button
                type="button"
                variant="secondary"
                disabled={uploading || isBusyProcessing}
                onClick={() => fileInputRef.current?.click()}
              >
                {selectedFile ? "เปลี่ยนไฟล์" : "เลือกไฟล์ .sql"}
              </Button>
              <Button
                type="submit"
                icon="upload"
                loading={uploading}
                disabled={!selectedFile || uploading || isBusyProcessing}
              >
                อัปโหลดไฟล์ .sql
              </Button>
            </div>
          </div>

          {uploadError && (
            <InfoCallout tone="danger" title="อัปโหลดไฟล์ไม่สำเร็จ" role="alert">
              <div>{uploadError}</div>
              {uploadErrorRef && <code className="import-ref-code">Error Reference ID: {uploadErrorRef}</code>}
            </InfoCallout>
          )}
        </form>
      </Card>

      {/* Progress Bar จริงจาก Backend (แสดงขณะประมวลผล หรือเมื่อเพิ่งเสร็จ/ล้มเหลว) */}
      {activeBatch && (isBusyProcessing || isFailed || (progressInfo && progressInfo.progress_stage === "completed" && activeBatch.processing_started_at)) && (
        <Card
          title="ความคืบหน้าการประมวลผลไฟล์ SQL (Real-Time Progress)"
          description={`ไฟล์: ${activeBatch.filename} · ${progressInfo?.progress_message || activeBatch.progress_stage_label || ""}`}
          actions={
            <StatusBadge
              status={getBatchStatusMeta(activeBatch.status).badgeStatus}
              label={getBatchStatusMeta(activeBatch.status).label}
            />
          }
        >
          <div className="import-progress-box" data-testid="import-progress-box">
            <div className="import-progress-header">
              <strong>{progressInfo?.progress_message || progressInfo?.progress_stage_label || "กำลังประมวลผล..."}</strong>
              <span className="import-progress-percent" data-testid="import-progress-percent">
                {formatThaiNumber(progressInfo?.progress_percent ?? activeBatch.progress_percent ?? 0)}%
              </span>
            </div>

            <div
              className="import-progress-track"
              role="progressbar"
              aria-label="ความคืบหน้าการประมวลผลไฟล์ SQL"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progressInfo?.progress_percent ?? activeBatch.progress_percent ?? 0}
            >
              <div
                className={`import-progress-fill ${isFailed ? "is-failed" : ""}`}
                style={{ width: `${Math.max(2, Math.min(100, progressInfo?.progress_percent ?? activeBatch.progress_percent ?? 0))}%` }}
              />
            </div>

            <div className="import-progress-metrics">
              <div className="import-progress-metric">
                <span>ประมวลผลแล้ว / ทั้งหมด</span>
                <strong>
                  {formatThaiNumber(progressInfo?.processed_rows ?? activeBatch.processed_rows ?? 0)} / {formatThaiNumber(progressInfo?.total_rows ?? activeBatch.total_rows ?? 0)}
                </strong>
              </div>
              <div className="import-progress-metric">
                <span>ข้อมูลถูกต้อง</span>
                <strong>{formatThaiNumber(progressInfo?.valid_rows ?? activeBatch.valid_rows ?? 0)}</strong>
              </div>
              <div className="import-progress-metric">
                <span>ข้อมูลผิดพลาด</span>
                <strong>{formatThaiNumber(progressInfo?.error_rows ?? activeBatch.error_rows ?? 0)}</strong>
              </div>
              <div className="import-progress-metric">
                <span>ข้อมูลซ้ำ</span>
                <strong>{formatThaiNumber(progressInfo?.duplicate_rows ?? activeBatch.duplicate_rows ?? 0)}</strong>
              </div>
              <div className="import-progress-metric">
                <span>เวลาที่ใช้</span>
                <strong>{formatElapsedSeconds(elapsedSeconds)}</strong>
              </div>
            </div>

            <ol className="import-stage-list" aria-label="ขั้นตอนการประมวลผลจริง">
              {PROGRESS_STEPS.map(step => {
                const state = getProgressStepState(
                  step.key,
                  progressInfo?.progress_stage || activeBatch.progress_stage,
                  activeBatch.status
                );
                return (
                  <li key={step.key} className={`import-stage-item is-${state}`}>
                    <Icon name={state === "done" ? "check" : state === "failed" ? "error" : state === "active" ? "refresh" : "clock"} />
                    <span>{step.label}</span>
                  </li>
                );
              })}
            </ol>

            {isFailed && (
              <InfoCallout tone="danger" title="การประมวลผลไฟล์ไม่สำเร็จ" role="alert">
                <div>{activeBatch.error_message || "เกิดข้อผิดพลาดระหว่างประมวลผลไฟล์ .sql"}</div>
                {activeBatch.error_ref_id && (
                  <code className="import-ref-code">Error Reference ID: {activeBatch.error_ref_id}</code>
                )}
              </InfoCallout>
            )}
          </div>
        </Card>
      )}

      {/* 2. สรุปจำนวนข้อมูล & ปุ่มจัดการ Staging Batch */}
      {activeBatch && !isBusyProcessing && !isFailed && (
        <Card
          title="2. สรุปจำนวนข้อมูลและตรวจสอบความถูกต้อง"
          description={`ชุดข้อมูลที่กำลังตรวจสอบ: ${activeBatch.filename}`}
          actions={
            <StatusBadge
              status={getBatchStatusMeta(activeBatch.status).badgeStatus}
              label={getBatchStatusMeta(activeBatch.status).label}
            />
          }
        >
          <div className="import-upload-form">
            <div className="import-batch-meta">
              <span>ขนาดไฟล์: {formatFileSize(activeBatch.file_size_bytes)}</span>
              <span>อัปโหลดเมื่อ: {formatThaiTimestamp(activeBatch.created_at)}</span>
              {activeBatch.validated_at && (
                <span>ตรวจสอบล่าสุด: {formatThaiTimestamp(activeBatch.validated_at)}</span>
              )}
              {activeBatch.created_by_name && <span>ผู้ดำเนินการ: {activeBatch.created_by_name}</span>}
            </div>

            {fileWarnings.length > 0 && (
              <InfoCallout tone="info" title="บันทึกความปลอดภัยจากการอ่านไฟล์ SQL">
                <ul className="import-issue-list">
                  {fileWarnings.map((msg, idx) => <li key={idx}>{msg}</li>)}
                </ul>
              </InfoCallout>
            )}

            {isCancelled && (
              <InfoCallout tone="warning" title="ชุดข้อมูลนี้ถูกยกเลิกแล้ว">
                ข้อมูลพัก (Staging) ถูกล้างออกทั้งหมดแล้ว และไม่มีการเขียนข้อมูลเข้าสู่ระบบจริง หากต้องการนำเข้าใหม่กรุณาอัปโหลดไฟล์ .sql ใหม่อีกครั้ง
              </InfoCallout>
            )}

            {/* สรุปจำนวน 6 การ์ด (คลิกกรองสถานะได้) */}
            <div className="import-summary-grid" role="group" aria-label="สรุปจำนวนข้อมูลตามสถานะ">
              <button
                type="button"
                className={`import-stat-card ${statusFilter === "all" ? "is-selected" : ""}`}
                onClick={() => { setStatusFilter("all"); setPage(1); }}
              >
                <span>ข้อมูลทั้งหมด</span>
                <strong>{formatThaiNumber(activeBatch.total_rows)}</strong>
              </button>
              <button
                type="button"
                className={`import-stat-card import-stat-card--valid ${statusFilter === "valid" ? "is-selected" : ""}`}
                onClick={() => { setStatusFilter("valid"); setPage(1); }}
              >
                <span>ถูกต้องพร้อมนำเข้า</span>
                <strong>{formatThaiNumber(activeBatch.valid_rows)}</strong>
              </button>
              <button
                type="button"
                className={`import-stat-card import-stat-card--error ${statusFilter === "error" ? "is-selected" : ""}`}
                onClick={() => { setStatusFilter("error"); setPage(1); }}
              >
                <span>ข้อมูลผิดพลาด</span>
                <strong>{formatThaiNumber(activeBatch.error_rows)}</strong>
              </button>
              <button
                type="button"
                className={`import-stat-card import-stat-card--duplicate ${statusFilter === "duplicate" ? "is-selected" : ""}`}
                onClick={() => { setStatusFilter("duplicate"); setPage(1); }}
              >
                <span>ข้อมูลซ้ำ</span>
                <strong>{formatThaiNumber(activeBatch.duplicate_rows)}</strong>
              </button>
              <button
                type="button"
                className={`import-stat-card import-stat-card--skipped ${statusFilter === "skipped" ? "is-selected" : ""}`}
                onClick={() => { setStatusFilter("skipped"); setPage(1); }}
              >
                <span>ข้ามแล้ว</span>
                <strong>{formatThaiNumber(activeBatch.skipped_rows)}</strong>
              </button>
              <button
                type="button"
                className={`import-stat-card import-stat-card--imported ${statusFilter === "imported" ? "is-selected" : ""}`}
                onClick={() => { setStatusFilter("imported"); setPage(1); }}
              >
                <span>นำเข้าแล้ว</span>
                <strong>{formatThaiNumber(activeBatch.imported_rows)}</strong>
              </button>
            </div>

            {tableSummaryList.length > 0 && (
              <div className="import-table-summary" aria-label="สรุปจำนวนข้อมูลแยกตามตาราง">
                {tableSummaryList.map(item => (
                  <span className="import-table-chip" key={item.table}>
                    <strong>{item.table}</strong>
                    <span>ทั้งหมด {formatThaiNumber(item.total)}</span>
                    <span>· ถูกต้อง {formatThaiNumber(item.valid)}</span>
                    <span>· ผิดพลาด {formatThaiNumber(item.error)}</span>
                    <span>· ซ้ำ {formatThaiNumber(item.duplicate)}</span>
                  </span>
                ))}
              </div>
            )}

            {/* แถบปุ่มดำเนินการทั้งหมด */}
            <div className="import-action-bar">
              <div className="import-action-group">
                <Button
                  variant="secondary"
                  icon="refresh"
                  loading={validating}
                  disabled={isCancelled || actionBusy}
                  onClick={handleValidateBatch}
                >
                  ตรวจสอบข้อมูล
                </Button>
                <Button
                  variant="secondary"
                  icon="skip"
                  disabled={isCancelled || actionBusy || selectedSkippableIds.length === 0}
                  onClick={() => handleSkipRows(selectedSkippableIds)}
                >
                  ข้ามรายการที่เลือก ({formatThaiNumber(selectedSkippableIds.length)})
                </Button>
                <Button
                  variant="secondary"
                  icon="warning"
                  disabled={isCancelled || actionBusy || activeBatch.error_rows === 0}
                  onClick={handleSkipAllErrors}
                >
                  ข้ามข้อมูลผิดพลาดทั้งหมด ({formatThaiNumber(activeBatch.error_rows)})
                </Button>
                <Button
                  variant="secondary"
                  icon="restore"
                  disabled={isCancelled || actionBusy || activeBatch.skipped_rows === 0}
                  onClick={() =>
                    handleRestoreRows(
                      selectedSkippedIds.length > 0
                        ? { rowIds: selectedSkippedIds, restoreAll: false }
                        : { restoreAll: true }
                    )
                  }
                >
                  {selectedSkippedIds.length > 0
                    ? `คืนค่ารายการที่ข้าม (${formatThaiNumber(selectedSkippedIds.length)})`
                    : `คืนค่ารายการที่ข้าม (${formatThaiNumber(activeBatch.skipped_rows)})`}
                </Button>
                <Button
                  variant="secondary"
                  icon="download"
                  loading={downloading}
                  disabled={downloading || (activeBatch.error_rows + activeBatch.duplicate_rows + activeBatch.skipped_rows === 0)}
                  onClick={() => handleDownloadErrorReport(activeBatch.id)}
                >
                  ดาวน์โหลดรายงานข้อผิดพลาด
                </Button>
              </div>

              <div className="import-action-group">
                <Button
                  variant="destructive"
                  icon="close"
                  disabled={isCancelled || actionBusy || activeBatch.imported_rows > 0}
                  onClick={() => setCancelDialogOpen(true)}
                >
                  ยกเลิกการนำเข้าทั้งหมด
                </Button>
                <Button
                  variant="primary"
                  icon="check"
                  disabled={isCancelled || actionBusy || activeBatch.valid_rows === 0}
                  onClick={() => setCommitDialogOpen(true)}
                >
                  นำเข้าเฉพาะข้อมูลที่ถูกต้อง ({formatThaiNumber(activeBatch.valid_rows)})
                </Button>
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* 3. รายการข้อมูลในตารางพักข้อมูล (Staging Rows) */}
      {activeBatch && !isCancelled && !isBusyProcessing && !isFailed && (
        <Card
          title="3. รายการข้อมูลในตารางพักข้อมูล (Staging)"
          description={`แสดง ${formatThaiNumber(rows.length)} จาก ${formatThaiNumber(totalFiltered)} รายการที่ตรงกับตัวกรอง`}
        >
          <div className="import-filters">
            <Select
              label="กรองตามสถานะ"
              value={statusFilter}
              onChange={event => { setStatusFilter(event.target.value); setPage(1); }}
              options={ROW_STATUS_FILTER_OPTIONS}
            />
            <Select
              label="กรองตามตาราง"
              value={tableFilter}
              onChange={event => { setTableFilter(event.target.value); setPage(1); }}
              options={TABLE_FILTER_OPTIONS}
            />
            <TextInput
              label="ค้นหาคีย์ข้อมูล"
              placeholder="เช่น หอ 10, 2025-10-01, data_all"
              value={searchTerm}
              onChange={event => { setSearchTerm(event.target.value); setPage(1); }}
            />
          </div>

          {rowsState === "loading" && <Skeleton lines={6} label="กำลังโหลดรายการข้อมูล Staging" />}
          {rowsState === "error" && <ErrorState onRetry={() => loadBatchRows(activeBatchId)} />}
          {rowsState === "empty" && (
            <EmptyState
              title="ไม่พบรายการตามตัวกรองที่เลือก"
              description="ลองเปลี่ยนตัวกรองสถานะ ตาราง หรือคำค้นหา เพื่อดูข้อมูลส่วนอื่นในชุดนี้"
              action={
                (statusFilter !== "all" || tableFilter !== "all" || searchTerm) && (
                  <Button
                    variant="secondary"
                    onClick={() => { setStatusFilter("all"); setTableFilter("all"); setSearchTerm(""); setPage(1); }}
                  >
                    ล้างตัวกรอง
                  </Button>
                )
              }
            />
          )}

          {rowsState === "ready" && (
            <>
              <TableScroll label="ตารางตรวจสอบข้อมูล Staging">
                <table className="import-staging-table">
                  <thead>
                    <tr>
                      <th scope="col">
                        <input
                          type="checkbox"
                          aria-label="เลือกทุกรายการในหน้านี้"
                          checked={allSelectableChecked}
                          disabled={selectableRows.length === 0}
                          onChange={toggleSelectAll}
                        />
                      </th>
                      <th scope="col">แถวที่</th>
                      <th scope="col">ตาราง</th>
                      <th scope="col">คีย์ข้อมูล</th>
                      <th scope="col">สถานะ</th>
                      <th scope="col">รายละเอียดข้อผิดพลาด / ข้อมูลซ้ำ</th>
                      <th scope="col">จัดการ</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map(row => {
                      const rowMeta = getRowStatusMeta(row.status);
                      const checked = selectedRowIds.includes(row.id);
                      const rowClass =
                        row.status === "error"
                          ? "is-error-row"
                          : row.status === "duplicate"
                            ? "is-duplicate-row"
                            : row.status === "skipped"
                              ? "is-skipped-row"
                              : "";
                      return (
                        <tr key={row.id} className={rowClass} data-row-index={row.row_index} data-row-status={row.status}>
                          <td>
                            <input
                              type="checkbox"
                              aria-label={`เลือกแถวที่ ${row.row_index}`}
                              checked={checked}
                              disabled={row.status === "imported"}
                              onChange={() => toggleRowSelection(row.id)}
                            />
                          </td>
                          <td>
                            <strong>#{row.row_index}</strong>
                          </td>
                          <td>
                            <div><strong>{row.source_table}</strong></div>
                            <small className="ui-muted">{row.table_label}</small>
                          </td>
                          <td>
                            <div>{row.business_key || "—"}</div>
                            {row.is_edited && (
                              <span className="ui-badge ui-tone--info">แก้ไขบนเว็บแล้ว</span>
                            )}
                          </td>
                          <td>
                            <StatusBadge status={rowMeta.badgeStatus} label={rowMeta.label} />
                          </td>
                          <td>
                            {row.errors?.length > 0 && (
                              <ul className="import-issue-list import-issue-list--error">
                                {row.errors.map((err, idx) => (
                                  <li key={idx}>
                                    <strong>{err.field}:</strong> {err.message}
                                  </li>
                                ))}
                              </ul>
                            )}
                            {row.duplicate_info && (
                              <div className="import-issue-list--warning">
                                <strong>{row.duplicate_info.conflict_type === "existing_in_db" ? "ซ้ำกับฐานข้อมูลปัจจุบัน:" : "ซ้ำภายในไฟล์เดียวกัน:"}</strong>{" "}
                                {row.duplicate_info.summary}
                              </div>
                            )}
                            {row.warnings?.length > 0 && (
                              <ul className="import-issue-list import-issue-list--warning">
                                {row.warnings.map((warn, idx) => (
                                  <li key={idx}>{warn.message}</li>
                                ))}
                              </ul>
                            )}
                            {!row.errors?.length && !row.duplicate_info && !row.warnings?.length && (
                              <span className="ui-muted">ผ่านการตรวจสอบครบทุกเงื่อนไข</span>
                            )}
                          </td>
                          <td>
                            <div className="import-row-actions">
                              {row.status !== "imported" && (
                                <Button
                                  variant="secondary"
                                  icon="edit"
                                  disabled={actionBusy}
                                  onClick={() => openEditDialog(row)}
                                >
                                  แก้ไข
                                </Button>
                              )}
                              {row.status === "duplicate" && (
                                <Button
                                  variant="secondary"
                                  icon="compare"
                                  disabled={actionBusy}
                                  onClick={() => openCompareDialog(row)}
                                >
                                  เปรียบเทียบ
                                </Button>
                              )}
                              {row.status !== "skipped" && row.status !== "imported" && (
                                <Button
                                  variant="ghost"
                                  icon="skip"
                                  disabled={actionBusy}
                                  onClick={() => handleSkipRows([row.id])}
                                >
                                  ข้าม
                                </Button>
                              )}
                              {row.status === "skipped" && (
                                <Button
                                  variant="ghost"
                                  icon="restore"
                                  disabled={actionBusy}
                                  onClick={() => handleRestoreRows({ rowIds: [row.id], restoreAll: false })}
                                >
                                  คืนค่า
                                </Button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </TableScroll>

              <div className="import-pagination">
                <span>
                  หน้า {formatThaiNumber(page)} จาก {formatThaiNumber(totalPages)} (ทั้งหมด {formatThaiNumber(totalFiltered)} รายการ)
                </span>
                <div className="import-action-group">
                  <Button
                    variant="secondary"
                    disabled={page <= 1}
                    onClick={() => setPage(p => Math.max(1, p - 1))}
                  >
                    ก่อนหน้า
                  </Button>
                  <Button
                    variant="secondary"
                    disabled={page >= totalPages}
                    onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                  >
                    ถัดไป
                  </Button>
                </div>
              </div>
            </>
          )}
        </Card>
      )}

      {/* 4. ประวัติการนำเข้า */}
      <Card
        title="4. ประวัติการนำเข้าข้อมูลระบบเก่า"
        description="รายการไฟล์ .sql ที่เคยอัปโหลด ตรวจสอบ นำเข้า หรือยกเลิกทั้งหมดในระบบ"
        actions={
          <Button variant="ghost" icon="refresh" onClick={() => loadBatches()}>
            รีเฟรชประวัติ
          </Button>
        }
      >
        {batchesState === "loading" && <Skeleton lines={4} label="กำลังโหลดประวัติการนำเข้า" />}
        {batchesState === "error" && (
          <ErrorState
            title="โหลดประวัติการนำเข้าไม่สำเร็จ"
            description={batchesError || "ตรวจสอบการเชื่อมต่อแล้วลองอีกครั้ง"}
            onRetry={() => loadBatches()}
          />
        )}
        {batchesState === "empty" && (
          <EmptyState
            icon="database"
            title="ยังไม่มีประวัติการนำเข้า"
            description="อัปโหลดไฟล์ .sql ด้านบนเพื่อเริ่มตรวจสอบและนำเข้าข้อมูลระบบเก่า"
          />
        )}
        {batchesState === "ready" && (
          <TableScroll label="ตารางประวัติการนำเข้าข้อมูลระบบเก่า">
            <table className="import-staging-table">
              <thead>
                <tr>
                  <th scope="col">ชื่อไฟล์</th>
                  <th scope="col">วันที่อัปโหลด</th>
                  <th scope="col">ผู้ดำเนินการ</th>
                  <th scope="col">สถานะ</th>
                  <th scope="col">สรุปจำนวนข้อมูล</th>
                  <th scope="col">จัดการ</th>
                </tr>
              </thead>
              <tbody>
                {batches.map(item => {
                  const meta = getBatchStatusMeta(item.status);
                  const isActive = item.id === activeBatchId;
                  return (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.filename}</strong>
                        <div>
                          <small className="ui-muted">
                            {formatFileSize(item.file_size_bytes)} · SHA-256: {item.file_checksum.slice(0, 10)}…
                          </small>
                        </div>
                        {item.error_ref_id && (
                          <div>
                            <code className="import-ref-code">{item.error_ref_id}</code>
                          </div>
                        )}
                      </td>
                      <td>{formatThaiTimestamp(item.created_at)}</td>
                      <td>{item.created_by_name || item.created_by_username || "—"}</td>
                      <td>
                        <StatusBadge status={meta.badgeStatus} label={meta.label} />
                        {isBatchInProgress(item.status) && (
                          <div>
                            <small className="ui-muted">{item.progress_percent}% · {item.progress_stage_label}</small>
                          </div>
                        )}
                      </td>
                      <td>
                        <div className="import-history-counts">
                          <span>ทั้งหมด {formatThaiNumber(item.total_rows)}</span>
                          <span>· ถูกต้อง {formatThaiNumber(item.valid_rows)}</span>
                          <span>· ผิดพลาด {formatThaiNumber(item.error_rows)}</span>
                          <span>· ซ้ำ {formatThaiNumber(item.duplicate_rows)}</span>
                          <span>· ข้าม {formatThaiNumber(item.skipped_rows)}</span>
                          <span>· นำเข้าแล้ว {formatThaiNumber(item.imported_rows)}</span>
                        </div>
                      </td>
                      <td>
                        <div className="import-row-actions">
                          <Button
                            variant={isActive ? "primary" : "secondary"}
                            onClick={() => {
                              setActiveBatch(item);
                              setLiveStatus(null);
                              selectBatch(item.id);
                              setStatusFilter("all");
                              setTableFilter("all");
                              setSearchTerm("");
                              setPage(1);
                            }}
                          >
                            {isActive ? "กำลังดูชุดนี้" : "เปิดดู"}
                          </Button>
                          {!["cancelled", "failed", "queued", "processing"].includes(item.status) &&
                            (item.error_rows + item.duplicate_rows + item.skipped_rows) > 0 && (
                              <Button
                                variant="ghost"
                                icon="download"
                                disabled={downloading}
                                onClick={() => handleDownloadErrorReport(item.id)}
                              >
                                รายงาน CSV
                              </Button>
                            )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </TableScroll>
        )}
      </Card>

      {/* Dialog: แก้ไขข้อมูลบนหน้าเว็บ */}
      <Dialog
        open={Boolean(editTarget)}
        onClose={() => { if (!editSaving) setEditTarget(null); }}
        title={editTarget ? `แก้ไขข้อมูลแถวที่ #${editTarget.row_index} (${editTarget.source_table})` : "แก้ไขข้อมูล"}
        description="แก้ไขค่าในตารางพักข้อมูล (Staging) แล้วกดบันทึก ระบบจะตรวจสอบความถูกต้องและข้อมูลซ้ำใหม่ทันที"
        busy={editSaving}
        actions={
          <>
            <Button variant="secondary" disabled={editSaving} onClick={() => setEditTarget(null)}>
              ยกเลิก
            </Button>
            <Button type="submit" form="import-edit-row-form" icon="save" loading={editSaving}>
              บันทึกและตรวจสอบใหม่
            </Button>
          </>
        }
      >
        {editTarget && (
          <form id="import-edit-row-form" className="import-edit-form" onSubmit={submitEditRow}>
            {editTarget.errors?.length > 0 && (
              <InfoCallout tone="danger" title="ข้อผิดพลาดที่พบในแถวนี้">
                <ul className="import-issue-list import-issue-list--error">
                  {editTarget.errors.map((err, idx) => (
                    <li key={idx}><strong>{err.field}:</strong> {err.message}</li>
                  ))}
                </ul>
              </InfoCallout>
            )}

            {editGroups.map(group => (
              <div className="import-edit-section" key={group.title}>
                <h3>{group.title}</h3>
                <div className="import-edit-grid">
                  {group.fields.map(meta => {
                    const fieldError = editTarget.errors?.find(e => e.field === meta.field)?.message;
                    if (meta.field === "detail_news") {
                      return (
                        <div className="ui-field" key={meta.field} style={{ gridColumn: "1 / -1" }}>
                          <label htmlFor={`edit-field-${meta.field}`}>{meta.label}</label>
                          <textarea
                            id={`edit-field-${meta.field}`}
                            className="import-edit-textarea"
                            value={editValues[meta.field] ?? ""}
                            disabled={editSaving}
                            onChange={event => setEditValues(prev => ({ ...prev, [meta.field]: event.target.value }))}
                          />
                          {fieldError && <p className="ui-field-error">{fieldError}</p>}
                        </div>
                      );
                    }
                    return (
                      <TextInput
                        key={meta.field}
                        id={`edit-field-${meta.field}`}
                        label={meta.label}
                        value={editValues[meta.field] ?? ""}
                        error={fieldError}
                        disabled={editSaving}
                        onChange={event => setEditValues(prev => ({ ...prev, [meta.field]: event.target.value }))}
                      />
                    );
                  })}
                </div>
              </div>
            ))}

            {editError && (
              <InfoCallout tone="danger" title="บันทึกไม่สำเร็จ" role="alert">
                {editError}
              </InfoCallout>
            )}
          </form>
        )}
      </Dialog>

      {/* Dialog: เปรียบเทียบข้อมูลซ้ำ */}
      <Dialog
        open={compareOpen}
        onClose={() => setCompareOpen(false)}
        title={compareRow ? `เปรียบเทียบข้อมูลซ้ำ แถวที่ #${compareRow.row_index}` : "เปรียบเทียบข้อมูลซ้ำ"}
        description="เปรียบเทียบค่าจากไฟล์ .sql (Staging) กับข้อมูลที่มีอยู่ในระบบปัจจุบัน เพื่อความปลอดภัยระบบจะไม่เขียนทับข้อมูลเดิมโดยอัตโนมัติ"
        actions={
          <>
            <Button variant="secondary" onClick={() => setCompareOpen(false)}>
              ปิด
            </Button>
            {compareRow && compareRow.status !== "imported" && (
              <>
                <Button
                  variant="secondary"
                  icon="edit"
                  onClick={() => {
                    const target = compareRow;
                    setCompareOpen(false);
                    openEditDialog(target);
                  }}
                >
                  แก้ไขข้อมูล
                </Button>
                <Button
                  variant="primary"
                  icon="skip"
                  disabled={actionBusy}
                  onClick={async () => {
                    const targetId = compareRow.id;
                    setCompareOpen(false);
                    await handleSkipRows([targetId]);
                  }}
                >
                  ข้ามรายการซ้ำนี้
                </Button>
              </>
            )}
          </>
        }
      >
        {compareLoading && <Skeleton lines={5} label="กำลังโหลดข้อมูลเปรียบเทียบ" />}
        {compareError && (
          <InfoCallout tone="danger" title="โหลดข้อมูลเปรียบเทียบไม่สำเร็จ">
            {compareError}
          </InfoCallout>
        )}
        {compareData && (
          <div className="import-upload-form">
            <InfoCallout tone="warning" title={compareData.summary}>
              พบช่องที่ค่าแตกต่างกันจำนวน {formatThaiNumber(compareData.diff_count)} ช่อง (แถบสีเหลืองคือช่องที่ค่าไม่ตรงกัน)
            </InfoCallout>
            <TableScroll label="ตารางเปรียบเทียบข้อมูลซ้ำ">
              <table className="import-compare-table">
                <thead>
                  <tr>
                    <th scope="col">ฟิลด์ข้อมูล</th>
                    <th scope="col">ข้อมูลจากไฟล์ SQL (Staging)</th>
                    <th scope="col">
                      {compareData.conflict_type === "existing_in_db"
                        ? "ข้อมูลที่มีอยู่ในระบบปัจจุบัน"
                        : `ข้อมูลแถวที่ #${compareData.existing_row_index} ในไฟล์เดียวกัน`}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {compareData.fields.map(item => (
                    <tr key={item.field} className={item.is_different ? "is-diff" : ""}>
                      <td>{item.label}</td>
                      <td>{item.staged_value}</td>
                      <td>{item.existing_value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableScroll>
          </div>
        )}
      </Dialog>

      {/* ConfirmDialog: นำเข้าเฉพาะข้อมูลที่ถูกต้อง */}
      <ConfirmDialog
        open={commitDialogOpen}
        onClose={() => { if (!actionBusy) setCommitDialogOpen(false); }}
        onConfirm={handleCommitValidRows}
        title="ยืนยันการนำเข้าเฉพาะข้อมูลที่ถูกต้อง"
        description={
          activeBatch
            ? `ระบบจะนำเข้าเฉพาะข้อมูลที่ผ่านการตรวจสอบจำนวน ${formatThaiNumber(activeBatch.valid_rows)} รายการเข้าสู่ฐานข้อมูลจริง โดยไม่นำเข้ารายการผิดพลาด (${formatThaiNumber(activeBatch.error_rows)}) ข้อมูลซ้ำ (${formatThaiNumber(activeBatch.duplicate_rows)}) หรือรายการที่ข้าม (${formatThaiNumber(activeBatch.skipped_rows)})`
            : ""
        }
        confirmLabel="ยืนยันนำเข้าข้อมูลที่ถูกต้อง"
        loading={actionBusy}
      />

      {/* ConfirmDialog: ยกเลิกการนำเข้าทั้งหมด */}
      <ConfirmDialog
        open={cancelDialogOpen}
        onClose={() => { if (!actionBusy) setCancelDialogOpen(false); }}
        onConfirm={handleCancelBatch}
        title="ยืนยันการยกเลิกการนำเข้าทั้งหมด"
        description={
          activeBatch
            ? `ระบบจะล้างข้อมูลพัก (Staging) ของไฟล์ ${activeBatch.filename} ทั้งหมดออก และไม่บันทึกข้อมูลใดๆ เข้าสู่ฐานข้อมูลจริง การดำเนินการนี้ไม่สามารถย้อนกลับได้`
            : ""
        }
        confirmLabel="ยืนยันยกเลิกทั้งหมด"
        destructive
        loading={actionBusy}
      />

      <div className="import-toast">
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

export default function AdminImportPage() {
  return (
    <AppShell>
      <SqlImportContent />
    </AppShell>
  );
}
