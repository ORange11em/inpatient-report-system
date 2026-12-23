"""High-performance service layer for Wave 3 Web SQL Import & Staging workflow.

Key architectural guarantees:
- Never executes uploaded SQL dumps against any database.
- Accepts large .sql uploads immediately (HTTP 202) and processes them in a background job
  with real PostgreSQL-backed progress tracking across 8 stages (survives page refresh).
- Uses C-speed parser in a worker thread (asyncio.to_thread) so FastAPI's event loop never blocks.
- Uses bounded production key queries, chunked validation, and SQLAlchemy Core bulk inserts.
- Uses SQL-level aggregation and targeted key re-validation so edit/skip/restore stays <100ms
  even on 50,000-row batches.
- Classifies all errors into safe Thai messages with server-side Error Reference IDs (no stack traces,
  passwords, connection strings, or patient data exposed to the web UI).
"""
from __future__ import annotations

import asyncio
import csv
import hashlib
import io
import json
import logging
import os
import re
import secrets
import tempfile
import uuid
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from sqlalchemy import bindparam, delete, func, insert, select, update
from sqlalchemy.exc import InterfaceError, OperationalError, ProgrammingError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session_factory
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
    MAX_SQL_FILE_BYTES,
    SPLIT_FIELDS,
    TABLE_LABELS_TH,
    SqlParseError,
    get_editable_fields_for_table,
    parse_sql_dump,
)

logger = logging.getLogger("app.sql_import")

SOURCE_SYSTEM = "legacy_inpatient"
BANGKOK_TZ = timezone(timedelta(hours=7))
NULL_TOKENS = frozenset({"", "NULL", "null", r"\N"})
MISSING_TIME_TOKENS = NULL_TOKENS | frozenset({"0000-00-00", "0000-00-00 00:00:00"})
SHIFT_NAMES_TH = {1: "ดึก", 2: "เช้า", 3: "บ่าย"}
CHUNK_SIZE = 1000
SPOOL_DIR = Path(tempfile.gettempdir()) / "inpatient_sql_import_spool"

# Keep strong references to active background tasks so Python GC never cancels them
_ACTIVE_IMPORT_TASKS: set[asyncio.Task] = set()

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

STAGE_LABELS_TH: dict[str, str] = {
    "uploading": "กำลังอัปโหลดไฟล์",
    "parsing": "กำลังอ่านข้อมูล SQL",
    "checking_structure": "กำลังตรวจสอบโครงสร้าง",
    "staging_insert": "กำลังบันทึกข้อมูลลง Staging",
    "checking_duplicates": "กำลังตรวจสอบข้อมูลซ้ำ",
    "validating": "กำลังตรวจสอบความถูกต้อง",
    "summarizing": "กำลังสร้างสรุปผล",
    "completed": "ประมวลผลสำเร็จ",
    "failed": "ประมวลผลไม่สำเร็จ",
}


def generate_error_ref_id() -> str:
    stamp = datetime.now(BANGKOK_TZ).strftime("%Y%m%d")
    token = secrets.token_hex(4).upper()
    return f"IMP-{stamp}-{token}"


def classify_import_exception(exc: BaseException, *, context: str = "import") -> tuple[int, str, str, str]:
    """Map an exception into (http_status, error_code, safe_thai_message, error_ref_id) and log safely."""
    ref_id = generate_error_ref_id()

    if isinstance(exc, SqlParseError):
        logger.warning("SQL import parse error ref=%s code=%s context=%s", ref_id, exc.code, context)
        return 422, exc.code, exc.message, ref_id

    if isinstance(exc, MemoryError):
        logger.error("SQL import out of memory ref=%s context=%s", ref_id, context)
        return (
            507,
            "out_of_memory",
            "หน่วยความจำของเซิร์ฟเวอร์ไม่เพียงพอสำหรับประมวลผลไฟล์นี้ กรุณาแบ่งไฟล์ .sql เป็นช่วงเวลาที่เล็กลง",
            ref_id,
        )

    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        logger.error("SQL import timeout ref=%s context=%s", ref_id, context)
        return (
            504,
            "processing_timeout",
            "ประมวลผลเกินเวลาที่กำหนด กรุณารอสักครู่แล้วตรวจสอบสถานะในประวัติการนำเข้า หรือแบ่งไฟล์ให้มีขนาดเล็กลง",
            ref_id,
        )

    raw_text = str(exc).lower()
    if isinstance(exc, ProgrammingError) and (
        "does not exist" in raw_text
        or "undefinedtable" in raw_text
        or "undefinedcolumn" in raw_text
        or "sql_import_batches" in raw_text
        or "sql_import_staging_rows" in raw_text
    ):
        logger.exception("SQL import missing staging schema ref=%s context=%s", ref_id, context)
        return (
            503,
            "staging_tables_missing",
            "ยังไม่ได้ติดตั้งหรืออัปเดตตารางพักข้อมูล (Staging) กรุณารัน Database Migration (alembic upgrade head) ก่อนใช้งาน",
            ref_id,
        )

    if isinstance(exc, (OperationalError, InterfaceError, ConnectionRefusedError, ConnectionError)):
        logger.exception("SQL import database connection failure ref=%s context=%s", ref_id, context)
        return (
            503,
            "database_connection_failed",
            "การเชื่อมต่อฐานข้อมูลล้มเหลว กรุณาตรวจสอบว่า PostgreSQL กำลังทำงานและเชื่อมต่อได้ตามปกติ",
            ref_id,
        )

    if isinstance(exc, SQLAlchemyError):
        logger.exception("SQL import staging write failure ref=%s context=%s", ref_id, context)
        return (
            500,
            "staging_write_failed",
            "บันทึกข้อมูลลงตารางพักข้อมูล (Staging) ไม่สำเร็จ กรุณาตรวจสอบพื้นที่จัดเก็บและบันทึกการทำงานของระบบ",
            ref_id,
        )

    logger.exception("Unexpected SQL import error ref=%s context=%s", ref_id, context)
    return (
        500,
        "import_processing_failed",
        "เกิดข้อผิดพลาดระหว่างประมวลผลไฟล์นำเข้า กรุณาแจ้งรหัสอ้างอิงให้ผู้ดูแลระบบตรวจสอบ Log",
        ref_id,
    )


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
    if len(val) != 10 or val[4] != "-" or val[7] != "-" or not (val[:4].isdecimal() and val[5:7].isdecimal() and val[8:10].isdecimal()):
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
        return date(year, int(val[5:7]), int(val[8:10]))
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
    if val[0] == "-":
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


_TIMESTAMP_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2})?"
)


def _parse_timestamp(raw: str) -> datetime | None:
    val = raw.strip()
    if val in MISSING_TIME_TOKENS:
        return None
    if not _TIMESTAMP_RE.fullmatch(val):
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


async def _load_validation_context(
    db: AsyncSession,
    tables_present: set[str],
    date_bounds: tuple[date | None, date | None] = (None, None),
) -> dict[str, Any]:
    """Load only the minimal master data and production keys needed for tables present in the batch."""
    wards = (await db.scalars(select(Ward))).all()
    wards_by_legacy = {w.legacy_code: w for w in wards if w.legacy_code}
    wards_by_id = {w.id: w for w in wards}

    shifts = (await db.scalars(select(ShiftType))).all()
    shifts_by_legacy = {s.legacy_shift_id: s for s in shifts if s.legacy_shift_id is not None}
    shifts_by_id = {s.id: s for s in shifts}

    min_date, max_date = date_bounds

    # Lean key projections instead of loading full ORM rows
    existing_entries: dict[tuple[uuid.UUID, date, int], tuple[uuid.UUID, str]] = {}
    if "data_all" in tables_present or "data_split_patient" in tables_present:
        q = select(DailyEntry.ward_id, DailyEntry.service_date, DailyEntry.shift_type_id, DailyEntry.id, DailyEntry.status)
        if min_date and max_date:
            q = q.where(DailyEntry.service_date >= min_date, DailyEntry.service_date <= max_date)
        for ward_id, sdate, shift_id, entry_id, st in (await db.execute(q)).all():
            existing_entries[(ward_id, sdate, shift_id)] = (entry_id, st)

    existing_specialty_entry_ids: set[uuid.UUID] = set()
    if "data_split_patient" in tables_present and existing_entries:
        afternoon_shift = shifts_by_legacy.get(3)
        if afternoon_shift:
            candidate_ids = [
                eid for (_, _, sid), (eid, _) in existing_entries.items() if sid == afternoon_shift.id
            ]
            for i in range(0, len(candidate_ids), 2000):
                chunk_ids = candidate_ids[i : i + 2000]
                found = (
                    await db.scalars(
                        select(SpecialtyCount.entry_id).where(SpecialtyCount.entry_id.in_(chunk_ids)).distinct()
                    )
                ).all()
                existing_specialty_entry_ids.update(found)

    existing_pressure: set[tuple[uuid.UUID, date]] = set()
    if "pressure" in tables_present:
        q = select(PressureDaily.ward_id, PressureDaily.service_date)
        if min_date and max_date:
            q = q.where(PressureDaily.service_date >= min_date, PressureDaily.service_date <= max_date)
        existing_pressure = {(w, d) for w, d in (await db.execute(q)).all()}

    existing_readmit: set[tuple[uuid.UUID, date]] = set()
    if "readmit" in tables_present:
        q = select(ReadmissionMonthly.ward_id, ReadmissionMonthly.reporting_month)
        existing_readmit = {(w, m) for w, m in (await db.execute(q)).all()}

    existing_key_maps: dict[tuple[str, str], uuid.UUID] = {}
    if tables_present:
        q = select(LegacyKeyMap.source_table, LegacyKeyMap.source_key_hash, LegacyKeyMap.target_id).where(
            LegacyKeyMap.source_system == SOURCE_SYSTEM,
            LegacyKeyMap.source_table.in_(tables_present),
        )
        existing_key_maps = {(st, kh): tid for st, kh, tid in (await db.execute(q)).all()}

    existing_confirm_hashes: set[str] = set()
    if "data_confirm" in tables_present:
        existing_confirm_hashes = set(
            (await db.scalars(select(LegacyConfirmationRecord.source_row_hash))).all()
        )

    return {
        "wards_by_legacy": wards_by_legacy,
        "wards_by_id": wards_by_id,
        "shifts_by_legacy": shifts_by_legacy,
        "shifts_by_id": shifts_by_id,
        "afternoon_shift": shifts_by_legacy.get(3),
        "existing_entries": existing_entries,
        "existing_specialty_entry_ids": existing_specialty_entry_ids,
        "existing_pressure": existing_pressure,
        "existing_readmit": existing_readmit,
        "existing_key_maps": existing_key_maps,
        "existing_confirm_hashes": existing_confirm_hashes,
    }


def _evaluate_single_row(
    *,
    row_id: uuid.UUID,
    row_index: int,
    source_table: str,
    data: dict[str, Any],
    base_warnings: list[dict[str, str]],
    ctx: dict[str, Any],
    seen_business_keys: dict[tuple[str, str], tuple[uuid.UUID, int]],
    staged_afternoon_keys: set[tuple[uuid.UUID, date]],
    confirm_ordinals: Counter[str],
) -> tuple[str, str | None, str | None, list[dict[str, str]], list[dict[str, str]], dict[str, Any] | None]:
    """Pure, fast per-row validation and duplicate detection without storing bloated existing_data copies."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = list(base_warnings)
    duplicate_info: dict[str, Any] | None = None
    business_key: str | None = None
    source_hash: str | None = None

    wards_by_legacy = ctx["wards_by_legacy"]
    shifts_by_legacy = ctx["shifts_by_legacy"]
    afternoon_shift = ctx["afternoon_shift"]
    existing_entries = ctx["existing_entries"]
    existing_key_maps = ctx["existing_key_maps"]

    if source_table == "data_all":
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
            if raw_bed[0] == "-" or not raw_bed.isdecimal() or int(raw_bed) <= 0 or int(raw_bed) > 2147483647:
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

        if len(parsed_counts) >= 18:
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
                    first_id, first_idx = seen_business_keys[dedupe_key]
                    duplicate_info = {
                        "conflict_type": "duplicate_in_file",
                        "summary": f"ซ้ำกับแถวที่ {first_idx} ในไฟล์เดียวกัน ({business_key})",
                        "existing_row_index": first_idx,
                        "existing_id": str(first_id),
                    }
                else:
                    seen_business_keys[dedupe_key] = (row_id, row_index)
                    existing = existing_entries.get((ward.id, service_date, shift.id)) if shift else None
                    mapped_id = existing_key_maps.get(("data_all", source_hash))
                    if existing is not None:
                        existing_id, existing_st = existing
                        duplicate_info = {
                            "conflict_type": "existing_in_db",
                            "summary": f"มีรายการหอ {ward.name} วันที่ {service_date.isoformat()} เวร{shift.display_name} อยู่ในระบบแล้ว",
                            "existing_id": str(existing_id),
                            "existing_status": existing_st,
                        }
                    elif mapped_id is not None:
                        duplicate_info = {
                            "conflict_type": "existing_in_db",
                            "summary": "คีย์ข้อมูลนี้เคยถูกนำเข้าและบันทึกใน legacy_key_map แล้ว",
                            "existing_id": str(mapped_id),
                        }
                    elif legacy_shift_id == 3:
                        staged_afternoon_keys.add((ward.id, service_date))

    elif source_table == "data_split_patient":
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
                    first_id, first_idx = seen_business_keys[dedupe_key]
                    duplicate_info = {
                        "conflict_type": "duplicate_in_file",
                        "summary": f"ซ้ำกับแถวที่ {first_idx} ในไฟล์เดียวกัน ({business_key})",
                        "existing_row_index": first_idx,
                        "existing_id": str(first_id),
                    }
                else:
                    seen_business_keys[dedupe_key] = (row_id, row_index)
                    existing_afternoon = existing_entries.get((ward.id, service_date, afternoon_shift.id)) if afternoon_shift else None
                    has_spec = existing_afternoon is not None and existing_afternoon[0] in ctx["existing_specialty_entry_ids"]
                    if has_spec or ("data_split_patient", source_hash) in existing_key_maps:
                        duplicate_info = {
                            "conflict_type": "existing_in_db",
                            "summary": f"มีข้อมูลแยกสาขาของหอ {ward.name} วันที่ {service_date.isoformat()} อยู่ในระบบแล้ว",
                            "existing_id": str(existing_afternoon[0]) if existing_afternoon else None,
                        }

    elif source_table == "pressure":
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
                    first_id, first_idx = seen_business_keys[dedupe_key]
                    duplicate_info = {
                        "conflict_type": "duplicate_in_file",
                        "summary": f"ซ้ำกับแถวที่ {first_idx} ในไฟล์เดียวกัน ({business_key})",
                        "existing_row_index": first_idx,
                        "existing_id": str(first_id),
                    }
                else:
                    seen_business_keys[dedupe_key] = (row_id, row_index)
                    if (ward.id, service_date) in ctx["existing_pressure"] or ("pressure", source_hash) in existing_key_maps:
                        duplicate_info = {
                            "conflict_type": "existing_in_db",
                            "summary": f"มีข้อมูลแผลกดทับหอ {ward.name} วันที่ {service_date.isoformat()} อยู่ในระบบแล้ว",
                            "existing_id": f"{ward.id}:{service_date.isoformat()}",
                        }

    elif source_table == "readmit":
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
                    reporting_month = date(yr, int(raw_month[5:7]), 1)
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
                    first_id, first_idx = seen_business_keys[dedupe_key]
                    duplicate_info = {
                        "conflict_type": "duplicate_in_file",
                        "summary": f"ซ้ำกับแถวที่ {first_idx} ในไฟล์เดียวกัน ({business_key})",
                        "existing_row_index": first_idx,
                        "existing_id": str(first_id),
                    }
                else:
                    seen_business_keys[dedupe_key] = (row_id, row_index)
                    if (ward.id, reporting_month) in ctx["existing_readmit"] or ("readmit", source_hash) in existing_key_maps:
                        duplicate_info = {
                            "conflict_type": "existing_in_db",
                            "summary": f"มีข้อมูลกลับมารักษาซ้ำหอ {ward.name} เดือน {raw_month} อยู่ในระบบแล้ว",
                            "existing_id": f"{ward.id}:{reporting_month.isoformat()}",
                        }

    elif source_table == "tb_news":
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
            errors.append({"field": "status_news", "code": "invalid_news_status", "message": f"สถานะเผยแพร่ '{raw_status}' ต้องเป็น 0 หรือ 1"})

        _parse_iso_date(raw_date, "date_news", errors)
        if _is_null(raw_time):
            warnings.append({"field": "time_news", "code": "news_time_missing", "message": "ไม่พบเวลาประกาศข่าว จะใช้ 00:00:00 เวลาไทย"})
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
                    first_id, first_idx = seen_business_keys[dedupe_key]
                    duplicate_info = {
                        "conflict_type": "duplicate_in_file",
                        "summary": f"รหัสข่าวเดิม #{legacy_id} ซ้ำกับแถวที่ {first_idx} ในไฟล์เดียวกัน",
                        "existing_row_index": first_idx,
                        "existing_id": str(first_id),
                    }
                else:
                    seen_business_keys[dedupe_key] = (row_id, row_index)
                    mapped_id = existing_key_maps.get(("tb_news", source_hash))
                    if mapped_id is not None:
                        duplicate_info = {
                            "conflict_type": "existing_in_db",
                            "summary": f"ข่าวรหัสเดิม #{legacy_id} เคยนำเข้าในระบบแล้ว",
                            "existing_id": str(mapped_id),
                        }

    elif source_table == "data_confirm":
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
        _parse_iso_date(raw_date, "idate", errors)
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
        if not errors and source_hash in ctx["existing_confirm_hashes"]:
            duplicate_info = {
                "conflict_type": "existing_in_db",
                "summary": f"ประวัติการยืนยันนี้ ({business_key}) มีอยู่ในระบบแล้ว",
                "existing_id": source_hash[:12],
            }

    if errors:
        status = "error"
    elif duplicate_info is not None:
        status = "duplicate"
    else:
        status = "valid"

    return status, business_key, source_hash, errors, warnings, duplicate_info


async def _update_batch_progress(
    db: AsyncSession,
    batch_id: uuid.UUID,
    *,
    status: str | None = None,
    stage: str,
    percent: int,
    processed_rows: int | None = None,
    total_rows: int | None = None,
    valid_rows: int | None = None,
    error_rows: int | None = None,
    duplicate_rows: int | None = None,
    message: str | None = None,
) -> None:
    values: dict[str, Any] = {
        "progress_stage": stage,
        "progress_percent": max(0, min(100, int(percent))),
        "progress_message": message or STAGE_LABELS_TH.get(stage, stage),
    }
    if status is not None:
        values["status"] = status
    if processed_rows is not None:
        values["processed_rows"] = processed_rows
    if total_rows is not None:
        values["total_rows"] = total_rows
    if valid_rows is not None:
        values["valid_rows"] = valid_rows
    if error_rows is not None:
        values["error_rows"] = error_rows
    if duplicate_rows is not None:
        values["duplicate_rows"] = duplicate_rows
    await db.execute(update(SqlImportBatch).where(SqlImportBatch.id == batch_id).values(**values))
    await db.commit()


async def _recompute_batch_counts_sql(db: AsyncSession, batch: SqlImportBatch) -> SqlImportBatch:
    """Fast SQL-side GROUP BY count recomputation — stays <20ms even for 50,000 rows."""
    grouped = (
        await db.execute(
            select(
                SqlImportStagingRow.source_table,
                SqlImportStagingRow.status,
                func.count(SqlImportStagingRow.id),
            )
            .where(SqlImportStagingRow.batch_id == batch.id)
            .group_by(SqlImportStagingRow.source_table, SqlImportStagingRow.status)
        )
    ).all()

    totals: Counter[str] = Counter()
    per_table: dict[str, dict[str, int | str]] = {}
    grand_total = 0

    for source_table, row_status, cnt in grouped:
        cnt_int = int(cnt)
        grand_total += cnt_int
        totals[row_status] += cnt_int
        bucket = per_table.setdefault(
            source_table,
            {
                "table": source_table,
                "label": TABLE_LABELS_TH.get(source_table, source_table),
                "total": 0,
                "valid": 0,
                "error": 0,
                "duplicate": 0,
                "skipped": 0,
                "imported": 0,
            },
        )
        bucket["total"] = int(bucket["total"]) + cnt_int
        if row_status in bucket:
            bucket[row_status] = int(bucket[row_status]) + cnt_int

    batch.total_rows = grand_total
    batch.valid_rows = totals["valid"]
    batch.error_rows = totals["error"]
    batch.duplicate_rows = totals["duplicate"]
    batch.skipped_rows = totals["skipped"]
    batch.imported_rows = totals["imported"]
    batch.table_summary = per_table
    await db.flush()
    return batch


def _validate_upload_bytes_preflight(raw_bytes: bytes) -> None:
    if not raw_bytes:
        raise SqlParseError("empty_sql_file", "ไฟล์ .sql ว่างเปล่า ไม่มีข้อมูลสำหรับนำเข้า")
    if len(raw_bytes) > MAX_SQL_FILE_BYTES:
        raise SqlParseError("sql_file_too_large", "ไฟล์ .sql มีขนาดใหญ่เกินขีดจำกัด 25 MB")
    if b"\x00" in raw_bytes:
        raise SqlParseError("invalid_binary_file", "พบไบต์ NUL ในไฟล์ กรุณาอัปโหลดไฟล์ .sql แบบข้อความเท่านั้น")


async def enqueue_sql_import_upload(
    db: AsyncSession,
    *,
    filename: str,
    raw_bytes: bytes,
    actor: User,
) -> SqlImportBatch:
    """Preflight-check file, spool safely to temp disk, create queued batch, and start background job.

    Returns immediately (<200ms) so HTTP requests never hit reverse-proxy timeouts.
    """
    _validate_upload_bytes_preflight(raw_bytes)
    safe_filename = re.sub(r"[^\w.\-ก-๙ ()]+", "_", filename.strip())[:255] or "upload.sql"
    checksum = hashlib.sha256(raw_bytes).hexdigest()
    now = datetime.now(timezone.utc)

    batch = SqlImportBatch(
        filename=safe_filename,
        file_checksum=checksum,
        file_size_bytes=len(raw_bytes),
        status="queued",
        progress_stage="uploading",
        progress_percent=5,
        processed_rows=0,
        progress_message=STAGE_LABELS_TH["uploading"],
        total_rows=0,
        created_by=actor.id,
        processing_started_at=now,
    )
    db.add(batch)
    await db.commit()
    await db.refresh(batch)

    # Spool raw bytes to isolated temp directory outside repo; background job removes file in finally.
    SPOOL_DIR.mkdir(parents=True, exist_ok=True)
    spool_path = SPOOL_DIR / f"{batch.id}.sql"
    spool_path.write_bytes(raw_bytes)

    task = asyncio.create_task(process_sql_import_job(batch.id, spool_path))
    _ACTIVE_IMPORT_TASKS.add(task)
    task.add_done_callback(_ACTIVE_IMPORT_TASKS.discard)
    return batch


async def process_sql_import_job(batch_id: uuid.UUID, spool_path: Path) -> None:
    """Background worker that runs all 8 real progress stages without blocking HTTP requests."""
    factory = get_session_factory()
    try:
        async with factory() as db:
            # Stage 2: Parsing SQL in worker thread
            await _update_batch_progress(
                db,
                batch_id,
                status="processing",
                stage="parsing",
                percent=12,
                message="กำลังอ่านข้อมูล SQL",
            )

            raw_bytes = await asyncio.to_thread(spool_path.read_bytes)

            loop = asyncio.get_running_loop()
            parse_progress_state = {"last_pct": 12}

            def _on_parse_progress(bytes_read: int, total_bytes: int, rows_so_far: int) -> None:
                if total_bytes <= 0:
                    return
                pct = 12 + int((bytes_read / total_bytes) * 16)  # 12% -> 28%
                if pct >= parse_progress_state["last_pct"] + 4:
                    parse_progress_state["last_pct"] = pct
                    # Fire-and-forget lightweight progress update from worker thread
                    async def _push():
                        try:
                            async with factory() as p_db:
                                await _update_batch_progress(
                                    p_db,
                                    batch_id,
                                    stage="parsing",
                                    percent=pct,
                                    processed_rows=rows_so_far,
                                    message=f"กำลังอ่านข้อมูล SQL (อ่านแล้ว {rows_so_far:,} แถว)",
                                )
                        except Exception:
                            pass

                    asyncio.run_coroutine_threadsafe(_push(), loop)

            parsed = await asyncio.to_thread(parse_sql_dump, raw_bytes, on_progress=_on_parse_progress)
            # Release raw bytes immediately to reduce peak memory
            del raw_bytes

            total_rows = len(parsed.rows)

            # Stage 3: Checking structure & calculating bounded DB query scope
            await db.execute(
                update(SqlImportBatch)
                .where(SqlImportBatch.id == batch_id)
                .values(
                    total_rows=total_rows,
                    processed_rows=0,
                    progress_stage="checking_structure",
                    progress_percent=32,
                    progress_message=f"กำลังตรวจสอบโครงสร้าง ({total_rows:,} แถว)",
                    ignored_tables={
                        "tables": parsed.ignored_tables,
                        "encoding": parsed.encoding_detected,
                        "skipped_statements": parsed.skipped_statements,
                        "file_warnings": parsed.file_warnings,
                    },
                )
            )
            await db.commit()

            tables_present = {r.source_table for r in parsed.rows}
            min_date: date | None = None
            max_date: date | None = None
            for r in parsed.rows:
                raw_d = _clean_str(r.data.get("idate"))
                if len(raw_d) == 10 and raw_d[4] == "-" and raw_d[7] == "-":
                    try:
                        d_obj = date(int(raw_d[:4]), int(raw_d[5:7]), int(raw_d[8:10]))
                        if 1900 <= d_obj.year <= 2200:
                            if min_date is None or d_obj < min_date:
                                min_date = d_obj
                            if max_date is None or d_obj > max_date:
                                max_date = d_obj
                    except ValueError:
                        pass

            # Stage 4: Duplicate pre-fetch (bounded to tables & date range in file)
            await _update_batch_progress(
                db,
                batch_id,
                stage="checking_duplicates",
                percent=40,
                processed_rows=0,
                total_rows=total_rows,
                message="กำลังตรวจสอบข้อมูลซ้ำกับฐานข้อมูลปัจจุบัน",
            )
            ctx = await _load_validation_context(db, tables_present, (min_date, max_date))

            # Order rows so data_all validates before data_split_patient
            ordered_parsed = sorted(
                parsed.rows,
                key=lambda r: (TABLE_COMMIT_ORDER.get(r.source_table, 99), r.row_index),
            )

            # Stage 5: Validating rows in chunks
            await _update_batch_progress(
                db,
                batch_id,
                stage="validating",
                percent=48,
                processed_rows=0,
                total_rows=total_rows,
                message=f"กำลังตรวจสอบความถูกต้อง (0 / {total_rows:,} แถว)",
            )

            seen_business_keys: dict[tuple[str, str], tuple[uuid.UUID, int]] = {}
            staged_afternoon_keys: set[tuple[uuid.UUID, date]] = set()
            confirm_ordinals: Counter[str] = Counter()

            prepared_records: list[dict[str, Any]] = []
            valid_cnt = 0
            error_cnt = 0
            dup_cnt = 0
            now_ts = datetime.now(timezone.utc)

            for idx_pos, prow in enumerate(ordered_parsed, start=1):
                row_id = uuid.uuid4()
                status, bkey, shash, errors, warnings, dup_info = _evaluate_single_row(
                    row_id=row_id,
                    row_index=prow.row_index,
                    source_table=prow.source_table,
                    data=prow.data,
                    base_warnings=prow.parse_warnings,
                    ctx=ctx,
                    seen_business_keys=seen_business_keys,
                    staged_afternoon_keys=staged_afternoon_keys,
                    confirm_ordinals=confirm_ordinals,
                )
                if status == "valid":
                    valid_cnt += 1
                elif status == "error":
                    error_cnt += 1
                elif status == "duplicate":
                    dup_cnt += 1

                prepared_records.append({
                    "id": row_id,
                    "batch_id": batch_id,
                    "row_index": prow.row_index,
                    "source_table": prow.source_table,
                    "business_key": bkey,
                    "source_key_hash": shash,
                    "status": status,
                    "previous_status": None,
                    "raw_data": prow.data,
                    "edited_data": prow.data,
                    "errors": errors,
                    "warnings": warnings,
                    "duplicate_info": dup_info,
                    "is_edited": False,
                    "updated_at": now_ts,
                })

                if idx_pos % (CHUNK_SIZE * 2) == 0 or idx_pos == total_rows:
                    pct = 48 + int((idx_pos / total_rows) * 20)  # 48% -> 68%
                    await _update_batch_progress(
                        db,
                        batch_id,
                        stage="validating",
                        percent=pct,
                        processed_rows=idx_pos,
                        total_rows=total_rows,
                        valid_rows=valid_cnt,
                        error_rows=error_cnt,
                        duplicate_rows=dup_cnt,
                        message=f"กำลังตรวจสอบความถูกต้อง ({idx_pos:,} / {total_rows:,} แถว)",
                    )
                    await asyncio.sleep(0)  # yield to event loop so status polling stays snappy

            # Release parsed list before bulk inserting
            del ordered_parsed
            del parsed

            # Stage 6: Bulk Core INSERT into sql_import_staging_rows in chunks
            await _update_batch_progress(
                db,
                batch_id,
                stage="staging_insert",
                percent=70,
                processed_rows=0,
                total_rows=total_rows,
                valid_rows=valid_cnt,
                error_rows=error_cnt,
                duplicate_rows=dup_cnt,
                message=f"กำลังบันทึกข้อมูลลง Staging (0 / {total_rows:,} แถว)",
            )

            insert_stmt = insert(SqlImportStagingRow)
            inserted_so_far = 0
            for start in range(0, total_rows, CHUNK_SIZE):
                chunk = prepared_records[start : start + CHUNK_SIZE]
                await db.execute(insert_stmt, chunk)
                inserted_so_far += len(chunk)
                pct = 70 + int((inserted_so_far / total_rows) * 24)  # 70% -> 94%
                await db.execute(
                    update(SqlImportBatch)
                    .where(SqlImportBatch.id == batch_id)
                    .values(
                        progress_stage="staging_insert",
                        progress_percent=pct,
                        processed_rows=inserted_so_far,
                        progress_message=f"กำลังบันทึกข้อมูลลง Staging ({inserted_so_far:,} / {total_rows:,} แถว)",
                    )
                )
                await db.commit()
                await asyncio.sleep(0)

            del prepared_records

            # Stage 7: Summarizing results
            await _update_batch_progress(
                db,
                batch_id,
                stage="summarizing",
                percent=96,
                processed_rows=total_rows,
                total_rows=total_rows,
                message="กำลังสร้างสรุปผล",
            )

            batch = await db.get(SqlImportBatch, batch_id)
            if batch and batch.status != "cancelled":
                await _recompute_batch_counts_sql(db, batch)
                finished_at = datetime.now(timezone.utc)
                batch.status = "validated"
                batch.progress_stage = "completed"
                batch.progress_percent = 100
                batch.processed_rows = batch.total_rows
                batch.progress_message = STAGE_LABELS_TH["completed"]
                batch.validated_at = finished_at
                batch.processing_finished_at = finished_at
                await db.commit()

    except BaseException as exc:
        _, code, message, ref_id = classify_import_exception(exc, context=f"background_job:{batch_id}")
        try:
            async with factory() as err_db:
                await err_db.execute(delete(SqlImportStagingRow).where(SqlImportStagingRow.batch_id == batch_id))
                await err_db.execute(
                    update(SqlImportBatch)
                    .where(SqlImportBatch.id == batch_id)
                    .values(
                        status="failed",
                        progress_stage="failed",
                        progress_message=message,
                        error_code=code,
                        error_message=message,
                        error_ref_id=ref_id,
                        processing_finished_at=datetime.now(timezone.utc),
                    )
                )
                await err_db.commit()
        except Exception:
            logger.exception("Failed to record batch failure state ref=%s batch=%s", ref_id, batch_id)
    finally:
        try:
            if spool_path.exists():
                spool_path.unlink()
        except OSError:
            pass


async def create_staging_batch_from_sql(
    db: AsyncSession,
    *,
    filename: str,
    raw_bytes: bytes,
    actor: User,
) -> SqlImportBatch:
    """Synchronous helper kept for direct unit/CLI testing; uses the same optimized bulk pipeline."""
    batch = await enqueue_sql_import_upload(db, filename=filename, raw_bytes=raw_bytes, actor=actor)
    # Wait for the spawned job to finish
    for _ in range(6000):
        await asyncio.sleep(0.05)
        await db.expire_all()
        refreshed = await db.get(SqlImportBatch, batch.id)
        if refreshed and refreshed.status not in ("queued", "processing"):
            if refreshed.status == "failed":
                raise SqlParseError(refreshed.error_code or "import_processing_failed", refreshed.error_message or "นำเข้าไม่สำเร็จ")
            return refreshed
    raise TimeoutError("import_job_timeout")


async def validate_batch(db: AsyncSession, batch: SqlImportBatch) -> SqlImportBatch:
    """Re-validate all non-skipped, non-imported rows in chunks using bounded DB queries and Core bulk updates."""
    if batch.status == "cancelled":
        raise HTTPException(status_code=409, detail="import_batch_cancelled")
    if batch.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="import_batch_processing")

    tables_present = set(
        (
            await db.scalars(
                select(SqlImportStagingRow.source_table)
                .where(SqlImportStagingRow.batch_id == batch.id)
                .distinct()
            )
        ).all()
    )
    ctx = await _load_validation_context(db, tables_present)

    seen_business_keys: dict[tuple[str, str], tuple[uuid.UUID, int]] = {}
    staged_afternoon_keys: set[tuple[uuid.UUID, date]] = set()
    confirm_ordinals: Counter[str] = Counter()
    wards_by_legacy = ctx["wards_by_legacy"]

    # Process table-by-table in dependency order using keyset pagination to keep memory flat
    ordered_tables = sorted(tables_present, key=lambda t: TABLE_COMMIT_ORDER.get(t, 99))
    now_ts = datetime.now(timezone.utc)

    tbl = SqlImportStagingRow.__table__
    update_stmt = (
        tbl.update()
        .where(tbl.c.id == bindparam("b_id"))
        .values(
            business_key=bindparam("b_business_key"),
            source_key_hash=bindparam("b_source_key_hash"),
            status=bindparam("b_status"),
            errors=bindparam("b_errors"),
            warnings=bindparam("b_warnings"),
            duplicate_info=bindparam("b_duplicate_info"),
            updated_at=now_ts,
        )
    )

    for source_table in ordered_tables:
        last_row_index = 0
        while True:
            chunk = (
                await db.execute(
                    select(
                        SqlImportStagingRow.id,
                        SqlImportStagingRow.row_index,
                        SqlImportStagingRow.status,
                        SqlImportStagingRow.edited_data,
                        SqlImportStagingRow.warnings,
                        SqlImportStagingRow.is_edited,
                    )
                    .where(
                        SqlImportStagingRow.batch_id == batch.id,
                        SqlImportStagingRow.source_table == source_table,
                        SqlImportStagingRow.row_index > last_row_index,
                    )
                    .order_by(SqlImportStagingRow.row_index)
                    .limit(CHUNK_SIZE)
                )
            ).all()
            if not chunk:
                break
            last_row_index = chunk[-1].row_index

            updates_payload: list[dict[str, Any]] = []
            for row_id, row_index, cur_status, edited_data, cur_warnings, is_edited in chunk:
                data = edited_data or {}
                if cur_status in ("skipped", "imported"):
                    if cur_status == "imported" and source_table == "data_all":
                        ward_obj = wards_by_legacy.get(_clean_str(data.get("ward")))
                        if ward_obj and _clean_str(data.get("wage_type_id")) == "3":
                            try:
                                staged_afternoon_keys.add((ward_obj.id, date.fromisoformat(_clean_str(data.get("idate")))))
                            except ValueError:
                                pass
                    continue

                base_warnings = []
                if not is_edited and cur_warnings:
                    base_warnings = [w for w in cur_warnings if w.get("code") == "column_count_mismatch"]

                new_status, bkey, shash, errors, warnings, dup_info = _evaluate_single_row(
                    row_id=row_id,
                    row_index=row_index,
                    source_table=source_table,
                    data=data,
                    base_warnings=base_warnings,
                    ctx=ctx,
                    seen_business_keys=seen_business_keys,
                    staged_afternoon_keys=staged_afternoon_keys,
                    confirm_ordinals=confirm_ordinals,
                )
                updates_payload.append({
                    "b_id": row_id,
                    "b_business_key": bkey,
                    "b_source_key_hash": shash,
                    "b_status": new_status,
                    "b_errors": errors,
                    "b_warnings": warnings,
                    "b_duplicate_info": dup_info,
                })

            if updates_payload:
                await db.execute(update_stmt, updates_payload)

    await _recompute_batch_counts_sql(db, batch)
    batch.validated_at = datetime.now(timezone.utc)
    if batch.status in ("uploaded", "queued", "processing"):
        batch.status = "validated"
    await db.flush()
    return batch


async def _revalidate_targeted_rows(
    db: AsyncSession,
    batch: SqlImportBatch,
    target_row_ids: set[uuid.UUID],
    affected_hashes: set[tuple[str, str]],
) -> None:
    """Fast O(k) targeted re-validation for edit/skip/restore on large batches (avoids scanning 50k rows)."""
    # Find all rows in this batch sharing any of the affected source_key_hashes + the target rows themselves
    candidate_ids = set(target_row_ids)
    for source_table, shash in affected_hashes:
        if shash:
            matched = (
                await db.scalars(
                    select(SqlImportStagingRow.id).where(
                        SqlImportStagingRow.batch_id == batch.id,
                        SqlImportStagingRow.source_table == source_table,
                        SqlImportStagingRow.source_key_hash == shash,
                    )
                )
            ).all()
            candidate_ids.update(matched)

    if not candidate_ids:
        await _recompute_batch_counts_sql(db, batch)
        return

    rows = (
        await db.scalars(
            select(SqlImportStagingRow)
            .where(SqlImportStagingRow.id.in_(candidate_ids))
            .order_by(SqlImportStagingRow.row_index)
        )
    ).all()

    tables_present = {r.source_table for r in rows}
    if "data_split_patient" in tables_present:
        tables_present.add("data_all")

    # Compute tight date bounds for these specific rows
    dates_found: list[date] = []
    for r in rows:
        raw_d = _clean_str((r.edited_data or {}).get("idate"))
        if len(raw_d) == 10 and raw_d[4] == "-" and raw_d[7] == "-":
            try:
                d_obj = date.fromisoformat(raw_d)
                if 1900 <= d_obj.year <= 2200:
                    dates_found.append(d_obj)
            except ValueError:
                pass
    bounds = (min(dates_found), max(dates_found)) if dates_found else (None, None)
    ctx = await _load_validation_context(db, tables_present, bounds)

    # Check if any newly computed hash matches another active row outside candidate_ids
    seen_business_keys: dict[tuple[str, str], tuple[uuid.UUID, int]] = {}
    staged_afternoon_keys: set[tuple[uuid.UUID, date]] = set()
    confirm_ordinals: Counter[str] = Counter()

    # Pre-seed staged afternoon keys for data_split_patient if needed
    if "data_split_patient" in tables_present and ctx["afternoon_shift"]:
        for r in rows:
            if r.source_table == "data_split_patient":
                w_code = _clean_str((r.edited_data or {}).get("ward"))
                d_str = _clean_str((r.edited_data or {}).get("idate"))
                ward = ctx["wards_by_legacy"].get(w_code)
                if ward and len(d_str) == 10:
                    try:
                        d_obj = date.fromisoformat(d_str)
                        af_hash = _business_key_hash("data_all", w_code, d_obj.isoformat(), 3)
                        exists_staged = await db.scalar(
                            select(SqlImportStagingRow.id).where(
                                SqlImportStagingRow.batch_id == batch.id,
                                SqlImportStagingRow.source_table == "data_all",
                                SqlImportStagingRow.source_key_hash == af_hash,
                                SqlImportStagingRow.status.in_(("valid", "imported")),
                            ).limit(1)
                        )
                        if exists_staged:
                            staged_afternoon_keys.add((ward.id, d_obj))
                    except ValueError:
                        pass

    for row in rows:
        if row.status in ("skipped", "imported"):
            continue
        base_warnings = [] if row.is_edited else [w for w in (row.warnings or []) if w.get("code") == "column_count_mismatch"]

        # Check if another non-skipped earlier row in the batch already holds this key
        new_status, bkey, shash, errors, warnings, dup_info = _evaluate_single_row(
            row_id=row.id,
            row_index=row.row_index,
            source_table=row.source_table,
            data=row.edited_data or {},
            base_warnings=base_warnings,
            ctx=ctx,
            seen_business_keys=seen_business_keys,
            staged_afternoon_keys=staged_afternoon_keys,
            confirm_ordinals=confirm_ordinals,
        )
        if not errors and dup_info is None and shash:
            earlier = (
                await db.execute(
                    select(SqlImportStagingRow.id, SqlImportStagingRow.row_index)
                    .where(
                        SqlImportStagingRow.batch_id == batch.id,
                        SqlImportStagingRow.source_table == row.source_table,
                        SqlImportStagingRow.source_key_hash == shash,
                        SqlImportStagingRow.status.notin_(("skipped", "error")),
                        SqlImportStagingRow.id != row.id,
                        SqlImportStagingRow.row_index < row.row_index,
                    )
                    .order_by(SqlImportStagingRow.row_index)
                    .limit(1)
                )
            ).first()
            if earlier:
                new_status = "duplicate"
                dup_info = {
                    "conflict_type": "duplicate_in_file",
                    "summary": f"ซ้ำกับแถวที่ {earlier.row_index} ในไฟล์เดียวกัน ({bkey})",
                    "existing_row_index": earlier.row_index,
                    "existing_id": str(earlier.id),
                }

        row.business_key = bkey
        row.source_key_hash = shash
        row.status = new_status
        row.errors = errors
        row.warnings = warnings
        row.duplicate_info = dup_info

    await db.flush()
    await _recompute_batch_counts_sql(db, batch)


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
    if batch.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="import_batch_processing")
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

    old_hash = row.source_key_hash
    allowed_fields = {f["field"] for f in get_editable_fields_for_table(row.source_table)}
    merged = dict(row.edited_data or {})
    for key, val in edited_data.items():
        clean_key = key.strip()
        if clean_key in FORBIDDEN_CREDENTIAL_FIELDS or clean_key not in allowed_fields:
            continue
        merged[clean_key] = None if val is None else str(val)

    row.edited_data = merged
    row.is_edited = True
    if row.status == "skipped":
        row.status = "pending"
        row.previous_status = None

    await db.flush()
    affected_hashes = {(row.source_table, old_hash)} if old_hash else set()
    await _revalidate_targeted_rows(db, batch, {row.id}, affected_hashes)
    if row.source_key_hash and row.source_key_hash != old_hash:
        await _revalidate_targeted_rows(db, batch, {row.id}, {(row.source_table, row.source_key_hash)})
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

    conflict_type = dup.get("conflict_type", "unknown")
    existing_id_raw = dup.get("existing_id")

    if conflict_type == "duplicate_in_file" and existing_id_raw and not existing_data:
        try:
            other_row = await db.get(SqlImportStagingRow, uuid.UUID(str(existing_id_raw)))
            if other_row:
                existing_data = dict(other_row.edited_data or {})
        except ValueError:
            pass
    elif conflict_type == "existing_in_db":
        staged = row.edited_data or {}
        ward_code = _clean_str(staged.get("ward"))
        if row.source_table == "data_all" and existing_id_raw:
            try:
                existing_entry = await db.get(DailyEntry, uuid.UUID(str(existing_id_raw)))
            except ValueError:
                existing_entry = None
            if existing_entry:
                ward = await db.get(Ward, existing_entry.ward_id)
                shift = await db.get(ShiftType, existing_entry.shift_type_id)
                existing_data = _format_db_daily_entry(
                    existing_entry,
                    ward.legacy_code or ward.code if ward else ward_code,
                    shift.legacy_shift_id if shift else None,
                )
        elif row.source_table == "data_split_patient" and existing_id_raw:
            try:
                entry_uuid = uuid.UUID(str(existing_id_raw))
                specs = (await db.scalars(select(SpecialtyCount).where(SpecialtyCount.entry_id == entry_uuid))).all()
                spec_map = {(s.specialty_code, s.category_code): s.count_value for s in specs}
                existing_data = {"ward": ward_code, "idate": _clean_str(staged.get("idate"))}
                for code in SPECIALTY_CODES:
                    for cat in ("n", "s"):
                        existing_data[f"{code}_{cat}"] = str(spec_map.get((code, cat), 0))
            except ValueError:
                pass
        elif row.source_table == "pressure" and existing_id_raw and ":" in str(existing_id_raw):
            w_str, d_str = str(existing_id_raw).split(":", 1)
            try:
                p_row = await db.scalar(
                    select(PressureDaily).where(
                        PressureDaily.ward_id == uuid.UUID(w_str),
                        PressureDaily.service_date == date.fromisoformat(d_str),
                    )
                )
                if p_row:
                    existing_data = {
                        "ward": ward_code,
                        "idate": d_str,
                        "do_pressure": str(p_row.stage2_4_cases),
                        "risk_pressure": str(p_row.at_risk_patient_days),
                    }
            except ValueError:
                pass
        elif row.source_table == "readmit" and existing_id_raw and ":" in str(existing_id_raw):
            w_str, m_str = str(existing_id_raw).split(":", 1)
            try:
                r_row = await db.scalar(
                    select(ReadmissionMonthly).where(
                        ReadmissionMonthly.ward_id == uuid.UUID(w_str),
                        ReadmissionMonthly.reporting_month == date.fromisoformat(m_str),
                    )
                )
                if r_row:
                    existing_data = {
                        "ward": ward_code,
                        "month1": m_str[:7],
                        "idate": r_row.legacy_service_date.isoformat() if r_row.legacy_service_date else "",
                        "readmit_amount": str(r_row.readmit_count),
                        "discharge_amount": str(r_row.discharge_count),
                    }
            except ValueError:
                pass
        elif row.source_table == "tb_news" and existing_id_raw:
            try:
                ann = await db.get(Announcement, uuid.UUID(str(existing_id_raw)))
                if ann:
                    existing_data = {
                        "id": _clean_str(staged.get("id")),
                        "title_news": ann.title,
                        "detail_news": ann.body,
                        "status_news": "1" if ann.published else "0",
                        "date_news": ann.created_at.astimezone(BANGKOK_TZ).date().isoformat(),
                        "time_news": ann.created_at.astimezone(BANGKOK_TZ).strftime("%H:%M:%S"),
                        "user_update": ann.publisher_username or "",
                    }
            except ValueError:
                pass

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
        "conflict_type": conflict_type,
        "summary": dup.get("summary", "พบข้อมูลซ้ำ"),
        "existing_id": existing_id_raw,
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
    if batch.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="import_batch_processing")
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
    affected_hashes: set[tuple[str, str]] = set()
    for row in targets:
        if row.status in ("imported", "skipped"):
            continue
        row.previous_status = row.status
        row.status = "skipped"
        affected += 1
        if row.source_key_hash:
            affected_hashes.add((row.source_table, row.source_key_hash))

    await db.flush()
    if affected_hashes:
        await _revalidate_targeted_rows(db, batch, set(), affected_hashes)
    else:
        await _recompute_batch_counts_sql(db, batch)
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
    if batch.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="import_batch_processing")

    result = await db.execute(
        update(SqlImportStagingRow)
        .where(
            SqlImportStagingRow.batch_id == batch.id,
            SqlImportStagingRow.status == "error",
        )
        .values(previous_status="error", status="skipped", updated_at=datetime.now(timezone.utc))
    )
    affected = int(result.rowcount or 0)
    await _recompute_batch_counts_sql(db, batch)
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
    if batch.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="import_batch_processing")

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
    restored_ids: set[uuid.UUID] = set()
    affected_hashes: set[tuple[str, str]] = set()
    for row in targets:
        row.status = "pending"
        row.previous_status = None
        affected += 1
        restored_ids.add(row.id)
        if row.source_key_hash:
            affected_hashes.add((row.source_table, row.source_key_hash))

    await db.flush()
    if restored_ids:
        if len(restored_ids) <= 500:
            await _revalidate_targeted_rows(db, batch, restored_ids, affected_hashes)
        else:
            await validate_batch(db, batch)
    else:
        await _recompute_batch_counts_sql(db, batch)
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
    batch.progress_stage = "completed"
    batch.progress_percent = 100
    batch.progress_message = "ยกเลิกการนำเข้าแล้ว"
    batch.cancelled_at = datetime.now(timezone.utc)
    batch.valid_rows = 0
    batch.error_rows = 0
    batch.duplicate_rows = 0
    batch.skipped_rows = 0
    batch.table_summary = None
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
    if batch.status in ("queued", "processing"):
        raise HTTPException(status_code=409, detail="import_batch_processing")

    # Always re-validate against the live DB right before commit to prevent races/duplicates
    await validate_batch(db, batch)

    valid_count = int(
        await db.scalar(
            select(func.count(SqlImportStagingRow.id)).where(
                SqlImportStagingRow.batch_id == batch.id,
                SqlImportStagingRow.status == "valid",
            )
        )
        or 0
    )
    if valid_count == 0:
        await db.commit()
        raise HTTPException(status_code=409, detail="no_valid_rows_to_import")

    wards_by_legacy = {w.legacy_code: w for w in (await db.scalars(select(Ward))).all() if w.legacy_code}
    shifts_by_legacy = {s.legacy_shift_id: s for s in (await db.scalars(select(ShiftType))).all() if s.legacy_shift_id is not None}
    afternoon_shift = shifts_by_legacy.get(3)

    migration_batch = MigrationBatch(
        source_system=SOURCE_SYSTEM,
        source_checksum=batch.file_checksum,
        state="running",
        rows_seen=batch.total_rows,
        rows_imported=0,
        rows_rejected=batch.error_rows,
        rows_skipped=batch.skipped_rows + batch.duplicate_rows,
        rows_failed=batch.error_rows,
        created_by=actor.id,
    )
    db.add(migration_batch)
    await db.flush()

    imported_by_table: Counter[str] = Counter()
    created_entries_by_key: dict[tuple[uuid.UUID, date, int], uuid.UUID] = {}
    now_ts = datetime.now(timezone.utc)

    ordered_tables = sorted(TABLE_COMMIT_ORDER.keys(), key=lambda t: TABLE_COMMIT_ORDER[t])

    for table in ordered_tables:
        last_row_index = 0
        while True:
            chunk_rows = (
                await db.scalars(
                    select(SqlImportStagingRow)
                    .where(
                        SqlImportStagingRow.batch_id == batch.id,
                        SqlImportStagingRow.source_table == table,
                        SqlImportStagingRow.status == "valid",
                        SqlImportStagingRow.row_index > last_row_index,
                    )
                    .order_by(SqlImportStagingRow.row_index)
                    .limit(CHUNK_SIZE)
                )
            ).all()
            if not chunk_rows:
                break
            last_row_index = chunk_rows[-1].row_index

            entry_inserts: list[dict[str, Any]] = []
            event_inserts: list[dict[str, Any]] = []
            keymap_inserts: list[dict[str, Any]] = []
            spec_inserts: list[dict[str, Any]] = []
            pressure_inserts: list[dict[str, Any]] = []
            readmit_inserts: list[dict[str, Any]] = []
            ann_inserts: list[dict[str, Any]] = []
            confirm_inserts: list[dict[str, Any]] = []
            imported_row_ids: list[uuid.UUID] = []

            for row in chunk_rows:
                data = row.edited_data or {}

                if table == "data_all":
                    ward = wards_by_legacy[_clean_str(data.get("ward"))]
                    shift = shifts_by_legacy[int(_clean_str(data.get("wage_type_id")))]
                    service_date = date.fromisoformat(_clean_str(data.get("idate")))
                    raw_bed = _clean_str(data.get("amount_bed"))
                    amount_bed = None if _is_null(raw_bed) else int(raw_bed)
                    entry_status = "confirmed" if _clean_str(data.get("i_status")) == "1" else "unconfirmed"
                    last_dt = _parse_timestamp(_clean_str(data.get("last_date"))) if _clean_str(data.get("last_date")) not in MISSING_TIME_TOKENS else None
                    entry_id = uuid.uuid4()
                    created_entries_by_key[(ward.id, service_date, shift.id)] = entry_id

                    rec: dict[str, Any] = {
                        "id": entry_id,
                        "ward_id": ward.id,
                        "service_date": service_date,
                        "shift_type_id": shift.id,
                        "status": entry_status,
                        "version": 1,
                        "amount_bed": amount_bed,
                        "created_by": actor.id,
                        "updated_by": actor.id,
                        "created_at": now_ts,
                        "updated_at": now_ts,
                        "legacy_updated_at": last_dt,
                    }
                    for field in COUNTER_FIELDS:
                        rec[field] = int(_clean_str(data.get(field)))
                    entry_inserts.append(rec)

                    event_inserts.append({
                        "id": uuid.uuid4(),
                        "entry_id": entry_id,
                        "actor_id": actor.id,
                        "action_code": "created",
                        "from_status": None,
                        "to_status": entry_status,
                        "reason": f"นำเข้าจากไฟล์ SQL ({batch.filename})",
                        "occurred_at": now_ts,
                    })
                    if row.source_key_hash:
                        keymap_inserts.append({
                            "id": uuid.uuid4(),
                            "source_system": SOURCE_SYSTEM,
                            "source_table": "data_all",
                            "source_key_hash": row.source_key_hash,
                            "target_table": "daily_entries",
                            "target_id": entry_id,
                            "migration_batch_id": migration_batch.id,
                        })

                elif table == "data_split_patient":
                    ward = wards_by_legacy[_clean_str(data.get("ward"))]
                    service_date = date.fromisoformat(_clean_str(data.get("idate")))
                    entry_id = created_entries_by_key.get((ward.id, service_date, afternoon_shift.id))
                    if entry_id is None:
                        entry_id = await db.scalar(
                            select(DailyEntry.id).where(
                                DailyEntry.ward_id == ward.id,
                                DailyEntry.service_date == service_date,
                                DailyEntry.shift_type_id == afternoon_shift.id,
                            )
                        )
                    if entry_id is None:
                        raise HTTPException(status_code=409, detail="afternoon_entry_not_found")
                    for code in SPECIALTY_CODES:
                        for cat in ("n", "s"):
                            spec_inserts.append({
                                "entry_id": entry_id,
                                "specialty_code": code,
                                "category_code": cat,
                                "count_value": int(_clean_str(data.get(f"{code}_{cat}"))),
                            })
                    if row.source_key_hash:
                        keymap_inserts.append({
                            "id": uuid.uuid4(),
                            "source_system": SOURCE_SYSTEM,
                            "source_table": "data_split_patient",
                            "source_key_hash": row.source_key_hash,
                            "target_table": "specialty_counts",
                            "target_id": entry_id,
                            "migration_batch_id": migration_batch.id,
                        })

                elif table == "pressure":
                    ward = wards_by_legacy[_clean_str(data.get("ward"))]
                    service_date = date.fromisoformat(_clean_str(data.get("idate")))
                    pressure_inserts.append({
                        "ward_id": ward.id,
                        "service_date": service_date,
                        "stage2_4_cases": int(_clean_str(data.get("do_pressure"))),
                        "at_risk_patient_days": int(_clean_str(data.get("risk_pressure"))),
                        "updated_by": actor.id,
                        "updated_at": now_ts,
                    })
                    if row.source_key_hash:
                        keymap_inserts.append({
                            "id": uuid.uuid4(),
                            "source_system": SOURCE_SYSTEM,
                            "source_table": "pressure",
                            "source_key_hash": row.source_key_hash,
                            "target_table": "pressure_daily",
                            "target_id": _composite_target_uuid("pressure_daily", ward.id, service_date),
                            "migration_batch_id": migration_batch.id,
                        })

                elif table == "readmit":
                    ward = wards_by_legacy[_clean_str(data.get("ward"))]
                    reporting_month = date.fromisoformat(f"{_clean_str(data.get('month1'))}-01")
                    raw_idate = _clean_str(data.get("idate"))
                    legacy_idate = None if (raw_idate in NULL_TOKENS or raw_idate == "0000-00-00") else date.fromisoformat(raw_idate)
                    readmit_inserts.append({
                        "ward_id": ward.id,
                        "reporting_month": reporting_month,
                        "readmit_count": int(_clean_str(data.get("readmit_amount"))),
                        "discharge_count": int(_clean_str(data.get("discharge_amount"))),
                        "updated_by": actor.id,
                        "updated_at": now_ts,
                        "legacy_service_date": legacy_idate,
                    })
                    if row.source_key_hash:
                        keymap_inserts.append({
                            "id": uuid.uuid4(),
                            "source_system": SOURCE_SYSTEM,
                            "source_table": "readmit",
                            "source_key_hash": row.source_key_hash,
                            "target_table": "readmission_monthly",
                            "target_id": _composite_target_uuid("readmission_monthly", ward.id, reporting_month),
                            "migration_batch_id": migration_batch.id,
                        })

                elif table == "tb_news":
                    news_date = date.fromisoformat(_clean_str(data.get("date_news")))
                    raw_time = _clean_str(data.get("time_news"))
                    news_time = time(0, 0, 0) if _is_null(raw_time) else time.fromisoformat(raw_time)
                    created_dt = datetime.combine(news_date, news_time, tzinfo=BANGKOK_TZ)
                    ann_id = uuid.uuid4()
                    ann_inserts.append({
                        "id": ann_id,
                        "title": _clean_str(data.get("title_news")),
                        "body": _clean_str(data.get("detail_news")),
                        "published": _clean_str(data.get("status_news")) == "1",
                        "version": 1,
                        "created_at": created_dt,
                        "updated_by": actor.id,
                        "publisher_username": None,
                    })
                    if row.source_key_hash:
                        keymap_inserts.append({
                            "id": uuid.uuid4(),
                            "source_system": SOURCE_SYSTEM,
                            "source_table": "tb_news",
                            "source_key_hash": row.source_key_hash,
                            "target_table": "announcements",
                            "target_id": ann_id,
                            "migration_batch_id": migration_batch.id,
                        })

                elif table == "data_confirm":
                    ward = wards_by_legacy[_clean_str(data.get("ward"))]
                    service_date = date.fromisoformat(_clean_str(data.get("idate")))
                    legacy_shift_id = int(_clean_str(data.get("wage_type_id")))
                    shift = shifts_by_legacy[legacy_shift_id]
                    entry_id = created_entries_by_key.get((ward.id, service_date, shift.id))
                    if entry_id is None:
                        entry_id = await db.scalar(
                            select(DailyEntry.id).where(
                                DailyEntry.ward_id == ward.id,
                                DailyEntry.service_date == service_date,
                                DailyEntry.shift_type_id == shift.id,
                            )
                        )
                    raw_cdate = _clean_str(data.get("cdate"))
                    confirmed_at = None if raw_cdate in MISSING_TIME_TOKENS else _parse_timestamp(raw_cdate)
                    raw_cuser = _clean_str(data.get("cuser"))
                    confirm_inserts.append({
                        "id": uuid.uuid4(),
                        "source_row_hash": row.source_key_hash or _confirm_row_hash(data, row.row_index),
                        "migration_batch_id": migration_batch.id,
                        "entry_id": entry_id,
                        "ward_id": ward.id,
                        "service_date": service_date,
                        "legacy_shift_id": legacy_shift_id,
                        "legacy_account_ref": None if _is_null(raw_cuser) else raw_cuser,
                        "actor_id": None,
                        "confirmed_at": confirmed_at,
                    })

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

                imported_row_ids.append(row.id)
                imported_by_table[table] += 1

            # Execute Core bulk inserts per chunk
            if entry_inserts:
                await db.execute(insert(DailyEntry), entry_inserts)
            if event_inserts:
                await db.execute(insert(SubmissionEvent), event_inserts)
            if spec_inserts:
                await db.execute(insert(SpecialtyCount), spec_inserts)
            if pressure_inserts:
                await db.execute(insert(PressureDaily), pressure_inserts)
            if readmit_inserts:
                await db.execute(insert(ReadmissionMonthly), readmit_inserts)
            if ann_inserts:
                await db.execute(insert(Announcement), ann_inserts)
            if confirm_inserts:
                await db.execute(insert(LegacyConfirmationRecord), confirm_inserts)
            if keymap_inserts:
                await db.execute(insert(LegacyKeyMap), keymap_inserts)
            if imported_row_ids:
                await db.execute(
                    update(SqlImportStagingRow)
                    .where(SqlImportStagingRow.id.in_(imported_row_ids))
                    .values(status="imported", updated_at=now_ts)
                )

    committed_count = sum(imported_by_table.values())
    await _recompute_batch_counts_sql(db, batch)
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

    last_row_index = 0
    while True:
        chunk = (
            await db.execute(
                select(
                    SqlImportStagingRow.row_index,
                    SqlImportStagingRow.source_table,
                    SqlImportStagingRow.business_key,
                    SqlImportStagingRow.status,
                    SqlImportStagingRow.errors,
                    SqlImportStagingRow.duplicate_info,
                    SqlImportStagingRow.warnings,
                    SqlImportStagingRow.is_edited,
                )
                .where(
                    SqlImportStagingRow.batch_id == batch.id,
                    SqlImportStagingRow.status.in_(("error", "duplicate", "skipped")),
                    SqlImportStagingRow.row_index > last_row_index,
                )
                .order_by(SqlImportStagingRow.row_index)
                .limit(CHUNK_SIZE)
            )
        ).all()
        if not chunk:
            break
        last_row_index = chunk[-1].row_index

        for row_index, source_table, bkey, row_status, errs, dup_info, warns, is_edited in chunk:
            error_codes = "; ".join(str(e.get("code", "")) for e in (errs or []))
            details_parts = [f"[{e.get('field', '')}] {e.get('message', '')}" for e in (errs or [])]
            if dup_info:
                if not error_codes:
                    error_codes = str(dup_info.get("conflict_type", "duplicate"))
                details_parts.append(str(dup_info.get("summary", "พบข้อมูลซ้ำ")))
            warn_text = "; ".join(str(w.get("message", "")) for w in (warns or []))
            writer.writerow([
                row_index,
                source_table,
                bkey or "",
                STATUS_LABELS_TH.get(row_status, row_status),
                error_codes,
                " | ".join(details_parts),
                warn_text,
                "ใช่" if is_edited else "ไม่ใช่",
            ])

    short_id = str(batch.id)[:8]
    filename = f"import-error-report-{short_id}.csv"
    return filename, ("\ufeff" + buf.getvalue()).encode("utf-8")
