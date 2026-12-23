"""Tabular reports from the inpatient entry, pressure and readmission records."""
from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import groupby
from typing import Literal

from sqlalchemy import select

from app.models import DailyEntry, PressureDaily, ReadmissionMonthly, ShiftType, SpecialtyCount
from app.occupancy import EXCLUDED_LEGACY_WARD_CODES, fiscal_year_months
from app.schemas import COUNTER_FIELDS, SPECIALTY_CODES

ReportKind = Literal["daily", "daily-all", "monthly", "census-day", "census-month", "turnover", "los",
                     "productivity", "productivity-fiscal", "refer", "specialty", "skill-mix", "nursing-hours", "pressure", "pressure-detail", "readmission"]
ReportChannel = Literal["screen", "print", "excel"]
FISCAL = {"turnover", "los", "productivity-fiscal", "skill-mix", "nursing-hours", "pressure", "readmission"}
INDICATOR_FIELDS = {
    "pressure": ("stage2_4_cases", "at_risk_patient_days", 1000),
    "readmission": ("readmit_count", "discharge_count", 100),
}
PAID = ("home", "move_b", "send", "dead", "non_voluntary")
FLOWS = {"on": "คงพยาบาล", "in": "รับใหม่", "move": "รับย้าย", "home": "กลับบ้าน", "move_b": "ย้ายตึก",
         "send": "ส่งต่อ", "dead": "ตาย", "non_voluntary": "ไม่สมัครใจอยู่", "ad": "A&D Same day"}
FLOW_KEYS = [group + "_" + suffix for suffix in FLOWS for group in ("pt", "nb")]
STAFF = ["em_" + role for role in ("hn", "rn", "tn", "pn", "aid")]
TYPES = ["patient_type" + str(i) for i in range(5, 0, -1)]


def rate(numerator, denominator):
    return numerator / denominator if denominator else None


def month_end(day):
    return day.replace(day=monthrange(day.year, day.month)[1])


def php_round(value, digits=2):
    return float(Decimal(str(value)).quantize(Decimal(10) ** -digits, rounding=ROUND_HALF_UP))


def table(columns, rows, precisions=None):
    precisions = precisions or {}
    return {"columns": columns, "rows": [[php_round(cell, precisions.get(columns[i], 2)) if isinstance(cell, float) else cell for i,cell in enumerate(row)] for row in rows]}


def closing_count(entry, group):
    return (getattr(entry, group + "_on") + getattr(entry, group + "_in") + getattr(entry, group + "_move")
            - sum(getattr(entry, group + "_" + key) for key in PAID))


def summarize(entries, shifts, opening="night"):
    """Input is ordered by date and legacy shift. Opening balances are stocks, not flows."""
    counts = Counter()
    beds = {}
    first = {}
    last = {}
    for entry in entries:
        for key in COUNTER_FIELDS:
            counts[key] += getattr(entry, key)
        first.setdefault(entry.ward_id, entry)
        beds[entry.ward_id] = entry.amount_bed
        last[entry.ward_id] = entry
    for group in ("pt", "nb"):
        source = entries
        if opening == "night":
            source = [e for e in entries if shifts[e.shift_type_id].legacy_shift_id == 1]
        elif opening == "first":
            source = first.values()
        counts[group + "_on"] = sum(getattr(e, group + "_on") for e in source)
        paid = sum(counts[group + "_" + key] for key in PAID)
        received = counts[group + "_in"] + counts[group + "_move"]
        closing = counts[group + "_on"] + received - paid
        counts.update({group + "_paid": paid, group + "_received": received,
                       group + "_closing": closing, group + "_days": closing + counts[group + "_ad"]})
    counts["beds"] = sum(value or 0 for value in beds.values())
    counts["first"] = sum(e.pt_on for e in first.values())
    counts["last"] = sum(closing_count(e, "pt") for e in last.values())
    counts["first_night"] = sum(e.pt_on for e in entries if e.service_date.day == 1 and shifts[e.shift_type_id].legacy_shift_id == 1)
    counts["pt_nursing"] = counts["pt_on"] + counts["pt_received"]
    return counts


def census_report(kind, entries, shifts, wards, start, end, channel="screen"):
    census = kind.startswith("census-")
    type_keys = TYPES[1:] if census else TYPES
    nursing_keys = [] if census else ["pt_nursing"]
    common = FLOW_KEYS + ["pt_paid","nb_paid","pt_closing","nb_closing","pt_days","nb_days"] + nursing_keys + type_keys + STAFF
    labels = [FLOWS[suffix] + " " + group for suffix in FLOWS for group in ("PT","NB")]
    labels += ["รวมจำหน่าย PT","รวมจำหน่าย NB","คงเหลือ PT","คงเหลือ NB","Patient Day PT","Patient Day NB"] + (["รวมให้การพยาบาล PT"] if nursing_keys else [])
    staff_labels = [s[3:].upper() for s in STAFF]
    columns = ["หอผู้ป่วย","วันที่ / ช่วง","เวร"] + labels + ["ประเภท " + k[-1] for k in type_keys] + staff_labels
    columns += ["เตียง","เฉลี่ยนอน PT","เฉลี่ยนอน NB","ครองเตียง (%)","จำหน่ายต่อเตียง","ช่วงเตียงว่าง","สถานะ"]
    if census:
        columns += ["ยกมา PT","ยกไป PT","ชม. RN","ชม. บุคลากร","ผู้ให้บริการ","LOS"]
    rows = []
    census_days = (end - start).days + 1
    def append(name, period, label, group, days=1, opening="night", per_shift=False, status="", occupancy_beds=None, bed_rows=None, ward_row=False):
        c = summarize(group, shifts, opening)
        pd = c["pt_days"]
        avg = rate(pd, days)
        numerator = c["pt_closing"] if per_shift else avg
        uses_ward_snapshot = kind in {"daily", "monthly"}
        beds = (bed_rows if bed_rows is not None else group)[-1].amount_bed if uses_ward_snapshot else c["beds"]
        nb_average = rate(c["nb_days"], days)
        if kind == "census-day" and not ward_row:
            # The daily census total uses closing PT and the eligible bed base.
            numerator = c["pt_closing"]
            ratio_beds = occupancy_beds
        else:
            ratio_beds = beds
        occupancy_base = beds if occupancy_beds is None else occupancy_beds
        row = [name, period, label] + [c[k] for k in common] + [
            beds if uses_ward_snapshot else beds or None, avg, nb_average,
            rate(numerator * 100, occupancy_base),
            rate(c["pt_paid"], ratio_beds),
            rate(ratio_beds * days - pd, c["pt_paid"]) if ratio_beds else None, status]
        if census:
            row.extend([c["first"], c["last"], (c["em_hn"] + c["em_rn"]) * 8, sum(c[k] for k in STAFF[:4]) * 8,
                        sum(c[k] for k in STAFF[1:]), rate(pd, c["pt_received"])])
        rows.append(row)

    by_ward = defaultdict(list)
    for e in entries:
        by_ward[e.ward_id].append(e)
    if kind == "daily-all":
        fields = ["pt_on", "nb_on", "pt_received", "nb_received", "pt_paid", "nb_paid",
                  "pt_nursing", *TYPES, "pt_closing", "nb_closing", *STAFF]
        for wid, ward in wards.items():
            for entry in by_ward[wid]:
                counts = summarize([entry], shifts, "all")
                rows.append([ward.name, shifts[entry.shift_type_id].display_name,
                             *[counts[key] for key in fields]])
        if rows:
            # Opening is a stock. The earliest included shift contributes once per ward.
            counts = summarize(entries, shifts, "first")
            rows.append(["รวมทุกหอที่เลือก", "รวม", *[counts[key] for key in fields]])
        # report_day_all.php includes this column but never calculates a value.
        for row in rows:
            row.append(None)
        return table(["หอผู้ป่วย","เวร","คงพยาบาล PT","คงพยาบาล NB","รวมรับ PT","รวมรับ NB","รวมจำหน่าย PT",
                      "รวมจำหน่าย NB","รวมให้การพยาบาล PT", *["ประเภท " + k[-1] for k in TYPES],
                      "คงเหลือ PT","คงเหลือ NB", *staff_labels, "Productivity (%)"], rows)

    period = str(start) if start == end else f"{start} – {end}"
    for wid, ward in wards.items():
        group = by_ward[wid]
        if not group:
            continue
        name = ward.name
        if census:
            append(name, period, "รวม", group, census_days, ward_row=True)
            continue
        for day, day_iter in groupby(group, key=lambda e: e.service_date):
            daily = list(day_iter)
            for e in daily:
                label = "ยืนยันแล้ว" if e.status == "confirmed" else "รอยืนยัน"
                append(name, str(day), shifts[e.shift_type_id].display_name, [e], opening="all", per_shift=True, status=label)
            append(name, str(day), "รวมวัน", daily, opening="first")
        if kind == "monthly":
            days = len({e.service_date for e in group})
            for sid, shift in shifts.items():
                chunk = [e for e in group if e.shift_type_id == sid]
                if chunk:
                    # report_month.php uses the final bed count of the entire month for all three totals.
                    append(name, str(start)[:7], "รวมเวร" + shift.display_name, chunk, days, "all", bed_rows=group)
            append(name, str(start)[:7], "รวมเดือน", group, days)
    if census and entries:
        if kind == "census-month":
            for number in (1, 2):
                sub = [e for e in entries if wards[e.ward_id].report_group == number]
                if sub:
                    append(f"รวมหอกลุ่ม {number}", period, "รวม", sub, census_days)
            # As in the PHP combined monthly row, occupancy uses group 1 beds;
            # the bed column and discharge/bed metrics include both groups.
            beds = sum(items[-1].amount_bed or 0 for wid, items in by_ward.items()
                       if items and wards[wid].report_group == 1)
        else:
            beds = sum(items[-1].amount_bed or 0 for wid, items in by_ward.items()
                       if items and wards[wid].legacy_code not in EXCLUDED_LEGACY_WARD_CODES)
        append("รวมทุกหอที่เลือก", period, "รวม", entries, census_days, occupancy_beds=beds)
    return table(columns, rows, {"เฉลี่ยนอน PT": 3} if kind == "monthly" else None)


def indicator_counts(kind, records):
    if not records:
        return None
    numerator, denominator, _ = INDICATOR_FIELDS[kind]
    return {"numerator": sum(getattr(row, numerator) for row in records),
            "denominator": sum(getattr(row, denominator) for row in records)}


def indicator_rate(kind, counts):
    if counts is None:
        return None
    return rate(counts["numerator"] * INDICATOR_FIELDS[kind][2], counts["denominator"])


def fiscal_value(kind, records, shifts):
    if not records:
        return 0 if kind in {"skill-mix", "nursing-hours"} else None
    if kind in INDICATOR_FIELDS:
        return indicator_rate(kind, indicator_counts(kind, records))
    if kind == "turnover":
        # R06 uses the final filtered snapshot per ward, including a final NULL.
        # The caller may supply rows in import order instead of query order.
        latest = {}
        discharged = 0
        for row in records:
            discharged += sum(getattr(row, "pt_" + key) for key in PAID)
            key = (row.service_date, shifts[row.shift_type_id].legacy_shift_id)
            if row.ward_id not in latest or key > latest[row.ward_id][0]:
                latest[row.ward_id] = (key, row.amount_bed)
        return rate(discharged, sum(beds or 0 for _, beds in latest.values()))
    c = summarize(records, shifts)
    if kind == "los":
        return rate(c["pt_days"], c["first_night"] + c["pt_received"]) if c["pt_received"] else None
    # R11 and R12 display zero when the selected period has no denominator.
    if kind == "skill-mix":
        return rate((c["em_hn"] + c["em_rn"]) * 100, sum(c[k] for k in STAFF[:4])) or 0
    return rate(sum(c[k] for k in STAFF[1:]) * 7, c["pt_days"]) or 0


def fiscal_report(kind, records, shifts, wards, year):
    months = fiscal_year_months(year)
    previous = fiscal_year_months(year - 1)
    rows = []
    indicator_rows = []

    def append(name, group, ward_id=None):
        monthly = defaultdict(list)
        for r in group:
            d = r.reporting_month if kind == "readmission" else r.service_date
            monthly[d.year, d.month].append(r)
        if kind in INDICATOR_FIELDS:
            # A recorded zero denominator and a missing month share a null rate.
            counts = [indicator_counts(kind, monthly[m]) for m in months]
            counts.append(indicator_counts(kind, group))
            indicator_rows.append({"ward_id": ward_id, "counts": counts})
            rows.append([name, *(indicator_rate(kind, cell) for cell in counts)])
            return
        values = [fiscal_value(kind, monthly[m], shifts) for m in months]
        if kind == "turnover":
            total = sum(php_round(v or 0) for v in values)
            prev = [fiscal_value(kind, monthly[m], shifts) for m in previous]
            prior_total = sum(php_round(v or 0) for v in prev)
            comparison = prior_total / 12
            rows.append([name, *values, total, prior_total, comparison])
        elif kind == "los":
            rows.append([name, *values, rate(sum(v or 0 for v in values), sum(bool(monthly[m]) for m in months))])
        else:
            rows.append([name, *values, fiscal_value(kind, group, shifts)])
    by_ward = defaultdict(list)
    for r in records:
        by_ward[r.ward_id].append(r)
    for ward in wards.values():
        append(ward.name, by_ward[ward.id], ward.id)
    if wards:
        append("รวมทุกหอที่เลือก", records)
    columns = ["หอผู้ป่วย", *[f"{m:02}/{y+543}" for y,m in months], "เฉลี่ยปี" if kind == "los" else "รวมปี"]
    if kind == "turnover":
        columns.extend(["รวมปีก่อน", "เฉลี่ยต่อเดือนปีก่อน"])
    result = table(columns, rows)
    displayed_months = set(months) | (set(previous) if kind == "turnover" else set())
    result["has_data"] = bool(wards) and any(
        r.ward_id in wards
        and ((r.reporting_month if kind == "readmission" else r.service_date).year,
             (r.reporting_month if kind == "readmission" else r.service_date).month) in displayed_months
        for r in records
    )
    if kind in INDICATOR_FIELDS:
        result["indicator_rows"] = indicator_rows
    return result


REFER_WORKLOAD_HOURS = {
    "send_self": 0.0,
    "send_ambulance": 1.5,
    "send_intubated": 7.5,
}
REFER_WORKLOAD_FIELDS = tuple(f"pt_{key}" for key in REFER_WORKLOAD_HOURS)


def extra_refer_workload_hours(counts):
    return (
        (counts["pt_send_self"] or 0) * REFER_WORKLOAD_HOURS["send_self"]
        + (counts["pt_send_ambulance"] or 0) * REFER_WORKLOAD_HOURS["send_ambulance"]
        + (counts["pt_send_intubated"] or 0) * REFER_WORKLOAD_HOURS["send_intubated"]
    )


def productivity_monthly_weights(ward, channel="screen"):
    # Only the screen's monthly formula includes ward 28 in the exception.
    special = ward.legacy_code in {"12", "13"} or (channel == "screen" and ward.legacy_code == "28")
    top = 12 if special else 7.5
    return (top, top, 5.5, 3.5, 1.5)


def productivity_hours(counts, weights):
    staff_hours = 7 * sum(counts[key] for key in STAFF)
    workload = sum(counts[key] * weight for key, weight in zip(TYPES, weights))
    extra_refer_hours = extra_refer_workload_hours(counts)
    nursing_hours = (workload / 3.0) + extra_refer_hours
    return nursing_hours, staff_hours, workload, extra_refer_hours


def productivity_value(counts, weights):
    nursing_hours, staff_hours, workload, extra_refer_hours = productivity_hours(counts, weights)
    if not staff_hours:
        return 0
    if extra_refer_hours == 0:
        return workload * 100 / (3 * staff_hours)
    return (nursing_hours / staff_hours) * 100


def productivity_report(entries, shifts, wards, start, channel="screen"):
    """R09 uses three shifts even on incomplete days and seven hours per staff shift."""
    days = range(1, month_end(start).day + 1)
    daily = defaultdict(Counter)
    for entry in entries:
        counts = daily[entry.ward_id, entry.service_date.day]
        for key in (*TYPES, *STAFF, *REFER_WORKLOAD_FIELDS):
            counts[key] += getattr(entry, key, 0) or 0

    rows = []
    for ward in wards.values():
        monthly_weights = productivity_monthly_weights(ward, channel)
        daily_weights = (12, 7.5, 5.5, 3.5, 1.5) if channel == "screen" else monthly_weights
        month = Counter()
        row = [ward.name]
        for day in days:
            counts = daily[ward.id, day]
            month.update(counts)
            row.append(productivity_value(counts, daily_weights))
        row.append(productivity_value(month, monthly_weights))
        rows.append(row)
    result = table(["หอผู้ป่วย", *map(str, days), "รวมเดือน (%)"], rows)
    result["has_data"] = bool(wards) and any(entry.ward_id in wards for entry in entries)
    return result


def productivity_fiscal_report(entries, shifts, wards, year, channel="screen"):
    """Fiscal-year Productivity (Oct–Sep): each month and annual total use summed nursing hours / staff hours."""
    months = fiscal_year_months(year)
    displayed_months = set(months)
    monthly = defaultdict(Counter)
    for entry in entries:
        month_key = (entry.service_date.year, entry.service_date.month)
        if month_key not in displayed_months:
            continue
        counts = monthly[entry.ward_id, month_key]
        for key in (*TYPES, *STAFF, *REFER_WORKLOAD_FIELDS):
            counts[key] += getattr(entry, key, 0) or 0

    rows = []
    total_month_nursing = defaultdict(float)
    total_month_staff = defaultdict(int)
    total_year_nursing = 0.0
    total_year_staff = 0

    for ward in wards.values():
        weights = productivity_monthly_weights(ward, channel)
        year_counts = Counter()
        row = [ward.name]
        for month_key in months:
            counts = monthly[ward.id, month_key]
            year_counts.update(counts)
            nursing_hours, staff_hours, _, _ = productivity_hours(counts, weights)
            total_month_nursing[month_key] += nursing_hours
            total_month_staff[month_key] += staff_hours
            row.append(productivity_value(counts, weights))
        ward_year_nursing, ward_year_staff, _, _ = productivity_hours(year_counts, weights)
        total_year_nursing += ward_year_nursing
        total_year_staff += ward_year_staff
        row.append(productivity_value(year_counts, weights))
        rows.append(row)

    if len(wards) > 1:
        total_row = ["รวมทุกหอที่เลือก"]
        for month_key in months:
            staff_hours = total_month_staff[month_key]
            total_row.append((total_month_nursing[month_key] / staff_hours) * 100 if staff_hours else 0)
        total_row.append((total_year_nursing / total_year_staff) * 100 if total_year_staff else 0)
        rows.append(total_row)

    columns = ["หอผู้ป่วย", *[f"{m:02}/{y + 543}" for y, m in months], "รวมปี (%)"]
    result = table(columns, rows)
    result["has_data"] = bool(wards) and any(
        entry.ward_id in wards and (entry.service_date.year, entry.service_date.month) in displayed_months
        for entry in entries
    )
    return result


async def specialty_report(db, entries, shifts, wards, start, end):
    afternoon = [e.id for e in entries if shifts[e.shift_type_id].legacy_shift_id == 3]
    counts = defaultdict(Counter)
    # Chunk the IN predicate for multi-year ranges on asyncpg.
    for i in range(0, len(afternoon), 10000):
        for item in (await db.scalars(select(SpecialtyCount).where(SpecialtyCount.entry_id.in_(afternoon[i:i+10000])))):
            counts[item.entry_id][item.specialty_code, item.category_code] = item.count_value
    groups = defaultdict(list)
    single_month = start.replace(day=1) == end.replace(day=1)
    for e in entries:
        key = str(e.service_date) if single_month else str(e.service_date)[:7]
        groups[e.ward_id, key].append(e)
    rows = []
    totals = defaultdict(Counter)
    across = defaultdict(Counter)
    ward_order = {wid: i for i, wid in enumerate(wards)}
    for wid, period in sorted(groups, key=lambda key: (key[1], ward_order[key[0]])):
        group = groups[wid, period]
        latest = {}
        for entry in group:
            shift = shifts[entry.shift_type_id].legacy_shift_id
            if not single_month and shift != 3:
                continue
            day = entry.service_date
            if day not in latest or shift > latest[day][0]:
                latest[day] = (shift, entry)
        pt = sum(closing_count(entry, "pt") for _, entry in latest.values())
        nb = sum(closing_count(entry, "nb") for _, entry in latest.values())
        for category, label in (("n","สามัญ"), ("s","พิเศษ")):
            values = [sum(counts[e.id][code, category] for e in group) for code in SPECIALTY_CODES]
            rows.append([wards[wid].name, period, label, pt, nb, *values, sum(values)])
            # The specialty code "nb" and the NB closing balance are separate columns.
            counts_for_row = dict(zip(("pt_closing", "nb_closing", *SPECIALTY_CODES), (pt, nb, *values)))
            totals[wid, label].update(counts_for_row)
            across[period, label].update(counts_for_row)
    for wid, label in sorted(totals, key=lambda key: ward_order[key[0]]):
        c = totals[wid, label]
        rows.append([wards[wid].name, "รวม", label, c["pt_closing"], c["nb_closing"], *[c[k] for k in SPECIALTY_CODES], sum(c[k] for k in SPECIALTY_CODES)])
    if len(wards) > 1:
        grand = defaultdict(Counter)
        for (period,label), c in across.items():
            rows.append(["รวมทุกหอที่เลือก", period, label, c["pt_closing"], c["nb_closing"], *[c[k] for k in SPECIALTY_CODES], sum(c[k] for k in SPECIALTY_CODES)])
            grand[label].update(c)
        for label,c in grand.items():
            rows.append(["รวมทุกหอที่เลือก", "รวม", label, c["pt_closing"], c["nb_closing"], *[c[k] for k in SPECIALTY_CODES], sum(c[k] for k in SPECIALTY_CODES)])
    return table(["หอผู้ป่วย","ช่วงข้อมูล","ห้อง","คงเหลือ PT","คงเหลือ NB", *[s.upper() for s in SPECIALTY_CODES],"รวมสาขา"], rows)


REFER_REPORT_COLUMNS = [
    "หอผู้ป่วย",
    "ช่วงข้อมูล",
    "ไปเอง PT",
    "รถ รพ. PT",
    "ใส่ท่อ (วิกฤต) PT",
    "ยังไม่จำแนก PT",
    "รวมส่งต่อ PT",
    "ไปเอง NB",
    "รถ รพ. NB",
    "ใส่ท่อ (วิกฤต) NB",
    "ยังไม่จำแนก NB",
    "รวมส่งต่อ NB",
    "ชม. ภาระงานส่งต่อเพิ่ม",
]


def _refer_row(name, period, counts):
    return [
        name,
        period,
        counts["pt_send_self"],
        counts["pt_send_ambulance"],
        counts["pt_send_intubated"],
        counts["pt_unclassified"],
        counts["pt_send"],
        counts["nb_send_self"],
        counts["nb_send_ambulance"],
        counts["nb_send_intubated"],
        counts["nb_unclassified"],
        counts["nb_send"],
        extra_refer_workload_hours(counts),
    ]


def refer_report(entries, wards, start, end):
    """Referrals broken down by 3 subtypes, legacy unclassified remainder, and extra workload hours."""
    single_month = start.replace(day=1) == end.replace(day=1)
    by_ward = defaultdict(lambda: defaultdict(Counter))
    for entry in entries:
        if entry.ward_id not in wards:
            continue
        period_key = str(entry.service_date) if single_month else str(entry.service_date)[:7]
        counts = by_ward[entry.ward_id][period_key]
        for group in ("pt", "nb"):
            send = getattr(entry, f"{group}_send", 0) or 0
            send_self = getattr(entry, f"{group}_send_self", 0) or 0
            send_ambulance = getattr(entry, f"{group}_send_ambulance", 0) or 0
            send_intubated = getattr(entry, f"{group}_send_intubated", 0) or 0
            counts[f"{group}_send_self"] += send_self
            counts[f"{group}_send_ambulance"] += send_ambulance
            counts[f"{group}_send_intubated"] += send_intubated
            counts[f"{group}_unclassified"] += max(0, send - (send_self + send_ambulance + send_intubated))
            counts[f"{group}_send"] += send

    rows = []
    grand = Counter()
    for wid, ward in wards.items():
        periods = by_ward.get(wid)
        if not periods:
            continue
        ward_total = Counter()
        for period_key in sorted(periods):
            counts = periods[period_key]
            ward_total.update(counts)
            rows.append(_refer_row(ward.name, period_key, counts))
        rows.append(_refer_row(ward.name, "รวม", ward_total))
        grand.update(ward_total)

    if len(wards) > 1 and rows:
        rows.append(_refer_row("รวมทุกหอที่เลือก", "รวม", grand))

    result = table(REFER_REPORT_COLUMNS, rows)
    result["has_data"] = bool(wards) and any(entry.ward_id in wards for entry in entries)
    return result


async def build_report(db, kind, wards, selected, through, shift_id, status, channel="screen", bed_fallback_resolver=None):
    start, end = selected, selected
    if kind in FISCAL:
        start, end = date(selected.year-1,10,1), date(selected.year,9,30)
    elif kind in {"monthly","productivity","pressure-detail","specialty","census-month","refer"}:
        start = selected.replace(day=1)
        end = month_end(through if through and kind in {"specialty","census-month","refer"} else selected)

    model = {"pressure":PressureDaily, "pressure-detail":PressureDaily, "readmission":ReadmissionMonthly}.get(kind, DailyEntry)
    day = model.reporting_month if model is ReadmissionMonthly else model.service_date
    query_start = start.replace(year=start.year-1) if kind == "turnover" else start
    query = select(model).where(model.ward_id.in_(list(wards)), day.between(query_start, end))
    shifts = {}
    if model is DailyEntry:
        shifts = {s.id:s for s in await db.scalars(select(ShiftType).order_by(ShiftType.legacy_shift_id, ShiftType.id))}
        query = query.join(ShiftType).where(ShiftType.legacy_shift_id.in_((1,2,3)))
        if status != "all" and kind != "monthly":
            query = query.where(DailyEntry.status == status)
        if kind == "daily-all" and shift_id is not None:
            query = query.where(DailyEntry.shift_type_id == shift_id)
        query = query.order_by(day, ShiftType.legacy_shift_id, model.ward_id)
    else:
        query = query.order_by(day, model.ward_id)
    records = (await db.scalars(query)).all()
    if model is DailyEntry and bed_fallback_resolver is not None:
        records = bed_fallback_resolver(records)
    if model is DailyEntry and kind == "monthly" and status != "all":
        # The legacy monthly report filters the date list, then its inner
        # `ORDER BY ... AND i_status=...` leaves every shift on that date in.
        matching_days = {(e.ward_id, e.service_date) for e in records if e.status == status}
        records = [e for e in records if (e.ward_id, e.service_date) in matching_days]
    if kind == "productivity-fiscal":
        return productivity_fiscal_report(records, shifts, wards, selected.year, channel)
    if kind in FISCAL:
        return fiscal_report(kind, records, shifts, wards, selected.year)
    if kind == "pressure-detail":
        rows = []
        by_day = {(r.ward_id, r.service_date): r for r in records}
        for ward in wards.values():
            group = [r for r in records if r.ward_id == ward.id]
            for number in range(1, end.day + 1):
                day = start.replace(day=number)
                record = by_day.get((ward.id, day))
                rows.append([ward.name, str(day), record.stage2_4_cases if record else None,
                             record.at_risk_patient_days if record else None,
                             rate(record.stage2_4_cases * 1000, record.at_risk_patient_days) if record else None,
                             "บันทึกแล้ว" if record else "ยังไม่บันทึก"])
            cases = sum(r.stage2_4_cases for r in group) if group else None
            risk = sum(r.at_risk_patient_days for r in group) if group else None
            rows.append([ward.name, "รวมเดือน", cases, risk, rate(cases * 1000, risk) if group else None, "รวมเดือน"])
        if len(wards) > 1:
            cases, risk = sum(r.stage2_4_cases for r in records), sum(r.at_risk_patient_days for r in records)
            rows.append(["รวมทุกหอที่เลือก", "รวมเดือน", cases if records else None, risk if records else None,
                         rate(cases * 1000, risk) if records else None, "รวมเดือน"])
        result = table(["หอผู้ป่วย","วันที่","จำนวนครั้งระดับ 2–4","วันนอนผู้ป่วยเสี่ยง","อัตราต่อ 1,000 วันนอน","สถานะข้อมูล"], rows)
        result["has_data"] = bool(wards) and bool(records)
        return result
    if kind == "productivity":
        return productivity_report(records, shifts, wards, start, channel)
    if kind == "refer":
        return refer_report(records, wards, start, end)
    if kind == "specialty":
        result = await specialty_report(db, records, shifts, wards, start, end)
        result["has_data"] = bool(wards) and bool(records)
        return result
    result = census_report(kind, records, shifts, wards, start, end, channel)
    result["has_data"] = bool(wards) and bool(records)
    return result
