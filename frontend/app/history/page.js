"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { addDaysISO, formatThaiDate, formatThaiNumber, parseISODate, todayISO } from "@/lib/thai-date.mjs";
import { useAuth } from "@/components/AuthProvider";
import { apiRequest, getErrorMessage } from "@/lib/api";

import { Button, Card, ConfirmDialog, DateRangePicker, EmptyState, ErrorState, FilterBar, InfoCallout, PageHeader, Select, Skeleton, Toast } from "@/components/ui";
import { HistoryResults } from "@/components/history/HistoryResults";
import { HistoryActionDialog, HistoryEntryDialog } from "@/components/history/HistoryEntryDialog";
import { clearHistoryPeriod, historyConfirmAllPath, historyStatusCountsPath, historyRange, historyStatus, loadHistoryPeriod, olderPending, saveHistoryPeriod } from "@/lib/history-view.mjs";
import "@/styles/history.css";

const pageSize = 50;
const defaults = pending => historyStatus(
  { ward_id: "", shift_type_id: "", customDates: false }, pending ? "unconfirmed" : ""
);
const periods = [["today", "วันนี้"], ["last7", "7 วันล่าสุด"], ["month", "เดือนนี้"], ["previousMonth", "เดือนก่อน"], ["all", "ทุกช่วงวันที่"]];

export default function HistoryPage() {
  return <Suspense fallback={<Skeleton label="กำลังโหลดรายการข้อมูล" lines={6} />}><HistoryWorkspace /></Suspense>;
}

function HistoryWorkspace() {
  const locationSearch = useSearchParams().toString();
  const { user, csrfToken } = useAuth();
  const [wards, setWards] = useState([]);
  const [shifts, setShifts] = useState([]);
  const [filters, setFilters] = useState(() => defaults(false));
  const [applied, setApplied] = useState(null);
  const [page, setPage] = useState(0);
  const [rows, setRows] = useState([]);
  const [counts, setCounts] = useState(null);
  const [backlog, setBacklog] = useState(null);
  const [countsFailed, setCountsFailed] = useState(false);
  const [more, setMore] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pendingView, setPendingView] = useState(false);
  const [catalogBusy, setCatalogBusy] = useState(true);
  const [catalogError, setCatalogError] = useState("");
  const [catalogRetry, setCatalogRetry] = useState(0);
  const [inspected, setInspected] = useState(null);
  const [bulk, setBulk] = useState(null);
  const [operation, setOperation] = useState(null);
  const [view, setView] = useState("cards");
  const heading = useRef(null);
  const latestSearch = useRef(0);

  async function load(params, index) {
    setBulk(null);
    const search = ++latestSearch.current;
    setBusy(true); setError("");
    setCounts(null); setCountsFailed(false);
    setBacklog(null);
    const today = todayISO();
    const requests = new Map();
    function totals(scope) {
      const path = historyStatusCountsPath(scope);
      if (!requests.has(path)) requests.set(path, apiRequest(path));
      return requests.get(path);
    }
    Promise.all(["", "unconfirmed", "confirmed", "inScope"].map(async status => {
      if (status === "inScope") return [status, (await totals(params)).unconfirmed];
      const result = await totals(historyStatus(params, status, today));
      const key = status || "all";
      return [key, result[key]];
    })).then(entries => {
      if (search === latestSearch.current) setCounts(Object.fromEntries(entries));
    }).catch(() => { if (search === latestSearch.current) setCountsFailed(true); });
    const older = olderPending(params, today);
    totals(older).then(data => {
      if (search === latestSearch.current) setBacklog({ count: data.unconfirmed, filters: older });
    }).catch(() => { if (search === latestSearch.current) setBacklog({ failed: true }); });
    try {
      const query = new URLSearchParams(Object.entries(params).filter(([key, value]) => key !== "customDates" && value));
      query.set("offset", index * pageSize);
      query.set("limit", pageSize + 1);
      const data = await apiRequest("/entries?" + query);
      if (search !== latestSearch.current) return;
      setRows(data.slice(0, pageSize)); setMore(data.length > pageSize);
      setApplied(params); setPage(index);
    } catch (e) { if (search === latestSearch.current) setError(getErrorMessage(e)); }
    finally { if (search === latestSearch.current) setBusy(false); }
  }

  useEffect(() => {
    let active = true;
    setCatalogBusy(true); setCatalogError("");
    Promise.all([apiRequest("/wards?include_inactive=true"), apiRequest("/shifts?include_inactive=true")]).then(([w,s]) => { if (active) { setWards(w); setShifts(s); } })
      .catch(e => { if (active) setCatalogError(getErrorMessage(e)); }).finally(() => { if (active) setCatalogBusy(false); });
    return () => { active = false; };
  }, [catalogRetry]);
  useEffect(() => {
    const query = new URLSearchParams(locationSearch);
    const pending = query.get("status") === "unconfirmed";
    const initial = defaults(pending);
    if (["confirmed", "unconfirmed"].includes(query.get("status"))) initial.status = query.get("status");
    if (query.has("ward_id")) initial.ward_id = query.get("ward_id");
    const shift = query.get("shift_type_id");
    if (shift && /^[1-9]\d*$/.test(shift) && Number(shift) <= 2147483647) initial.shift_type_id = shift;
    if (query.has("date_from") || query.has("date_to")) {
      Object.assign(initial, historyRange("all"), { customDates: true });
      for (const key of ["date_from", "date_to"]) {
        if (query.has(key) && (query.get(key) === "" || parseISODate(query.get(key)))) initial[key] = query.get(key);
      }
    } else {
      const savedPeriod = loadHistoryPeriod();
      if (savedPeriod) Object.assign(initial, savedPeriod);
    }
    setPendingView(pending);
    setFilters(initial);
    setBulk(null);
    setInspected(null);
    setOperation(null);
    setNotice("");
    window.dispatchEvent(new Event("inpatient-navigation-changed"));
    load(initial, 0);
  }, [locationSearch]);

  function change(key, value) { setFilters(f => ({ ...f, [key]:value })); }
  async function action(row, confirm, providedReason = "") {
    const reason = confirm ? "" : providedReason.trim();
    if (!confirm && !reason) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/entries/" + row.id + (confirm ? "/confirm" : "/return"), {
        method:"POST", csrfToken, body: confirm ? { expected_version:row.version } : { expected_version:row.version, reason }
      });
      setNotice(confirm ? "ยืนยันการส่งข้อมูลแล้ว" : "ส่งกลับให้หอผู้ป่วยแก้ไขแล้ว");
      window.dispatchEvent(new Event("inpatient-entries-changed"));
      setOperation(null); setInspected(null);
      await load(applied, rows.length === 1 && page > 0 ? page-1 : page);
      requestAnimationFrame(() => heading.current?.focus());
    } catch (e) { setError(getErrorMessage(e)); }
    finally { setBusy(false); }
  }

  async function confirmAll() {
    if (busy || changed || !applied) return;
    const search = latestSearch.current;
    setBusy(true);
    setNotice("");
    try {
      const result = await apiRequest(historyConfirmAllPath(applied), {
        method: "POST", csrfToken, body: bulk ? { snapshot: bulk.snapshot } : {},
      });
      if (bulk) window.dispatchEvent(new Event("inpatient-entries-changed"));
      if (search !== latestSearch.current) return;
      if (!bulk && result.count) {
        setBulk(result);
        return;
      }
      setBulk(null);
      setNotice(bulk ? `ยืนยันแล้ว ${formatThaiNumber(result.count)} รายการ` : "ไม่มีรายการรอยืนยันที่คุณมีสิทธิ์ยืนยัน");
      await load(applied, 0);
    } catch (e) {
      if (search === latestSearch.current) {
        setBulk(null);
        setError(getErrorMessage(e));
      }
    } finally {
      if (search === latestSearch.current) setBusy(false);
    }
  }

  function apply(next = filters, { rememberPeriod = true } = {}) {
    if (busy) return;
    if (next.date_from && next.date_to && next.date_from > next.date_to) { setError("วันสิ้นสุดต้องไม่อยู่ก่อนวันเริ่มต้น กรุณาตรวจสอบช่วงวันที่"); return; }
    if (rememberPeriod && next.customDates) saveHistoryPeriod(next);
    setFilters(next); setPendingView(next.status === "unconfirmed"); setNotice("");
    const url = new URL(window.location.href);
    const previous = url.search;
    for (const key of ["ward_id", "shift_type_id", "status"]) {
      if (next[key]) url.searchParams.set(key, next[key]);
      else url.searchParams.delete(key);
    }
    for (const key of ["date_from", "date_to"]) {
      if (next.customDates) url.searchParams.set(key, next[key]);
      else url.searchParams.delete(key);
    }
    if (url.search === previous) load(next, 0);
    else window.history.replaceState(null, "", url.pathname + url.search + url.hash);
  }
  const reset = () => {
    clearHistoryPeriod();
    apply(defaults(pendingView), { rememberPeriod: false });
  };
  const chips = applied ? [
    ...(applied.ward_id ? [{ label: wards.find(ward => ward.id === applied.ward_id)?.name || "หอผู้ป่วยที่เลือก", onRemove: () => apply({ ...applied, ward_id: "" }) }] : []),
    ...(applied.shift_type_id ? [{ label: shifts.find(shift => String(shift.id) === applied.shift_type_id)?.display_name || "เวรที่เลือก", onRemove: () => apply({ ...applied, shift_type_id: "" }) }] : []),
    ...(applied.date_from || applied.date_to ? [{ label: `${applied.date_from ? formatThaiDate(applied.date_from) : "ทุกวันก่อนหน้า"} – ${applied.date_to ? formatThaiDate(applied.date_to) : "ทุกวันถัดไป"}`, onRemove: () => apply({ ...applied, ...historyRange("all"), customDates: true }) }] : []),
    ...(applied.status ? [{ label: applied.status === "unconfirmed" ? "รอยืนยัน" : "ยืนยันแล้ว", onRemove: () => apply(historyStatus(applied, "")) }] : []),
  ] : [];
  const changed = applied && Object.keys(filters).some(key => filters[key] !== applied[key]);
  const title = pendingView ? "รอยืนยันการส่งข้อมูล" : "ตรวจสอบและยืนยันข้อมูล";
  const inspect = row => { setError(""); setInspected(row); };
  const beginAction = (row, confirm) => { setError(""); setOperation({ row, confirm }); };
  const refresh = () => { setOperation(null); setInspected(null); load(applied || filters, page); };

  return <AppShell><div className="history-page">
    <PageHeader title={title} description={pendingView ? "ตรวจข้อมูลที่บันทึกแล้วและรอการยืนยัน แยกตามวันที่" : "ค้นหา ดูรายละเอียด และแก้ไขข้อมูลด้วยแบบฟอร์มประจำวันเดิม"} />
    <Card className="history-filters">
      <FilterBar quickFilters={
        <div className="ui-actions history-periods" role="group" aria-label="เลือกช่วงเวลา">
          {periods.map(([key, label]) => {
            const range = historyRange(key);
            const active = filters.date_from === range.date_from && filters.date_to === range.date_to;
            return <Button key={key} variant={active ? "primary" : "secondary"} aria-pressed={active}
              disabled={busy || catalogBusy} onClick={() => apply({ ...filters, ...range, customDates: true })}>{label}</Button>;
          })}
        </div>
      } chips={chips} onApply={() => apply()} onReset={reset} loading={busy || catalogBusy} applyLabel="ค้นหารายการ">
      <Select label="หอผู้ป่วย" value={filters.ward_id} disabled={busy || catalogBusy} options={[{ value: "", label: "ทุกหอที่มีสิทธิ์" }, ...wards.map(ward => ({ value: ward.id, label: ward.name }))]} onChange={event => change("ward_id", event.target.value)} />
      <DateRangePicker compact label="ช่วงวันที่" value={{ from: filters.date_from, to: filters.date_to }} disabled={busy || catalogBusy} onChange={value => setFilters(old => ({ ...old, customDates: true, date_from: value.from, date_to: value.to }))} />
      <Select label="เวร" value={filters.shift_type_id} onChange={event => change("shift_type_id", event.target.value)}
        disabled={busy} options={[{ value: "", label: "ทุกเวร" }, ...shifts.map(shift => ({ value: String(shift.id), label: shift.display_name }))]} />
      <Select label="สถานะข้อมูล" value={filters.status} disabled={busy} options={[{ value: "", label: "ทั้งหมด" }, { value: "unconfirmed", label: "รอยืนยัน" }, { value: "confirmed", label: "ยืนยันแล้ว" }]} onChange={event => setFilters(historyStatus(filters, event.target.value))} />
      </FilterBar>
      {changed && <p className="ui-field-hint history-filter-hint">ตัวกรองมีการเปลี่ยนแปลง กดค้นหารายการเพื่อแสดงผลใหม่</p>}
    </Card>
    {catalogError && <Card><ErrorState title="โหลดรายชื่อหอผู้ป่วยหรือเวรไม่สำเร็จ" description={catalogError.replaceAll("ward", "หอผู้ป่วย")} onRetry={() => setCatalogRetry(value => value + 1)} /></Card>}
    {!busy && !catalogBusy && !catalogError && applied && !error && <section className="history-status-filters" aria-label="กรองสถานะข้อมูล">
      {backlog?.failed && <p role="alert">โหลดจำนวนรายการค้างก่อนเดือนนี้ไม่สำเร็จ กรุณาค้นหาอีกครั้ง</p>}
      {backlog?.count > 0 && <InfoCallout tone="warning" title={`ค้างยืนยันก่อนเดือนนี้ ${formatThaiNumber(backlog.count)} รายการ`}>
        <div className="history-backlog">
          <span>ตามหอและเวรที่ค้นหา ถึง {formatThaiDate(backlog.filters.date_to)}</span>
          <Button variant="secondary" disabled={changed} onClick={() => apply(backlog.filters, { rememberPeriod: false })}>ดูรายการค้างก่อนเดือนนี้</Button>
        </div>
      </InfoCallout>}
      <p className="ui-field-hint" role="status">{countsFailed ? "โหลดจำนวนรายการไม่สำเร็จ กดค้นหารายการเพื่อลองอีกครั้ง" : counts ? (applied.customDates ? "ทุกสถานะใช้ช่วงวันที่ที่เลือก" : "ทั้งหมดและยืนยันแล้วแสดงเฉพาะเดือนนี้ · รอยืนยันรวมทุกเดือน") : "กำลังนับจำนวนรายการ…"}</p>
      <div className="ui-actions">
        {[["", "ทั้งหมด"], ["unconfirmed", "รอยืนยัน"], ["confirmed", "ยืนยันแล้ว"]].map(([status, label]) =>
          <Button key={status} variant={applied.status === status ? "primary" : "secondary"} disabled={changed} aria-pressed={applied.status === status} onClick={() => apply(historyStatus(applied, status))}>
            {label}{counts && ` (${formatThaiNumber(counts[status || "all"])})`}
          </Button>)}
        <a className="ui-button ui-button--ghost" href="/">ตรวจเวรที่ยังไม่บันทึกในหน้าแรก</a>
      </div>
    </section>}
    <section className="history-results-section" aria-labelledby="history-results-heading" aria-busy={busy || catalogBusy}>
      <div className="history-results-heading">
        <div className="history-results-summary">
          <h2 id="history-results-heading" tabIndex={-1} ref={heading}>ผลการค้นหา</h2>
          {applied && !busy && !error && <p className="ui-field-hint">หน้า {formatThaiNumber(page + 1)} · แสดง {formatThaiNumber(rows.length)} รายการ{more ? " · มีรายการถัดไป" : ""}</p>}
        </div>
        {applied && !busy && !catalogBusy && !catalogError && !error && applied.status !== "confirmed" && wards.some(ward => ward.can_write && ward.is_active !== false && (!applied.ward_id || ward.id === applied.ward_id)) &&
          <Button icon="check" disabled={changed || !counts?.inScope} onClick={confirmAll}>ยืนยันทั้งหมด</Button>}
      </div>
      {busy || catalogBusy ? <Card><Skeleton label="กำลังโหลดรายการข้อมูล" lines={6} /></Card> : error && !operation ? <Card><ErrorState title="ค้นหาหรือปรับสถานะข้อมูลไม่สำเร็จ" description={error.replaceAll("ward", "หอผู้ป่วย")} onRetry={() => load(applied || filters, page)} /></Card> : catalogError ? null : !wards.length ? <Card><EmptyState title="ยังไม่มีหอผู้ป่วยที่ได้รับสิทธิ์" description="ติดต่อผู้ดูแลระบบเพื่อกำหนดหอผู้ป่วยให้บัญชีนี้" /></Card> : !applied ? <Card><EmptyState title="เลือกตัวกรองเพื่อดูประวัติ" description="กำหนดหอผู้ป่วย ช่วงวันที่ และสถานะ แล้วกดค้นหารายการ" icon="history" /></Card> : !rows.length ? <Card><EmptyState title={pendingView ? "ไม่มีรายการรอยืนยัน" : "ไม่พบรายการในช่วงที่เลือก"} description={pendingView ? "ไม่พบข้อมูลรอยืนยันตามตัวกรองนี้ ตรวจสอบช่วงวันหรือเริ่มบันทึกข้อมูลประจำวันได้" : "ลองล้างตัวกรองหรือเปลี่ยนช่วงวันที่"} icon={pendingView ? "check" : "empty"} action={<div className="ui-actions"><Button variant="secondary" onClick={reset}>ล้างตัวกรอง</Button>{(applied.date_from || applied.date_to) && <Button variant="ghost" onClick={() => apply({ ...applied, customDates: true, date_from: addDaysISO(todayISO(), -29), date_to: todayISO() })}>ดู 30 วันล่าสุด</Button>}<a className="ui-button ui-button--ghost" href="/entries">ไปบันทึกข้อมูล</a></div>} /></Card> : <HistoryResults {...{ rows, wards, shifts, user, pendingView, busy, view, setView }} onInspect={inspect} />}
      {applied && !error && !busy && !catalogError && (page > 0 || more) && <nav className="history-pagination" aria-label="แบ่งหน้ารายการ"><Button variant="secondary" disabled={busy || page === 0} onClick={() => load(applied, page - 1)}>ก่อนหน้า</Button><span>หน้า {formatThaiNumber(page + 1)}</span><Button variant="secondary" disabled={busy || !more} onClick={() => load(applied, page + 1)}>ถัดไป</Button></nav>}
    </section>
    {bulk && <ConfirmDialog open title="ยืนยันการส่งข้อมูลทั้งหมด?"
      description={`รายการรอยืนยันทุกหน้าที่คุณมีสิทธิ์ยืนยัน รวม ${formatThaiNumber(bulk.count)} รายการ`}
      confirmLabel={`ยืนยัน ${formatThaiNumber(bulk.count)} รายการ`} loading={busy}
      onClose={() => { if (!busy) setBulk(null); }} onConfirm={confirmAll}>
      <p>{[
        wards.find(ward => ward.id === applied.ward_id)?.name || "ทุกหอที่มีสิทธิ์ยืนยัน",
        shifts.find(shift => String(shift.id) === applied.shift_type_id)?.display_name || "ทุกเวร",
        applied.date_from || applied.date_to
          ? `${applied.date_from ? formatThaiDate(applied.date_from) : "เริ่มต้น"} – ${applied.date_to ? formatThaiDate(applied.date_to) : "ไม่จำกัดวันสิ้นสุด"}`
          : "ทุกช่วงวันที่",
      ].join(" · ")}</p>
      <p>หลังยืนยันแล้ว หากต้องการแก้ไข ผู้ดูแลระบบต้องส่งรายการกลับก่อน</p>
    </ConfirmDialog>}
    <HistoryEntryDialog row={inspected} {...{ wards, shifts, user, busy }} onClose={() => { if (!busy) setInspected(null); }} onAction={beginAction} />
    <HistoryActionDialog {...{ operation, wards, shifts, busy, error }} onClose={() => { if (!busy) setOperation(null); }} onSubmit={action} onRefresh={refresh} />
    <div className="history-toast"><Toast open={Boolean(notice)} title={notice} onClose={() => setNotice("")} /></div>
  </div></AppShell>;
}

