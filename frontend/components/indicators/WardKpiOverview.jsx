"use client";

import { useEffect, useState } from "react";
import { Card, Icon, Skeleton } from "@/components/ui";
import { apiRequest } from "@/lib/api";
import { fiscalYearForDate, formatFiscalYear, formatThaiMonth, formatThaiNumber } from "@/lib/thai-date.mjs";

function cellByColumn(report, row, columnName) {
  if (!report || !row) return null;
  const idx = report.columns?.indexOf(columnName);
  if (idx == null || idx < 0) return null;
  const val = row[idx];
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

export function WardKpiOverview({ wardId, wardName, serviceDate, reportMonth, refreshKey }) {
  const [state, setState] = useState({ loading: true, data: null });
  const month = reportMonth || serviceDate?.slice(0, 7) || "";
  const fiscalYearBE = serviceDate ? fiscalYearForDate(serviceDate) : null;
  const fiscalYearCE = fiscalYearBE ? fiscalYearBE - 543 : null;

  useEffect(() => {
    if (!wardId || !month || !fiscalYearCE) return;
    let active = true;
    setState(old => ({ loading: true, data: old.data }));
    const monthSelected = `${month}-01`;
    const fiscalSelected = `${fiscalYearCE}-09-30`;

    Promise.allSettled([
      apiRequest("/reports/occupancy?" + new URLSearchParams({ fiscal_year_end: String(fiscalYearCE), status: "all" })),
      apiRequest("/reports/summary/turnover?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/los?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/productivity?" + new URLSearchParams({ selected: monthSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/productivity-fiscal?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/refer?" + new URLSearchParams({ selected: monthSelected, through: monthSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/skill-mix?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/nursing-hours?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/pressure?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
      apiRequest("/reports/summary/readmission?" + new URLSearchParams({ selected: fiscalSelected, ward_id: wardId, status: "all" })),
    ]).then(([occRes, turnoverRes, losRes, prodRes, prodFiscalRes, referRes, skillRes, hoursRes, pressureRes, readmitRes]) => {
      if (!active) return;
      const val = res => (res.status === "fulfilled" ? res.value : null);
      const occ = val(occRes);
      const turnover = val(turnoverRes);
      const los = val(losRes);
      const prod = val(prodRes);
      const prodFiscal = val(prodFiscalRes);
      const refer = val(referRes);
      const skill = val(skillRes);
      const hours = val(hoursRes);
      const pressure = val(pressureRes);
      const readmit = val(readmitRes);

      const occWard = occ?.wards?.find(w => w.ward_id === wardId) || null;
      const referTotalRow = refer?.rows?.find(row => row[1] === "รวม") || null;
      setState({
        loading: false,
        data: {
          occupancy: typeof occWard?.fiscal_year?.average === "number" ? occWard.fiscal_year.average : null,
          turnover: cellByColumn(turnover, turnover?.rows?.[0], "รวมปี"),
          los: cellByColumn(los, los?.rows?.[0], "เฉลี่ยปี"),
          productivity: cellByColumn(prod, prod?.rows?.[0], "รวมเดือน (%)"),
          productivityFiscal: cellByColumn(prodFiscal, prodFiscal?.rows?.[0], "รวมปี (%)"),
          referHours: cellByColumn(refer, referTotalRow, "ชม. ภาระงานส่งต่อเพิ่ม"),
          referPtTotal: cellByColumn(refer, referTotalRow, "รวมส่งต่อ PT"),
          skillMix: cellByColumn(skill, skill?.rows?.[0], "รวมปี"),
          nursingHours: cellByColumn(hours, hours?.rows?.[0], "รวมปี"),
          pressure: cellByColumn(pressure, pressure?.rows?.[0], "รวมปี"),
          readmission: cellByColumn(readmit, readmit?.rows?.[0], "รวมปี"),
        },
      });
    });

    return () => { active = false; };
  }, [wardId, month, fiscalYearCE, refreshKey]);

  if (!wardId || !fiscalYearBE) return null;

  const yearStr = String(fiscalYearBE);
  const fiscalLabel = formatFiscalYear(fiscalYearBE);
  const monthLabel = formatThaiMonth(month);

  const items = [
    {
      key: "occupancy",
      label: "อัตราการครองเตียง",
      period: fiscalLabel,
      value: state.data?.occupancy,
      suffix: "%",
      href: "/reports?" + new URLSearchParams({ kind: "occupancy", year: yearStr }),
    },
    {
      key: "turnover",
      label: "อัตราหมุนเวียนเตียง (Turnover)",
      period: fiscalLabel,
      value: state.data?.turnover,
      suffix: " ครั้ง/เตียง",
      href: "/reports?" + new URLSearchParams({ kind: "turnover", ward: wardId, year: yearStr }),
    },
    {
      key: "los",
      label: "วันนอนเฉลี่ย (LOS)",
      period: fiscalLabel,
      value: state.data?.los,
      suffix: " วัน",
      href: "/reports?" + new URLSearchParams({ kind: "los", ward: wardId, year: yearStr }),
    },
    {
      key: "productivity",
      label: "Productivity รายเดือน",
      period: monthLabel,
      value: state.data?.productivity,
      suffix: "%",
      href: "/reports?" + new URLSearchParams({ kind: "productivity", ward: wardId, month }),
    },
    {
      key: "productivity-fiscal",
      label: "Productivity รอบปีงบประมาณ",
      period: fiscalLabel,
      value: state.data?.productivityFiscal,
      suffix: "%",
      href: "/reports?" + new URLSearchParams({ kind: "productivity-fiscal", ward: wardId, year: yearStr }),
    },
    {
      key: "refer",
      label: "ภาระงานส่งต่อผู้ป่วย (Refer)",
      period: state.data?.referPtTotal != null ? `${monthLabel} · ส่งต่อ ${formatThaiNumber(state.data.referPtTotal)} ราย` : monthLabel,
      value: state.data?.referHours,
      suffix: " ชม.",
      href: "/reports?" + new URLSearchParams({ kind: "refer", ward: wardId, month, through: month }),
    },
    {
      key: "skill-mix",
      label: "การผสมผสานอัตรากำลัง (Skill Mix)",
      period: fiscalLabel,
      value: state.data?.skillMix,
      suffix: "%",
      href: "/reports?" + new URLSearchParams({ kind: "skill-mix", ward: wardId, year: yearStr }),
    },
    {
      key: "nursing-hours",
      label: "ชั่วโมงการพยาบาลต่อวันนอน",
      period: fiscalLabel,
      value: state.data?.nursingHours,
      suffix: " ชม.",
      href: "/reports?" + new URLSearchParams({ kind: "nursing-hours", ward: wardId, year: yearStr }),
    },
    {
      key: "pressure",
      label: "อัตราการเกิดแผลกดทับ",
      period: fiscalLabel,
      value: state.data?.pressure,
      suffix: " / 1,000 วันนอน",
      href: "/reports?" + new URLSearchParams({ kind: "pressure", ward: wardId, year: yearStr }),
    },
    {
      key: "readmission",
      label: "การกลับมารักษาซ้ำภายใน 28 วัน",
      period: fiscalLabel,
      value: state.data?.readmission,
      suffix: "%",
      href: "/reports?" + new URLSearchParams({ kind: "readmission", ward: wardId, year: yearStr }),
    },
  ];

  return (
    <Card
      className="indicators-kpi-overview"
      title="ภาพรวมตัวชี้วัดทั้งหมดของหอผู้ป่วย"
      description={`${wardName || "หอผู้ป่วยที่เลือก"} · กดที่แต่ละตัวชี้วัดเพื่อเปิดดูรายงานฉบับเต็ม`}
    >
      {state.loading && !state.data ? (
        <Skeleton label="กำลังโหลดภาพรวมตัวชี้วัด" lines={4} />
      ) : (
        <div className="indicators-kpi-grid">
          {items.map(item => (
            <a key={item.key} href={item.href} className="indicators-kpi-card">
              <span className="indicators-kpi-label">{item.label}</span>
              <strong className="indicators-kpi-value">
                {item.value == null ? "—" : formatThaiNumber(item.value, { digits: 2 }) + item.suffix}
              </strong>
              <span className="indicators-kpi-footer">
                <span className="ui-muted">{item.period}</span>
                <span className="indicators-kpi-link">ดูรายงาน <Icon name="arrow" /></span>
              </span>
            </a>
          ))}
        </div>
      )}
    </Card>
  );
}
