"""Service layer for Wave 3 Web SQL Import & Staging workflow.

Handles:
- Storing parsed SQL rows into PostgreSQL staging tables (never executing SQL dumps)
- Validating staged rows against live master data and existing production records
- Inline editing of staged rows with instant re-validation
- Side-by-side duplicate comparison against live production DB or duplicate in-file rows
- Selective skip, bulk skip-errors, and restore with automatic re-validation
- Transactional commit of valid rows only into production tables with audit trail
- Full batch cancellation (clearing staged rows without touching production)
- UTF-8 BOM CSV error report export
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import uuid
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    ANNOUNCEMENT_TITLE_MAX_LENGTH,
    Announcement,
    DailyEntry,
    LegacyConfirmationRecord,
    LegacyImportIssue,
    LegacyKeyMap,
    MigrationBatch,
    PressureDaily,
    ReadmissionMonthly,
    ShiftType,
    SpecialtyCount,
    SqlImportBatch,
    SqlImportStagingRow,
    SubmissionEvent,
    User,
    Ward,
)
from app.schemas import COUNTER_FIELDS, SPECIALTY_CODES
from app.sql_import_parser import (
    FORBIDDEN_CREDENTIAL_FIELDS,
    SPLIT_FIELDS,
    SUPPORTED_TABLES,
    TABLE_LABELS_TH,
    get_editable_fields_for_table,
    parse_sql_dump,
)

SOURCE_SYSTEM = "legacy_inpatient"
BANGKOK_TZ = timezone(timedelta(hours=7))
NULL_TOKENS = frozenset({"", "NULL", "null", r"\N"})
MISSING_TIME_TOKENS = NULL_TOKENS | frozenset({"0000-00-00", "0000-00-00 00:00:00"})
SHIFT_NAMES_TH = {1: "ดึก", 2: "เช้า", 3: "บ่าย"}

TABLE_COMMIT_ORDER: dict[str, int] = {
    "data_all": 1,
    "data_split_patient": 2,
    "pressure": 3,
    "readmit": 4,
    "tb_news": 5,
    "data_confirm": 6,
}

STATUS_LABELS_TH: dict[str, str] = {
    "pending": "รอตรวจสอบ",
    "valid": "ถูกต้องพร้อมนำเข้า",
    "error": "ข้อมูลผิดพลาด",
    "duplicate": "ข้อมูลซ้ำ",
    "skipped": "ข้ามแล้ว",
    "imported": "นำเข้าแล้ว",
}


def _clean_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _is_null(value: Any) -> bool:
    return _clean_str(value) in NULL_TOKENS


def _parse_iso_date(raw: str, field_name: str, errors: list[dict[str, str]], *, allow_blank: bool = False) -> date | None:
    val = raw.strip()
    if val in NULL_TOKENS or val == "0000-00-00":
        if allow_blank:
            return None
        errors.append({
            "field": field_name,
            "code": "missing_date",
            "message": f"ไม่พบวันที่ในช่อง {field_name}",
        })
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
        errors.append({
            "field": field_name,
            "code": "date_not_iso_gregorian",
            "message": f"รูปแบบวันที่ '{val}' ไม่ถูกต้อง ต้องเป็น ค.ศ. YYYY-MM-DD",
        })
        return None
    year = int(val[:4])
    if year >= 2400:
        errors.append({
            "field": field_name,
            "code": "buddhist_era_date_detected",
            "message": f"ปี {year} อาจเป็นปี พ.ศ. กรุณาแก้ไขเป็นปี ค.ศ. ({year - 543}{val[4:]})",
        })
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        errors.append({
            "field": field_name,
            "code": "invalid_calendar_date",
            "message": f"วันที่ '{val}' ไม่มีอยู่จริงในปฏิทิน",
        })
        return None


def _parse_nonneg_int(raw: str, field_name: str, errors: list[dict[str, str]], *, label: str | None = None) -> int | None:
    val = raw.strip()
    display = label or field_name
    if val in NULL_TOKENS:
        errors.append({
            "field": field_name,
            "code": "blank_numeric_field",
            "message": f"ช่อง {display} ห้ามว่าง (ต้องระบุจำนวนเต็มตั้งแต่ 0 ขึ้นไป)",
        })
        return None
    if val.startswith("-"):
        errors.append({
            "field": field_name,
            "code": "negative_number",
            "message": f"ช่อง {display} มีค่าติดลบ ({val}) ต้องตั้งแต่ 0 ขึ้นไป",
        })
        return None
    if not val.isdecimal() or len(val) > 10 or int(val) > 2147483647:
        errors.append({
            "field": field_name,
            "code": "invalid_integer",
            "message": f"ช่อง {display} มีค่า '{val}' ที่ไม่ใช่จำนวนเต็มที่ถูกต้อง",
        })
        return None
    return int(val)


def _parse_timestamp(raw: str) -> datetime | None:
    val = raw.strip()
    if val in MISSING_TIME_TOKENS:
        return None
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2})?",
        val,
    ):
        raise ValueError("invalid_timestamp")
    parsed = datetime.fromisoformat(val)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=BANGKOK_TZ)
    return parsed


def _business_key_hash(source_table: str, *parts: object) -> str:
    joined = "|".join(str(p) for p in parts)
    return hashlib.sha256(f"{SOURCE_SYSTEM}|{source_table}|{joined}".encode("utf-8")).hexdigest()


def _confirm_row_hash(data: dict[str, Any], ordinal: int) -> str:
    canonical = json.dumps(
        {k: _clean_str(data.get(k)) for k in ("ward", "idate", "wage_type_id", "cdate", "cuser")},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(f"data_confirm|{canonical}|{ordinal}".encode("utf-8")).hexdigest()


def _composite_target_uuid(target_table: str, ward_id: uuid.UUID, key_date: date) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_OID, f"{target_table}|{ward_id}|{key_date.isoformat()}")


def _format_db_daily_entry(entry: DailyEntry, ward_code: str, shift_legacy_id: int | None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "ward": ward_code,
        "idate": entry.service_date.isoformat(),
        "wage_type_id": str(shift_legacy_id) if shift_legacy_id is not None else str(entry.shift_type_id),
        "amount_bed": str(entry.amount_bed) if entry.amount_bed is not None else "",
        "i_status": "1" if entry.status == "confirmed" else "0",
    }
    for field in COUNTER_FIELDS:
        out[field] = str(getattr(entry, field))
    out["last_date"] = entry.legacy_updated_at.isoformat() if entry.legacy_updated_at else (
        entry.updated_at.isoformat() if entry.updated_at else ""
    )
    return out


def _compute_diff_fields(source_table: str, staged: dict[str, Any], existing: dict[str, Any]) -> list[str]:
    diffs: list[str] = []
    for meta in get_editable_fields_for_table(source_table):
        field = meta["field"]
        if field in ("last_date", "user_update"):
            continue
        s_val = _clean_str(staged.get(field))
        e_val = _clean_str(existing.get(field))
        if field == "i_status":
            s_val = "1" if s_val == "1" else "0"
            e_val = "1" if e_val == "1" else "0"
        if s_val != e_val:
            diffs.append(field)
    return diffs


async def create_staging_batch_from_sql(
    db: AsyncSession,
    *,
    filename: str,
    raw_bytes: bytes,
    actor: User,
) -> SqlImportBatch:
    """Parse an uploaded .sql file safely, stage rows in PostgreSQL, and run initial validation."""
    parsed = parse_sql_dump(raw_bytes)
    safe_filename = re.sub(r"[^\w.\-ก-๙ ()]+", "_", filename.strip())[:255] or "upload.sql"

    batch = SqlImportBatch(
        filename=safe_filename,
        file_checksum=parsed.checksum,
        file_size_bytes=parsed.file_size_bytes,
        status="uploaded",
        total_rows=len(parsed.rows),
        ignored_tables={
            "tables": parsed.ignored_tables,
            "encoding": parsed.encoding_detected,
            "skipped_statements": parsed.skipped_statements,
            "file_warnings": parsed.file_warnings,
        },
        created_by=actor.id,
    )
    db.add(batch)
    await db.flush()

    staging_rows = [
        SqlImportStagingRow(
            batch_id=batch.id,
            row_index=row.row_index,
            source_table=row.source_table,
            status="pending",
            raw_data=row.data,
            edited_data=dict(row.data),
            errors=[],
            warnings=list(row.parse_warnings),
            is_edited=False,
        )
        for row in parsed.rows
    ]
    db.add_all(staging_rows)
    await db.flush()

    await validate_batch(db, batch)
    await db.commit()
    await db.refresh(batch)
    return batch


async def validate_batch(db: AsyncSession, batch: SqlImportBatch) -> SqlImportBatch:
    """Validate all non-skipped, non-imported rows in a staging batch against live PostgreSQL data."""
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")

    rows = (
        await db.scalars(
            select(SqlImportStagingRow)
            .where(SqlImportStagingRow.batch_id == batch.id)
            .order_by(SqlImportStagingRow.row_index)
        )
    ).all()

    wards = (await db.scalars(select(Ward))).all()
    wards_by_legacy = {w.legacy_code: w for w in wards if w.legacy_code}
    wards_by_id = {w.id: w for w in wards}

    shifts = (await db.scalars(select(ShiftType))).all()
    shifts_by_legacy = {s.legacy_shift_id: s for s in shifts if s.legacy_shift_id is not None}
    shifts_by_id = {s.id: s for s in shifts}
    afternoon_shift = shifts_by_legacy.get(3)

    # Pre-fetch existing production keys for fast, accurate duplicate checks
    existing_entries_list = (await db.scalars(select(DailyEntry))).all()
    existing_entries: dict[tuple[uuid.UUID, date, int], DailyEntry] = {
        (e.ward_id, e.service_date, e.shift_type_id): e for e in existing_entries_list
    }

    existing_specialties_by_entry: dict[uuid.UUID, dict[tuple[str, str], int]] = {}
    for sc in (await db.scalars(select(SpecialtyCount))).all():
        existing_specialties_by_entry.setdefault(sc.entry_id, {})[(sc.specialty_code, sc.category_code)] = sc.count_value

    existing_pressure: dict[tuple[uuid.UUID, date], PressureDaily] = {
        (p.ward_id, p.service_date): p for p in (await db.scalars(select(PressureDaily))).all()
    }
    existing_readmit: dict[tuple[uuid.UUID, date], ReadmissionMonthly] = {
        (r.ward_id, r.reporting_month): r for r in (await db.scalars(select(ReadmissionMonthly))).all()
    }
    existing_key_maps: dict[tuple[str, str], LegacyKeyMap] = {
        (km.source_table, km.source_key_hash): km
        for km in (
            await db.scalars(select(LegacyKeyMap).where(LegacyKeyMap.source_system == SOURCE_SYSTEM))
        ).all()
    }
    existing_announcements: dict[uuid.UUID, Announcement] = {
        a.id: a for a in (await db.scalars(select(Announcement))).all()
    }
    existing_confirm_hashes: set[str] = set(
        (await db.scalars(select(LegacyConfirmationRecord.source_row_hash))).all()
    )

    # First pass: validate data_all rows to know which afternoon entries will exist in this batch
    staged_afternoon_keys: set[tuple[uuid.UUID, date]] = set()
    seen_business_keys: dict[tuple[str, str], SqlImportStagingRow] = {}
    confirm_ordinals: Counter[str] = Counter()

    # Sort validation order so data_all runs before data_split_patient
    ordered_rows = sorted(rows, key=lambda r: (TABLE_COMMIT_ORDER.get(r.source_table, 99), r.row_index))

    for row in ordered_rows:
        if row.status in ("skipped", "imported"):
            if row.status == "imported" and row.source_table == "data_all":
                ward_obj = wards_by_legacy.get(_clean_str(row.edited_data.get("ward")))
                if ward_obj and _clean_str(row.edited_data.get("wage_type_id")) == "3":
                    try:
                        staged_afternoon_keys.add((ward_obj.id, date.fromisoformat(_clean_str(row.edited_data.get("idate")))))
                    except ValueError:
                        pass
            continue

        data = row.edited_data or {}
        errors: list[dict[str, str]] = []
        warnings: list[dict[str, str]] = []
        duplicate_info: dict[str, Any] | None = None
        business_key: str | None = None
        source_hash: str | None = None

        # Preserve any structural parse warnings from raw import if row has not been edited
        if not row.is_edited and row.warnings:
            for w in row.warnings:
                if w.get("code") == "column_count_mismatch":
                    warnings.append(w)

        table = row.source_table

        if table == "data_all":
            ward_code = _clean_str(data.get("ward"))
            raw_date = _clean_str(data.get("idate"))
            raw_shift = _clean_str(data.get("wage_type_id"))
            shift_label = SHIFT_NAMES_TH.get(int(raw_shift), raw_shift) if raw_shift.isdecimal() else raw_shift
            business_key = f"หอ {ward_code or '—'} | {raw_date or '—'} | เวร {shift_label or '—'}"

            ward = None
            if _is_null(ward_code):
                errors.append({"field": "ward", "code": "missing_ward_code", "message": "ไม่พบรหัสหอผู้ป่วย (ward)"})
            else:
                ward = wards_by_legacy.get(ward_code)
                if not ward or not ward.is_active:
                    errors.append({
                        "field": "ward",
                        "code": "ward_mapping_missing_or_inactive",
                        "message": f"ไม่พบหอผู้ป่วยรหัสเดิม '{ward_code}' หรือหอผู้ป่วยถูกปิดใช้งาน",
                    })

            service_date = _parse_iso_date(raw_date, "idate", errors)

            shift = None
            legacy_shift_id = None
            if not raw_shift.isdecimal() or len(raw_shift) > 5 or not 1 <= int(raw_shift) <= 32767:
                errors.append({
                    "field": "wage_type_id",
                    "code": "invalid_legacy_shift_id",
                    "message": f"รหัสเวร '{raw_shift}' ไม่ถูกต้อง (ต้องเป็น 1=ดึก, 2=เช้า, 3=บ่าย)",
                })
            else:
                legacy_shift_id = int(raw_shift)
                shift = shifts_by_legacy.get(legacy_shift_id)
                if not shift or not shift.is_active:
                    errors.append({
                        "field": "wage_type_id",
                        "code": "shift_mapping_missing_or_inactive",
                        "message": f"ไม่พบประเภทเวรรหัสเดิม '{legacy_shift_id}' หรือเวรถูกปิดใช้งาน",
                    })

            raw_bed = _clean_str(data.get("amount_bed"))
            if not _is_null(raw_bed):
                if raw_bed.startswith("-") or not raw_bed.isdecimal() or int(raw_bed) <= 0 or int(raw_bed) > 2147483647:
                    errors.append({
                        "field": "amount_bed",
                        "code": "invalid_amount_bed",
                        "message": f"จำนวนเตียง '{raw_bed}' ต้องเป็นจำนวนเต็มมากกว่า 0 (หรือปล่อยว่าง)",
                    })

            parsed_counts: dict[str, int] = {}
            for field in COUNTER_FIELDS:
                val = _parse_nonneg_int(_clean_str(data.get(field)), field, errors)
                if val is not None:
                    parsed_counts[field] = val

            raw_status = _clean_str(data.get("i_status"))
            if raw_status not in NULL_TOKENS and raw_status not in ("0", "1"):
                errors.append({
                    "field": "i_status",
                    "code": "invalid_legacy_confirmation_status",
                    "message": f"สถานะยืนยัน i_status='{raw_status}' ไม่ถูกต้อง (ต้องเป็น 0, 1 หรือว่าง)",
                })

            raw_last_date = _clean_str(data.get("last_date"))
            if raw_last_date not in MISSING_TIME_TOKENS:
                try:
                    _parse_timestamp(raw_last_date)
                except ValueError:
                    errors.append({
                        "field": "last_date",
                        "code": "invalid_last_date",
                        "message": f"รูปแบบวันเวลาแก้ไขเดิม '{raw_last_date}' ไม่ถูกต้อง",
                    })

            # Check closing census balance warning (non-blocking if legacy allowed, or inform admin)
            if all(k in parsed_counts for k in ("pt_on", "pt_in", "pt_move", "pt_home", "pt_move_b", "pt_send", "pt_dead", "pt_non_voluntary")):
                pt_close = (
                    parsed_counts["pt_on"] + parsed_counts["pt_in"] + parsed_counts["pt_move"]
                    - parsed_counts["pt_home"] - parsed_counts["pt_move_b"] - parsed_counts["pt_send"]
                    - parsed_counts["pt_dead"] - parsed_counts["pt_non_voluntary"]
                )
                if pt_close < 0:
                    errors.append({
                        "field": "pt_on",
                        "code": "negative_pt_closing",
                        "message": f"ยอดคงพยาบาล PT คำนวณได้ติดลบ ({pt_close}) กรุณาตรวจสอบตัวเลขรับเข้า/จำหน่าย",
                    })
            if all(k in parsed_counts for k in ("nb_on", "nb_in", "nb_move", "nb_home", "nb_move_b", "nb_send", "nb_dead", "nb_non_voluntary")):
                nb_close = (
                    parsed_counts["nb_on"] + parsed_counts["nb_in"] + parsed_counts["nb_move"]
                    - parsed_counts["nb_home"] - parsed_counts["nb_move_b"] - parsed_counts["nb_send"]
                    - parsed_counts["nb_dead"] - parsed_counts["nb_non_voluntary"]
                )
                if nb_close < 0:
                    errors.append({
                        "field": "nb_on",
                        "code": "negative_nb_closing",
                        "message": f"ยอดคงพยาบาล NB คำนวณได้ติดลบ ({nb_close}) กรุณาตรวจสอบตัวเลขทารก",
                    })

            if ward and service_date and legacy_shift_id is not None:
                source_hash = _business_key_hash("data_all", ward_code, service_date.isoformat(), legacy_shift_id)
                dedupe_key = ("data_all", source_hash)
                if not errors:
                    if dedupe_key in seen_business_keys:
                        first_row = seen_business_keys[dedupe_key]
                        diffs = _compute_diff_fields("data_all", data, first_row.edited_data)
                        duplicate_info = {
                            "conflict_type": "duplicate_in_file",
                            "summary": f"ซ้ำกับแถวที่ {first_row.row_index} ในไฟล์เดียวกัน ({business_key})",
                            "existing_row_index": first_row.row_index,
                            "existing_id": str(first_row.id),
                            "existing_data": first_row.edited_data,
                            "diff_fields": diffs,
                        }
                    else:
                        seen_business_keys[dedupe_key] = row
                        existing = existing_entries.get((ward.id, service_date, shift.id)) if shift else None
                        mapped = existing_key_maps.get(("data_all", source_hash))
                        if existing is not None or mapped is not None:
                            if existing is not None:
                                existing_dict = _format_db_daily_entry(
                                    existing,
                                    wards_by_id[existing.ward_id].legacy_code or ward_code,
                                    shifts_by_id[existing.shift_type_id].legacy_shift_id,
                                )
                                diffs = _compute_diff_fields("data_all", data, existing_dict)
                                duplicate_info = {
                                    "conflict_type": "existing_in_db",
                                    "summary": f"มีรายการหอ {ward.name} วันที่ {service_date.isoformat()} เวร{shift.display_name} อยู่ในระบบแล้ว",
                                    "existing_id": str(existing.id),
                                    "existing_status": existing.status,
                                    "existing_data": existing_dict,
                                    "diff_fields": diffs,
                                }
                            else:
                                duplicate_info = {
                                    "conflict_type": "existing_in_db",
                                    "summary": "คีย์ข้อมูลนี้เคยถูกนำเข้าและบันทึกใน legacy_key_map แล้ว",
                                    "existing_id": str(mapped.target_id),
                                    "existing_data": {},
                                    "diff_fields": [],
                                }
                        elif legacy_shift_id == 3:
                            staged_afternoon_keys.add((ward.id, service_date))

        elif table == "data_split_patient":
            ward_code = _clean_str(data.get("ward"))
            raw_date = _clean_str(data.get("idate"))
            business_key = f"หอ {ward_code or '—'} | {raw_date or '—'} | แยกสาขา"

            ward = None
            if _is_null(ward_code):
                errors.append({"field": "ward", "code": "missing_ward_code", "message": "ไม่พบรหัสหอผู้ป่วย (ward)"})
            else:
                ward = wards_by_legacy.get(ward_code)
                if not ward or not ward.is_active:
                    errors.append({
                        "field": "ward",
                        "code": "ward_mapping_missing_or_inactive",
                        "message": f"ไม่พบหอผู้ป่วยรหัสเดิม '{ward_code}' หรือหอผู้ป่วยถูกปิดใช้งาน",
                    })

            service_date = _parse_iso_date(raw_date, "idate", errors)
            for field in SPLIT_FIELDS:
                _parse_nonneg_int(_clean_str(data.get(field)), field, errors)

            if ward and service_date:
                if not afternoon_shift or not afternoon_shift.is_active:
                    errors.append({
                        "field": "ward",
                        "code": "shift_mapping_missing_or_inactive",
                        "message": "ไม่พบประเภทเวรบ่าย (legacy_shift_id=3) ในระบบ",
                    })
                else:
                    existing_afternoon = existing_entries.get((ward.id, service_date, afternoon_shift.id))
                    has_staged_afternoon = (ward.id, service_date) in staged_afternoon_keys
                    if existing_afternoon is None and not has_staged_afternoon:
                        errors.append({
                            "field": "idate",
                            "code": "afternoon_entry_not_found",
                            "message": f"ไม่พบข้อมูลเวรบ่ายของหอ {ward.name} วันที่ {service_date.isoformat()} ทั้งในระบบและในไฟล์นี้",
                        })

                source_hash = _business_key_hash("data_split_patient", ward_code, service_date.isoformat())
                dedupe_key = ("data_split_patient", source_hash)
                if not errors:
                    if dedupe_key in seen_business_keys:
                        first_row = seen_business_keys[dedupe_key]
                        diffs = _compute_diff_fields("data_split_patient", data, first_row.edited_data)
                        duplicate_info = {
                            "conflict_type": "duplicate_in_file",
                            "summary": f"ซ้ำกับแถวที่ {first_row.row_index} ในไฟล์เดียวกัน ({business_key})",
                            "existing_row_index": first_row.row_index,
                            "existing_id": str(first_row.id),
                            "existing_data": first_row.edited_data,
                            "diff_fields": diffs,
                        }
                    else:
                        seen_business_keys[dedupe_key] = row
                        existing_afternoon = existing_entries.get((ward.id, service_date, afternoon_shift.id)) if afternoon_shift else None
                        existing_spec = existing_specialties_by_entry.get(existing_afternoon.id) if existing_afternoon else None
                        if existing_spec or ("data_split_patient", source_hash) in existing_key_maps:
                            existing_dict = {"ward": ward_code, "idate": service_date.isoformat()}
                            for code in SPECIALTY_CODES:
                                for cat in ("n", "s"):
                                    existing_dict[f"{code}_{cat}"] = str((existing_spec or {}).get((code, cat), 0))
                            diffs = _compute_diff_fields("data_split_patient", data, existing_dict)
                            duplicate_info = {
                                "conflict_type": "existing_in_db",
                                "summary": f"มีข้อมูลแยกสาขาของหอ {ward.name} วันที่ {service_date.isoformat()} อยู่ในระบบแล้ว",
                                "existing_id": str(existing_afternoon.id) if existing_afternoon else None,
                                "existing_data": existing_dict,
                                "diff_fields": diffs,
                            }

        elif table == "pressure":
            ward_code = _clean_str(data.get("ward"))
            raw_date = _clean_str(data.get("idate"))
            business_key = f"หอ {ward_code or '—'} | {raw_date or '—'} | แผลกดทับ"

            ward = None
            if _is_null(ward_code):
                errors.append({"field": "ward", "code": "missing_ward_code", "message": "ไม่พบรหัสหอผู้ป่วย (ward)"})
            else:
                ward = wards_by_legacy.get(ward_code)
                if not ward or not ward.is_active:
                    errors.append({
                        "field": "ward",
                        "code": "ward_mapping_missing_or_inactive",
                        "message": f"ไม่พบหอผู้ป่วยรหัสเดิม '{ward_code}' หรือหอผู้ป่วยถูกปิดใช้งาน",
                    })
            service_date = _parse_iso_date(raw_date, "idate", errors)
            _parse_nonneg_int(_clean_str(data.get("do_pressure")), "do_pressure", errors, label="จำนวนครั้งแผลกดทับ")
            _parse_nonneg_int(_clean_str(data.get("risk_pressure")), "risk_pressure", errors, label="วันนอนผู้ป่วยเสี่ยง")

            if ward and service_date:
                source_hash = _business_key_hash("pressure", ward_code, service_date.isoformat())
                dedupe_key = ("pressure", source_hash)
                if not errors:
                    if dedupe_key in seen_business_keys:
                        first_row = seen_business_keys[dedupe_key]
                        duplicate_info = {
                            "conflict_type": "duplicate_in_file",
                            "summary": f"ซ้ำกับแถวที่ {first_row.row_index} ในไฟล์เดียวกัน ({business_key})",
                            "existing_row_index": first_row.row_index,
                            "existing_id": str(first_row.id),
                            "existing_data": first_row.edited_data,
                            "diff_fields": _compute_diff_fields("pressure", data, first_row.edited_data),
                        }
                    else:
                        seen_business_keys[dedupe_key] = row
                        existing = existing_pressure.get((ward.id, service_date))
                        if existing is not None or ("pressure", source_hash) in existing_key_maps:
                            existing_dict = {
                                "ward": ward_code,
                                "idate": service_date.isoformat(),
                                "do_pressure": str(existing.stage2_4_cases) if existing else "",
                                "risk_pressure": str(existing.at_risk_patient_days) if existing else "",
                            }
                            duplicate_info = {
                                "conflict_type": "existing_in_db",
                                "summary": f"มีข้อมูลแผลกดทับหอ {ward.name} วันที่ {service_date.isoformat()} อยู่ในระบบแล้ว",
                                "existing_id": f"{ward.id}:{service_date.isoformat()}",
                                "existing_data": existing_dict,
                                "diff_fields": _compute_diff_fields("pressure", data, existing_dict),
                            }

        elif table == "readmit":
            ward_code = _clean_str(data.get("ward"))
            raw_month = _clean_str(data.get("month1"))
            raw_idate = _clean_str(data.get("idate"))
            business_key = f"หอ {ward_code or '—'} | เดือน {raw_month or '—'} | กลับมารักษาซ้ำ"

            ward = None
            if _is_null(ward_code):
                errors.append({"field": "ward", "code": "missing_ward_code", "message": "ไม่พบรหัสหอผู้ป่วย (ward)"})
            else:
                ward = wards_by_legacy.get(ward_code)
                if not ward or not ward.is_active:
                    errors.append({
                        "field": "ward",
                        "code": "ward_mapping_missing_or_inactive",
                        "message": f"ไม่พบหอผู้ป่วยรหัสเดิม '{ward_code}' หรือหอผู้ป่วยถูกปิดใช้งาน",
                    })

            reporting_month = None
            if not re.fullmatch(r"\d{4}-\d{2}", raw_month):
                errors.append({
                    "field": "month1",
                    "code": "invalid_reporting_month",
                    "message": f"รูปแบบเดือนรายงาน '{raw_month}' ไม่ถูกต้อง ต้องเป็น ค.ศ. YYYY-MM",
                })
            else:
                yr = int(raw_month[:4])
                if yr >= 2400:
                    errors.append({
                        "field": "month1",
                        "code": "buddhist_era_month_detected",
                        "message": f"ปี {yr} อาจเป็นปี พ.ศ. กรุณาแก้ไขเป็น ค.ศ. ({yr - 543}{raw_month[4:]})",
                    })
                else:
                    try:
                        reporting_month = date.fromisoformat(f"{raw_month}-01")
                    except ValueError:
                        errors.append({
                            "field": "month1",
                            "code": "invalid_reporting_month",
                            "message": f"เดือนรายงาน '{raw_month}' ไม่ถูกต้อง",
                        })

            if raw_idate in NULL_TOKENS or raw_idate == "0000-00-00":
                warnings.append({
                    "field": "idate",
                    "code": "readmit_idate_missing",
                    "message": "ไม่มีวันที่บันทึกเดิม (idate) จะคงค่า legacy_service_date เป็นว่าง",
                })
            else:
                _parse_iso_date(raw_idate, "idate", errors)

            _parse_nonneg_int(_clean_str(data.get("readmit_amount")), "readmit_amount", errors, label="จำนวนกลับมารักษาซ้ำ")
            _parse_nonneg_int(_clean_str(data.get("discharge_amount")), "discharge_amount", errors, label="จำนวนจำหน่าย")

            if ward and reporting_month:
                source_hash = _business_key_hash("readmit", ward_code, raw_month)
                dedupe_key = ("readmit", source_hash)
                if not errors:
                    if dedupe_key in seen_business_keys:
                        first_row = seen_business_keys[dedupe_key]
                        duplicate_info = {
                            "conflict_type": "duplicate_in_file",
                            "summary": f"ซ้ำกับแถวที่ {first_row.row_index} ในไฟล์เดียวกัน ({business_key})",
                            "existing_row_index": first_row.row_index,
                            "existing_id": str(first_row.id),
                            "existing_data": first_row.edited_data,
                            "diff_fields": _compute_diff_fields("readmit", data, first_row.edited_data),
                        }
                    else:
                        seen_business_keys[dedupe_key] = row
                        existing = existing_readmit.get((ward.id, reporting_month))
                        if existing is not None or ("readmit", source_hash) in existing_key_maps:
                            existing_dict = {
                                "ward": ward_code,
                                "month1": raw_month,
                                "idate": existing.legacy_service_date.isoformat() if existing and existing.legacy_service_date else "",
                                "readmit_amount": str(existing.readmit_count) if existing else "",
                                "discharge_amount": str(existing.discharge_count) if existing else "",
                            }
                            duplicate_info = {
                                "conflict_type": "existing_in_db",
                                "summary": f"มีข้อมูลกลับมารักษาซ้ำหอ {ward.name} เดือน {raw_month} อยู่ในระบบแล้ว",
                                "existing_id": f"{ward.id}:{reporting_month.isoformat()}",
                                "existing_data": existing_dict,
                                "diff_fields": _compute_diff_fields("readmit", data, existing_dict),
                            }

        elif table == "tb_news":
            raw_id = _clean_str(data.get("id"))
            title = _clean_str(data.get("title_news"))
            detail = _clean_str(data.get("detail_news"))
            raw_status = _clean_str(data.get("status_news"))
            raw_date = _clean_str(data.get("date_news"))
            raw_time = _clean_str(data.get("time_news"))
            business_key = f"ข่าว #{raw_id or '—'} | {(title[:40] + '…') if len(title) > 40 else (title or '—')}"

            legacy_id = None
            if not raw_id.isdecimal() or len(raw_id) > 10 or not 1 <= int(raw_id) <= 2147483647:
                errors.append({"field": "id", "code": "invalid_news_id", "message": f"รหัสข่าวเดิม '{raw_id}' ต้องเป็นจำนวนเต็มบวก"})
            else:
                legacy_id = int(raw_id)

            if _is_null(title):
                errors.append({"field": "title_news", "code": "blank_news_title", "message": "หัวข้อข่าวห้ามว่าง"})
            elif len(title) > ANNOUNCEMENT_TITLE_MAX_LENGTH:
                errors.append({
                    "field": "title_news",
                    "code": "news_title_too_long",
                    "message": f"หัวข้อข่าวยาวเกิน {ANNOUNCEMENT_TITLE_MAX_LENGTH} ตัวอักษร",
                })

            if _is_null(detail):
                errors.append({"field": "detail_news", "code": "blank_news_detail", "message": "เนื้อหาข่าวห้ามว่าง"})

            if raw_status not in ("0", "1"):
                errors.append({
                    "field": "status_news",
                    "code": "invalid_news_status",
                    "message": f"สถานะเผยแพร่ '{raw_status}' ต้องเป็น 0 หรือ 1",
                })

            _parse_iso_date(raw_date, "date_news", errors)
            if _is_null(raw_time):
                warnings.append({
                    "field": "time_news",
                    "code": "news_time_missing",
                    "message": "ไม่พบเวลาประกาศข่าว จะใช้ 00:00:00 เวลาไทย",
                })
            elif not re.fullmatch(r"\d{2}:\d{2}(:\d{2})?", raw_time):
                errors.append({"field": "time_news", "code": "invalid_news_time", "message": f"รูปแบบเวลา '{raw_time}' ไม่ถูกต้อง"})
            else:
                try:
                    time.fromisoformat(raw_time)
                except ValueError:
                    errors.append({"field": "time_news", "code": "invalid_news_time", "message": f"เวลา '{raw_time}' ไม่ถูกต้อง"})

            if legacy_id is not None:
                source_hash = _business_key_hash("tb_news", legacy_id)
                dedupe_key = ("tb_news", source_hash)
                if not errors:
                    if dedupe_key in seen_business_keys:
                        first_row = seen_business_keys[dedupe_key]
                        duplicate_info = {
                            "conflict_type": "duplicate_in_file",
                            "summary": f"รหัสข่าวเดิม #{legacy_id} ซ้ำกับแถวที่ {first_row.row_index} ในไฟล์เดียวกัน",
                            "existing_row_index": first_row.row_index,
                            "existing_id": str(first_row.id),
                            "existing_data": first_row.edited_data,
                            "diff_fields": _compute_diff_fields("tb_news", data, first_row.edited_data),
                        }
                    else:
                        seen_business_keys[dedupe_key] = row
                        mapped = existing_key_maps.get(("tb_news", source_hash))
                        if mapped is not None:
                            ann = existing_announcements.get(mapped.target_id)
                            existing_dict = {
                                "id": str(legacy_id),
                                "title_news": ann.title if ann else "",
                                "detail_news": ann.body if ann else "",
                                "status_news": ("1" if ann.published else "0") if ann else "",
                                "date_news": ann.created_at.astimezone(BANGKOK_TZ).date().isoformat() if ann else "",
                                "time_news": ann.created_at.astimezone(BANGKOK_TZ).strftime("%H:%M:%S") if ann else "",
                                "user_update": (ann.publisher_username or "") if ann else "",
                            }
                            duplicate_info = {
                                "conflict_type": "existing_in_db",
                                "summary": f"ข่าวรหัสเดิม #{legacy_id} เคยนำเข้าในระบบแล้ว",
                                "existing_id": str(mapped.target_id),
                                "existing_data": existing_dict,
                                "diff_fields": _compute_diff_fields("tb_news", data, existing_dict),
                            }

        elif table == "data_confirm":
            ward_code = _clean_str(data.get("ward"))
            raw_date = _clean_str(data.get("idate"))
            raw_shift = _clean_str(data.get("wage_type_id"))
            raw_cdate = _clean_str(data.get("cdate"))
            raw_cuser = _clean_str(data.get("cuser"))
            business_key = f"หอ {ward_code or '—'} | {raw_date or '—'} | เวร {raw_shift or '—'} | ยืนยัน"

            ward = None
            if _is_null(ward_code):
                errors.append({"field": "ward", "code": "missing_ward_code", "message": "ไม่พบรหัสหอผู้ป่วย (ward)"})
            else:
                ward = wards_by_legacy.get(ward_code)
                if not ward or not ward.is_active:
                    errors.append({
                        "field": "ward",
                        "code": "ward_mapping_missing_or_inactive",
                        "message": f"ไม่พบหอผู้ป่วยรหัสเดิม '{ward_code}' หรือหอผู้ป่วยถูกปิดใช้งาน",
                    })
            service_date = _parse_iso_date(raw_date, "idate", errors)
            shift = None
            if not raw_shift.isdecimal() or len(raw_shift) > 5 or not 1 <= int(raw_shift) <= 32767:
                errors.append({"field": "wage_type_id", "code": "invalid_legacy_shift_id", "message": f"รหัสเวร '{raw_shift}' ไม่ถูกต้อง"})
            else:
                shift = shifts_by_legacy.get(int(raw_shift))
                if not shift or not shift.is_active:
                    errors.append({"field": "wage_type_id", "code": "shift_mapping_missing_or_inactive", "message": f"ไม่พบประเภทเวรรหัสเดิม '{raw_shift}'"})
            if len(raw_cuser) > 80:
                errors.append({"field": "cuser", "code": "invalid_confirmation_account", "message": "รหัสผู้ยืนยันยาวเกิน 80 ตัวอักษร"})
            if raw_cdate in MISSING_TIME_TOKENS:
                warnings.append({"field": "cdate", "code": "confirmation_time_missing", "message": "ไม่มีเวลายืนยันเดิม (cdate) จะคงค่าว่าง"})
            else:
                try:
                    _parse_timestamp(raw_cdate)
                except ValueError:
                    errors.append({"field": "cdate", "code": "invalid_confirmation_timestamp", "message": f"รูปแบบเวลายืนยัน '{raw_cdate}' ไม่ถูกต้อง"})

            base_hash = _confirm_row_hash(data, 1)
            confirm_ordinals[base_hash] += 1
            source_hash = _confirm_row_hash(data, confirm_ordinals[base_hash])
            if not errors and source_hash in existing_confirm_hashes:
                duplicate_info = {
                    "conflict_type": "existing_in_db",
                    "summary": f"ประวัติการยืนยันนี้ ({business_key}) มีอยู่ในระบบแล้ว",
                    "existing_id": source_hash[:12],
                    "existing_data": data,
                    "diff_fields": [],
                }

        row.business_key = business_key
        row.source_key_hash = source_hash
        row.errors = errors
        row.warnings = warnings
        row.duplicate_info = duplicate_info

        if errors:
            row.status = "error"
        elif duplicate_info is not None:
            row.status = "duplicate"
        else:
            row.status = "valid"

    _recompute_batch_counts(batch, rows)
    batch.validated_at = datetime.now(timezone.utc)
    if batch.status == "uploaded":
        batch.status = "validated"
    await db.flush()
    return batch


def _recompute_batch_counts(batch: SqlImportBatch, rows: list[SqlImportStagingRow]) -> None:
    counts = Counter(r.status for r in rows)
    batch.total_rows = len(rows)
    batch.valid_rows = counts["valid"]
    batch.error_rows = counts["error"]
    batch.duplicate_rows = counts["duplicate"]
    batch.skipped_rows = counts["skipped"]
    batch.imported_rows = counts["imported"]

    per_table: dict[str, dict[str, int | str]] = {}
    for r in rows:
        bucket = per_table.setdefault(
            r.source_table,
            {
                "table": r.source_table,
                "label": TABLE_LABELS_TH.get(r.source_table, r.source_table),
                "total": 0,
                "valid": 0,
                "error": 0,
                "duplicate": 0,
                "skipped": 0,
                "imported": 0,
            },
        )
        bucket["total"] = int(bucket["total"]) + 1
        if r.status in bucket:
            bucket[r.status] = int(bucket[r.status]) + 1
    batch.table_summary = per_table


async def get_batch_or_404(db: AsyncSession, batch_id: uuid.UUID) -> SqlImportBatch:
    batch = await db.get(SqlImportBatch, batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="import_batch_not_found")
    return batch


async def edit_staging_row(
    db: AsyncSession,
    batch_id: uuid.UUID,
    row_id: uuid.UUID,
    edited_data: dict[str, Any],
) -> tuple[SqlImportBatch, SqlImportStagingRow]:
    batch = await get_batch_or_404(db, batch_id)
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")
    row = await db.scalar(
        select(SqlImportStagingRow).where(
            SqlImportStagingRow.id == row_id,
            SqlImportStagingRow.batch_id == batch.id,
        )
    )
    if not row:
        raise HTTPException(status_code=404, detail="staging_row_not_found")
    if row.status == "imported":
        raise HTTPException(status_code=409, detail="staging_row_already_imported")

    allowed_fields = {f["field"] for f in get_editable_fields_for_table(row.source_table)}
    merged = dict(row.edited_data or {})
    for key, val in edited_data.items():
        clean_key = key.strip()
        if clean_key in FORBIDDEN_CREDENTIAL_FIELDS:
            continue
        if clean_key not in allowed_fields:
            continue
        merged[clean_key] = None if val is None else str(val)

    row.edited_data = merged
    row.is_edited = True
    # If row was skipped, editing brings it back to active validation
    if row.status == "skipped":
        row.status = "pending"
        row.previous_status = None

    await db.flush()
    await validate_batch(db, batch)
    await db.commit()
    await db.refresh(batch)
    await db.refresh(row)
    return batch, row


async def compare_duplicate_row(
    db: AsyncSession,
    batch_id: uuid.UUID,
    row_id: uuid.UUID,
) -> dict[str, Any]:
    batch = await get_batch_or_404(db, batch_id)
    row = await db.scalar(
        select(SqlImportStagingRow).where(
            SqlImportStagingRow.id == row_id,
            SqlImportStagingRow.batch_id == batch.id,
        )
    )
    if not row:
        raise HTTPException(status_code=404, detail="staging_row_not_found")

    dup = row.duplicate_info or {}
    existing_data: dict[str, Any] = dict(dup.get("existing_data") or {})

    # Refresh live existing_data from DB when conflict is existing_in_db
    if dup.get("conflict_type") == "existing_in_db" and dup.get("existing_id"):
        if row.source_table == "data_all":
            try:
                existing_entry = await db.get(DailyEntry, uuid.UUID(str(dup["existing_id"])))
            except ValueError:
                existing_entry = None
            if existing_entry:
                ward = await db.get(Ward, existing_entry.ward_id)
                shift = await db.get(ShiftType, existing_entry.shift_type_id)
                existing_data = _format_db_daily_entry(
                    existing_entry,
                    ward.legacy_code or ward.code if ward else "",
                    shift.legacy_shift_id if shift else None,
                )

    fields_meta = get_editable_fields_for_table(row.source_table)
    comparison: list[dict[str, Any]] = []
    staged = row.edited_data or {}
    diff_count = 0

    for meta in fields_meta:
        field = meta["field"]
        s_val = _clean_str(staged.get(field))
        e_val = _clean_str(existing_data.get(field))
        norm_s = ("1" if s_val == "1" else "0") if field == "i_status" else s_val
        norm_e = ("1" if e_val == "1" else "0") if field == "i_status" else e_val
        is_diff = (norm_s != norm_e) if existing_data else False
        if is_diff and field not in ("last_date", "user_update"):
            diff_count += 1
        comparison.append({
            "field": field,
            "label": meta["label"],
            "staged_value": s_val if s_val != "" else "—",
            "existing_value": e_val if e_val != "" else "—",
            "is_different": is_diff,
        })

    return {
        "row_id": str(row.id),
        "row_index": row.row_index,
        "source_table": row.source_table,
        "table_label": TABLE_LABELS_TH.get(row.source_table, row.source_table),
        "business_key": row.business_key,
        "status": row.status,
        "conflict_type": dup.get("conflict_type", "unknown"),
        "summary": dup.get("summary", "พบข้อมูลซ้ำ"),
        "existing_id": dup.get("existing_id"),
        "existing_row_index": dup.get("existing_row_index"),
        "diff_count": diff_count,
        "fields": comparison,
    }


async def skip_rows(
    db: AsyncSession,
    batch_id: uuid.UUID,
    row_ids: list[uuid.UUID],
) -> tuple[SqlImportBatch, int]:
    batch = await get_batch_or_404(db, batch_id)
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")
    if not row_ids:
        raise HTTPException(status_code=422, detail="no_rows_selected")

    targets = (
        await db.scalars(
            select(SqlImportStagingRow).where(
                SqlImportStagingRow.batch_id == batch.id,
                SqlImportStagingRow.id.in_(row_ids),
            )
        )
    ).all()

    affected = 0
    for row in targets:
        if row.status in ("imported", "skipped"):
            continue
        row.previous_status = row.status
        row.status = "skipped"
        affected += 1

    await db.flush()
    await validate_batch(db, batch)
    await db.commit()
    await db.refresh(batch)
    return batch, affected


async def skip_all_error_rows(
    db: AsyncSession,
    batch_id: uuid.UUID,
) -> tuple[SqlImportBatch, int]:
    batch = await get_batch_or_404(db, batch_id)
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")

    targets = (
        await db.scalars(
            select(SqlImportStagingRow).where(
                SqlImportStagingRow.batch_id == batch.id,
                SqlImportStagingRow.status == "error",
            )
        )
    ).all()

    affected = 0
    for row in targets:
        row.previous_status = "error"
        row.status = "skipped"
        affected += 1

    await db.flush()
    await validate_batch(db, batch)
    await db.commit()
    await db.refresh(batch)
    return batch, affected


async def restore_skipped_rows(
    db: AsyncSession,
    batch_id: uuid.UUID,
    *,
    row_ids: list[uuid.UUID] | None = None,
    restore_all: bool = False,
) -> tuple[SqlImportBatch, int]:
    batch = await get_batch_or_404(db, batch_id)
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")

    query = select(SqlImportStagingRow).where(
        SqlImportStagingRow.batch_id == batch.id,
        SqlImportStagingRow.status == "skipped",
    )
    if not restore_all:
        if not row_ids:
            raise HTTPException(status_code=422, detail="no_rows_selected")
        query = query.where(SqlImportStagingRow.id.in_(row_ids))

    targets = (await db.scalars(query)).all()
    affected = 0
    for row in targets:
        row.status = "pending"
        row.previous_status = None
        affected += 1

    await db.flush()
    await validate_batch(db, batch)
    await db.commit()
    await db.refresh(batch)
    return batch, affected


async def cancel_batch(db: AsyncSession, batch_id: uuid.UUID) -> SqlImportBatch:
    batch = await get_batch_or_404(db, batch_id)
    if batch.status == "cancelled":
        return batch
    if batch.imported_rows > 0:
        raise HTTPException(status_code=409, detail="cannot_cancel_after_import")

    await db.execute(delete(SqlImportStagingRow).where(SqlImportStagingRow.batch_id == batch.id))
    batch.status = "cancelled"
    batch.cancelled_at = datetime.now(timezone.utc)
    batch.valid_rows = 0
    batch.error_rows = 0
    batch.duplicate_rows = 0
    batch.skipped_rows = 0
    await db.commit()
    await db.refresh(batch)
    return batch


async def commit_valid_rows(
    db: AsyncSession,
    batch_id: uuid.UUID,
    actor: User,
) -> tuple[SqlImportBatch, dict[str, Any]]:
    """Commit ONLY valid rows into production tables inside a single database transaction."""
    batch = await get_batch_or_404(db, batch_id)
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")

    # Always re-validate against the live DB right before commit to prevent races/duplicates
    await validate_batch(db, batch)

    all_rows = (
        await db.scalars(
            select(SqlImportStagingRow)
            .where(SqlImportStagingRow.batch_id == batch.id)
            .order_by(SqlImportStagingRow.row_index)
        )
    ).all()

    valid_rows = [r for r in all_rows if r.status == "valid"]
    if not valid_rows:
        await db.commit()
        raise HTTPException(status_code=409, detail="no_valid_rows_to_import")

    wards_by_legacy = {w.legacy_code: w for w in (await db.scalars(select(Ward))).all() if w.legacy_code}
    shifts_by_legacy = {s.legacy_shift_id: s for s in (await db.scalars(select(ShiftType))).all() if s.legacy_shift_id is not None}
    afternoon_shift = shifts_by_legacy.get(3)

    migration_batch = MigrationBatch(
        source_system=SOURCE_SYSTEM,
        source_checksum=batch.file_checksum,
        state="running",
        rows_seen=len(all_rows),
        rows_imported=0,
        rows_rejected=batch.error_rows,
        rows_skipped=batch.skipped_rows + batch.duplicate_rows,
        rows_failed=batch.error_rows,
        created_by=actor.id,
    )
    db.add(migration_batch)
    await db.flush()

    ordered_valid = sorted(valid_rows, key=lambda r: (TABLE_COMMIT_ORDER.get(r.source_table, 99), r.row_index))
    imported_by_table: Counter[str] = Counter()
    created_entries_by_key: dict[tuple[uuid.UUID, date, int], DailyEntry] = {}

    for row in ordered_valid:
        data = row.edited_data or {}
        table = row.source_table

        if table == "data_all":
            ward = wards_by_legacy[_clean_str(data.get("ward"))]
            shift = shifts_by_legacy[int(_clean_str(data.get("wage_type_id")))]
            service_date = date.fromisoformat(_clean_str(data.get("idate")))
            raw_bed = _clean_str(data.get("amount_bed"))
            amount_bed = None if _is_null(raw_bed) else int(raw_bed)
            entry_status = "confirmed" if _clean_str(data.get("i_status")) == "1" else "unconfirmed"
            last_dt = _parse_timestamp(_clean_str(data.get("last_date"))) if _clean_str(data.get("last_date")) not in MISSING_TIME_TOKENS else None

            counts = {field: int(_clean_str(data.get(field))) for field in COUNTER_FIELDS}
            entry = DailyEntry(
                ward_id=ward.id,
                service_date=service_date,
                shift_type_id=shift.id,
                status=entry_status,
                version=1,
                amount_bed=amount_bed,
                **counts,
                created_by=actor.id,
                updated_by=actor.id,
                legacy_updated_at=last_dt,
            )
            db.add(entry)
            await db.flush()
            created_entries_by_key[(ward.id, service_date, shift.id)] = entry

            db.add(
                SubmissionEvent(
                    entry_id=entry.id,
                    actor_id=actor.id,
                    action_code="created",
                    from_status=None,
                    to_status=entry_status,
                    reason=f"นำเข้าจากไฟล์ SQL ({batch.filename})",
                )
            )
            if row.source_key_hash:
                db.add(
                    LegacyKeyMap(
                        source_system=SOURCE_SYSTEM,
                        source_table="data_all",
                        source_key_hash=row.source_key_hash,
                        target_table="daily_entries",
                        target_id=entry.id,
                        migration_batch_id=migration_batch.id,
                    )
                )

        elif table == "data_split_patient":
            ward = wards_by_legacy[_clean_str(data.get("ward"))]
            service_date = date.fromisoformat(_clean_str(data.get("idate")))
            entry = created_entries_by_key.get((ward.id, service_date, afternoon_shift.id))
            if entry is None:
                entry = await db.scalar(
                    select(DailyEntry).where(
                        DailyEntry.ward_id == ward.id,
                        DailyEntry.service_date == service_date,
                        DailyEntry.shift_type_id == afternoon_shift.id,
                    )
                )
            if entry is None:
                raise HTTPException(status_code=409, detail="afternoon_entry_not_found")
            for code in SPECIALTY_CODES:
                for cat in ("n", "s"):
                    val = int(_clean_str(data.get(f"{code}_{cat}")))
                    db.add(
                        SpecialtyCount(
                            entry_id=entry.id,
                            specialty_code=code,
                            category_code=cat,
                            count_value=val,
                        )
                    )
            if row.source_key_hash:
                db.add(
                    LegacyKeyMap(
                        source_system=SOURCE_SYSTEM,
                        source_table="data_split_patient",
                        source_key_hash=row.source_key_hash,
                        target_table="specialty_counts",
                        target_id=entry.id,
                        migration_batch_id=migration_batch.id,
                    )
                )

        elif table == "pressure":
            ward = wards_by_legacy[_clean_str(data.get("ward"))]
            service_date = date.fromisoformat(_clean_str(data.get("idate")))
            db.add(
                PressureDaily(
                    ward_id=ward.id,
                    service_date=service_date,
                    stage2_4_cases=int(_clean_str(data.get("do_pressure"))),
                    at_risk_patient_days=int(_clean_str(data.get("risk_pressure"))),
                    updated_by=actor.id,
                )
            )
            if row.source_key_hash:
                db.add(
                    LegacyKeyMap(
                        source_system=SOURCE_SYSTEM,
                        source_table="pressure",
                        source_key_hash=row.source_key_hash,
                        target_table="pressure_daily",
                        target_id=_composite_target_uuid("pressure_daily", ward.id, service_date),
                        migration_batch_id=migration_batch.id,
                    )
                )

        elif table == "readmit":
            ward = wards_by_legacy[_clean_str(data.get("ward"))]
            reporting_month = date.fromisoformat(f"{_clean_str(data.get('month1'))}-01")
            raw_idate = _clean_str(data.get("idate"))
            legacy_idate = None if (raw_idate in NULL_TOKENS or raw_idate == "0000-00-00") else date.fromisoformat(raw_idate)
            db.add(
                ReadmissionMonthly(
                    ward_id=ward.id,
                    reporting_month=reporting_month,
                    readmit_count=int(_clean_str(data.get("readmit_amount"))),
                    discharge_count=int(_clean_str(data.get("discharge_amount"))),
                    updated_by=actor.id,
                    legacy_service_date=legacy_idate,
                )
            )
            if row.source_key_hash:
                db.add(
                    LegacyKeyMap(
                        source_system=SOURCE_SYSTEM,
                        source_table="readmit",
                        source_key_hash=row.source_key_hash,
                        target_table="readmission_monthly",
                        target_id=_composite_target_uuid("readmission_monthly", ward.id, reporting_month),
                        migration_batch_id=migration_batch.id,
                    )
                )

        elif table == "tb_news":
            news_date = date.fromisoformat(_clean_str(data.get("date_news")))
            raw_time = _clean_str(data.get("time_news"))
            news_time = time(0, 0, 0) if _is_null(raw_time) else time.fromisoformat(raw_time)
            created_dt = datetime.combine(news_date, news_time, tzinfo=BANGKOK_TZ)
            ann = Announcement(
                title=_clean_str(data.get("title_news")),
                body=_clean_str(data.get("detail_news")),
                published=_clean_str(data.get("status_news")) == "1",
                version=1,
                created_at=created_dt,
                updated_by=actor.id,
                publisher_username=None,
            )
            db.add(ann)
            await db.flush()
            if row.source_key_hash:
                db.add(
                    LegacyKeyMap(
                        source_system=SOURCE_SYSTEM,
                        source_table="tb_news",
                        source_key_hash=row.source_key_hash,
                        target_table="announcements",
                        target_id=ann.id,
                        migration_batch_id=migration_batch.id,
                    )
                )

        elif table == "data_confirm":
            ward = wards_by_legacy[_clean_str(data.get("ward"))]
            service_date = date.fromisoformat(_clean_str(data.get("idate")))
            legacy_shift_id = int(_clean_str(data.get("wage_type_id")))
            shift = shifts_by_legacy[legacy_shift_id]
            entry = created_entries_by_key.get((ward.id, service_date, shift.id))
            if entry is None:
                entry = await db.scalar(
                    select(DailyEntry).where(
                        DailyEntry.ward_id == ward.id,
                        DailyEntry.service_date == service_date,
                        DailyEntry.shift_type_id == shift.id,
                    )
                )
            raw_cdate = _clean_str(data.get("cdate"))
            confirmed_at = None if raw_cdate in MISSING_TIME_TOKENS else _parse_timestamp(raw_cdate)
            raw_cuser = _clean_str(data.get("cuser"))
            db.add(
                LegacyConfirmationRecord(
                    source_row_hash=row.source_key_hash or _confirm_row_hash(data, row.row_index),
                    migration_batch_id=migration_batch.id,
                    entry_id=entry.id if entry else None,
                    ward_id=ward.id,
                    service_date=service_date,
                    legacy_shift_id=legacy_shift_id,
                    legacy_account_ref=None if _is_null(raw_cuser) else raw_cuser,
                    actor_id=None,
                    confirmed_at=confirmed_at,
                )
            )

        for warn in row.warnings or []:
            reason_code = str(warn.get("code") or "")[:80]
            if reason_code and row.source_key_hash:
                exists_issue = await db.scalar(
                    select(LegacyImportIssue.id).where(
                        LegacyImportIssue.source_table == table,
                        LegacyImportIssue.source_row_hash == row.source_key_hash,
                        LegacyImportIssue.reason_code == reason_code,
                    )
                )
                if not exists_issue:
                    db.add(
                        LegacyImportIssue(
                            migration_batch_id=migration_batch.id,
                            source_table=table,
                            source_row_hash=row.source_key_hash,
                            reason_code=reason_code,
                        )
                    )

        row.status = "imported"
        imported_by_table[table] += 1

    committed_count = sum(imported_by_table.values())
    _recompute_batch_counts(batch, all_rows)
    batch.migration_batch_id = migration_batch.id
    batch.imported_at = datetime.now(timezone.utc)
    has_unresolved = (batch.error_rows + batch.duplicate_rows + batch.valid_rows) > 0
    batch.status = "completed_with_issues" if has_unresolved else "completed"

    migration_batch.rows_imported = committed_count
    migration_batch.table_results = dict(imported_by_table)
    migration_batch.state = "completed_with_errors" if has_unresolved else "completed"

    await db.commit()
    await db.refresh(batch)
    return batch, {
        "imported_count": committed_count,
        "imported_by_table": dict(imported_by_table),
        "migration_batch_id": str(migration_batch.id),
    }


async def build_error_report_csv(db: AsyncSession, batch_id: uuid.UUID) -> tuple[str, bytes]:
    """Generate a UTF-8 with BOM CSV report for errors, duplicates, and skipped rows."""
    batch = await get_batch_or_404(db, batch_id)
    rows = (
        await db.scalars(
            select(SqlImportStagingRow)
            .where(
                SqlImportStagingRow.batch_id == batch.id,
                SqlImportStagingRow.status.in_(("error", "duplicate", "skipped")),
            )
            .order_by(SqlImportStagingRow.row_index)
        )
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "ลำดับแถว (row_index)",
        "ตารางต้นทาง (source_table)",
        "คีย์ข้อมูล (business_key)",
        "สถานะ (status)",
        "รหัสข้อผิดพลาด (error_codes)",
        "รายละเอียดข้อผิดพลาด/ข้อมูลซ้ำ (details)",
        "คำเตือน (warnings)",
        "แก้ไขแล้ว (is_edited)",
    ])
    for row in rows:
        error_codes = "; ".join(str(e.get("code", "")) for e in (row.errors or []))
        details_parts = [f"[{e.get('field', '')}] {e.get('message', '')}" for e in (row.errors or [])]
        if row.duplicate_info:
            if not error_codes:
                error_codes = str(row.duplicate_info.get("conflict_type", "duplicate"))
            details_parts.append(str(row.duplicate_info.get("summary", "พบข้อมูลซ้ำ")))
        warn_text = "; ".join(str(w.get("message", "")) for w in (row.warnings or []))
        writer.writerow([
            row.row_index,
            row.source_table,
            row.business_key or "",
            STATUS_LABELS_TH.get(row.status, row.status),
            error_codes,
            " | ".join(details_parts),
            warn_text,
            "ใช่" if row.is_edited else "ไม่ใช่",
        ])

    short_id = str(batch.id)[:8]
    filename = f"import-error-report-{short_id}.csv"
    return filename, ("\ufeff" + buf.getvalue()).encode("utf-8")
