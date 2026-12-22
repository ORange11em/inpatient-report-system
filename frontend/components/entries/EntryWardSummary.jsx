"use client";

import { useEffect, useState } from "react";
import { Card, Icon, Skeleton } from "@/components/ui";
import { apiRequest } from "@/lib/api";
import { fiscalYearForDate, formatFiscalYear, formatThaiDate, formatThaiMonth, formatThaiNumber } from "@/lib/thai-date.mjs";

function cellByColumn(report, row, columnName) {
  if (!report || !row) return null;
  const idx = report.columns?.indexOf(columnName);
  if (idx == null || idx < 0) return null;
  const val = row[idx];
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

export function EntryWardSummary({ wardId, wardName, serviceDate, refreshKey }) {
  const [state, setState] = useState({ loading: true, data: null });
  const month = serviceDate?.slice(0, 7) || "";
  const dayNum = Number(serviceDate?.slice(8, 10) || 0);
  const fiscalYearBE = serviceDate ? fiscalYearForDate(serviceDate) : null;
  const fiscalYearCE = fiscalYearBE ? fiscalYearBE - 543 : null;

  useEffect(() => {
    if (!wardId || !serviceDate || !month || !fiscalYearCE) return;
    let active = true;
    setState(old => ({ loading: true, data: old.data }));
    const monthSelected = `${month}-01`;
    const fiscalSelected = `${fiscalYearCE}-09-30`;

    Promise.allSettled([
      apiRequest("/reports/summary/daily?" + new URLSearchParams({ selected: serviceDate, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/monthly?" + new URLSearchParams({ selected: monthSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/productivity?" + new URLSearchParams({ selected: monthSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/productivity-fiscal?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/occupancy?" + new URLSearchParams({ fiscal_year_end: String(fiscalYearCE), status: "all" })),
      apiRequest("/reports/summary/turnover?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
    ]).then(([dailyRes, monthlyRes, prodRes, prodFiscalRes, occRes, turnoverRes]) => {
      if (!active) return;
      const daily = dailyRes.status === "fulfilled" ? dailyRes.value : null;
      const monthly = monthlyRes.status === "fulfilled" ? monthlyRes.value : null;
      const prod = prodRes.status === "fulfilled" ? prodRes.value : null;
      const prodFiscal = prodFiscalRes.status === "fulfilled" ? prodFiscalRes.value : null;
      const occ = occRes.status === "fulfilled" ? occRes.value : null;
      const turnover = turnoverRes.status === "fulfilled" ? turnoverRes.value : null;

      const dailyTotalRow = daily?.rows?.find(r => r[2] === "รวมวัน") || null;
      const monthlyTotalRow = monthly?.rows?.find(r => r[2] === "รวมเดือน") || null;
      const prodRow = prod?.rows?.[0] || null;
      const prodFiscalRow = prodFiscal?.rows?.[0] || null;
      const occWard = occ?.wards?.find(w => w.ward_id === wardId) || null;
      const turnoverRow = turnover?.rows?.[0] || null;

      setState({
        loading: false,
        data: {
          today: {
            productivity: cellByColumn(prod, prodRow, String(dayNum)),
            occupancy: cellByColumn(daily, dailyTotalRow, "ครองเตียง (%)"),
            turnover: cellByColumn(daily, dailyTotalRow, "จำหน่ายต่อเตียง"),
          },
          month: {
            productivity: cellByColumn(prod, prodRow, "รวมเดือน (%)"),
            occupancy: cellByColumn(monthly, monthlyTotalRow, "ครองเตียง (%)"),
            turnover: cellByColumn(monthly, monthlyTotalRow, "จำหน่ายต่อเตียง"),
          },
          fiscal: {
            productivity: cellByColumn(prodFiscal, prodFiscalRow, "รวมปี (%)"),
            occupancy: typeof occWard?.fiscal_year?.average === "number" ? occWard.fiscal_year.average : null,
            turnover: cellByColumn(turnover, turnoverRow, "รวมปี"),
          },
        },
      });
    });

    return () => { active = false; };
  }, [wardId, serviceDate, month, dayNum, fiscalYearCE, refreshKey]);

  if (!wardId || !serviceDate || !fiscalYearBE) return null;

  const periods = [
    {
      key: "today",
      title: "วันนี้",
      subtitle: formatThaiDate(serviceDate),
      values: state.data?.today,
      href: "/reports?" + new URLSearchParams({ kind: "daily", ward: wardId, date: serviceDate }),
      reportLabel: "ดูรายงานประจำวัน",
    },
    {
      key: "month",
      title: "เดือนนี้",
      subtitle: formatThaiMonth(month),
      values: state.data?.month,
      href: "/reports?" + new URLSearchParams({ kind: "productivity", ward: wardId, month }),
      reportLabel: "ดูรายงานรายเดือน",
    },
    {
      key: "fiscal",
      title: "รอบปีงบประมาณนี้",
      subtitle: formatFiscalYear(fiscalYearBE),
      values: state.data?.fiscal,
      href: "/reports?" + new URLSearchParams({ kind: "productivity-fiscal", ward: wardId, year: String(fiscalYearBE) }),
      reportLabel: "ดูรายงานรอบปี",
    },
  ];

  return (
    <Card
      className="entry-period-summary"
      title="สรุปภาระงานและสถิติเตียงของหอผู้ป่วย"
      description={`${wardName || "หอผู้ป่วยที่เลือก"} · อัปเดตอัตโนมัติตามข้อมูลที่บันทึก`}
    >
      {state.loading && !state.data ? (
        <Skeleton label="กำลังโหลดสรุปภาระงานและสถิติเตียง" lines={3} />
      ) : (
        <div className="entry-period-grid">
          {periods.map(period => (
            <div key={period.key} className="entry-period-card">
              <div className="entry-period-head">
                <strong>{period.title}</strong>
                <span className="ui-muted">{period.subtitle}</span>
              </div>
              <dl className="entry-period-metrics">
                <div>
                  <dt>Productivity</dt>
                  <dd>{period.values?.productivity == null ? "—" : formatThaiNumber(period.values.productivity, { digits: 2 }) + "%"}</dd>
                </div>
                <div>
                  <dt>อัตราการครองเตียง</dt>
                  <dd>{period.values?.occupancy == null ? "—" : formatThaiNumber(period.values.occupancy, { digits: 2 }) + "%"}</dd>
                </div>
                <div>
                  <dt>Turnover</dt>
                  <dd>{period.values?.turnover == null ? "—" : formatThaiNumber(period.values.turnover, { digits: 2 })}</dd>
                </div>
              </dl>
              <a className="entry-period-link" href={period.href}>
                {period.reportLabel} <Icon name="arrow" />
              </a>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
