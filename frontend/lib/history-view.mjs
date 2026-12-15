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
