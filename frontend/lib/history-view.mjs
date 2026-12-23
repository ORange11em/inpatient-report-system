import { dateRangePreset, parseISODate, todayISO } from "./thai-date.mjs";

export const HISTORY_PERIOD_KEY = "inpatient-history-period";
const PERIOD_KEYS = ["today", "last7", "month", "previousMonth", "all"];

export function entryFormHref(row) {
  return "/entries?" + new URLSearchParams({ ward: row.ward_id, date: row.service_date, shift: row.shift_type_id });
}
export function entryAccess(row, ward, user) {
  const confirmed = row.status === "confirmed";
  return { editable: !confirmed && Boolean(ward?.can_write), confirmable: !confirmed && Boolean(ward?.can_write), returnable: confirmed && ward?.is_active !== false && Boolean(user?.is_admin) };
}
function historyQuery({ ward_id, date_from, date_to, shift_type_id }) {
  const query = new URLSearchParams();
  if (ward_id) query.set("ward_id", ward_id);
  if (date_from) query.set("date_from", date_from);
  if (date_to) query.set("date_to", date_to);
  if (shift_type_id) query.set("shift_type_id", shift_type_id);
  return query.size ? "?" + query : "";
}
export function historyStatusCountsPath(filters) {
  return "/entries/status-counts" + historyQuery(filters);
}
export function historyConfirmAllPath(filters) {
  return "/entries/confirm-all" + historyQuery(filters);
}
export function groupEntriesByDate(rows) {
  const groups = new Map();
  for (const row of rows) {
    if (!groups.has(row.service_date)) groups.set(row.service_date, []);
    groups.get(row.service_date).push(row);
  }
  return [...groups].map(([date, entries]) => ({ date, entries }));
}

export function historyRange(key, today = todayISO()) {
  if (key === "all") return { date_from: "", date_to: "" };
  if (key === "today") return { date_from: today, date_to: today };
  const { from, to } = dateRangePreset(key, today);
  return { date_from: from, date_to: to };
}

export function historyPeriodKey(filters, today = todayISO()) {
  const from = filters?.date_from ?? "";
  const to = filters?.date_to ?? "";
  return PERIOD_KEYS.find(key => {
    const range = historyRange(key, today);
    return range.date_from === from && range.date_to === to;
  }) || null;
}

export function saveHistoryPeriod(filters, storage = typeof window !== "undefined" ? window.localStorage : null, today = todayISO()) {
  if (!storage || !filters?.customDates) return;
  try {
    const key = historyPeriodKey(filters, today);
    const payload = key ? { key } : { date_from: filters.date_from || "", date_to: filters.date_to || "" };
    storage.setItem(HISTORY_PERIOD_KEY, JSON.stringify(payload));
  } catch { /* Preference storage is optional. */ }
}

export function loadHistoryPeriod(storage = typeof window !== "undefined" ? window.localStorage : null, today = todayISO()) {
  if (!storage) return null;
  try {
    const raw = storage.getItem(HISTORY_PERIOD_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed?.key && PERIOD_KEYS.includes(parsed.key)) {
      return { ...historyRange(parsed.key, today), customDates: true };
    }
    const from = typeof parsed?.date_from === "string" ? parsed.date_from : "";
    const to = typeof parsed?.date_to === "string" ? parsed.date_to : "";
    if ((from === "" || parseISODate(from)) && (to === "" || parseISODate(to))) {
      return { date_from: from, date_to: to, customDates: true };
    }
  } catch { /* Preference storage is optional. */ }
  return null;
}

export function clearHistoryPeriod(storage = typeof window !== "undefined" ? window.localStorage : null) {
  if (!storage) return;
  try { storage.removeItem(HISTORY_PERIOD_KEY); } catch { /* Preference storage is optional. */ }
}

export function historyStatus(filters, status, today = todayISO()) {
  if (filters.customDates) return { ...filters, status };
  const range = historyRange(status === "unconfirmed" ? "all" : "month", today);
  return { ...filters, ...range, status };
}

export function olderPending(filters, today = todayISO()) {
  return { ...filters, status: "unconfirmed", customDates: true,
    date_from: "", date_to: dateRangePreset("previousMonth", today).to };
}

export function referBreakdown(row) {
  const count = key => Number(row?.[key] || 0);
  const byGroup = Object.fromEntries(["pt", "nb"].map(group => {
    const send = count(`${group}_send`);
    const self = count(`${group}_send_self`);
    const ambulance = count(`${group}_send_ambulance`);
    const intubated = count(`${group}_send_intubated`);
    const unclassified = Math.max(0, send - (self + ambulance + intubated));
    return [group, { send, self, ambulance, intubated, unclassified }];
  }));
  return {
    pt: byGroup.pt,
    nb: byGroup.nb,
    hasRefer: byGroup.pt.send > 0 || byGroup.nb.send > 0,
    intubatedTotal: byGroup.pt.intubated + byGroup.nb.intubated,
    hasIntubated: byGroup.pt.intubated > 0 || byGroup.nb.intubated > 0,
    unclassifiedTotal: byGroup.pt.unclassified + byGroup.nb.unclassified,
    hasUnclassified: byGroup.pt.unclassified > 0 || byGroup.nb.unclassified > 0,
  };
}

