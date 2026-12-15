"""High-speed safe lexical SQL dump parser for legacy inpatient MySQL dumps.

SECURITY INVARIANT:
This module NEVER executes SQL against any database engine. It scans text in memory
with compiled regular expressions and extracts only INSERT/REPLACE value tuples for
an explicit allowlist of legacy tables, while stripping credential fields and ignoring
administrative/DDL statements.
"""
from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass, field
from typing import Callable

from app.schemas import COUNTER_FIELDS, SPECIALTY_CODES

MAX_SQL_FILE_BYTES = 25 * 1024 * 1024  # 25 MB safety limit
MAX_STAGING_ROWS = 50_000

FORBIDDEN_CREDENTIAL_FIELDS = frozenset({"pass_login", "password", "password_hash", "passwd", "pwd"})

PHP_COUNTER_ALIASES: dict[str, str] = {
    f"{metric}_{group}": f"{group}_{metric}"
    for group in ("pt", "nb")
    for metric in ("on", "in", "move", "home", "move_b", "send", "dead", "non_voluntary", "ad")
}

SPLIT_FIELDS: tuple[str, ...] = tuple(
    f"{code}_{category}" for category in ("n", "s") for code in SPECIALTY_CODES
)

# Exact legacy column orders from docs/rea/database/LEGACY_DATA_DICTIONARY.md
DEFAULT_TABLE_COLUMNS: dict[str, tuple[str, ...]] = {
    "data_all": (
        "ward",
        "idate",
        "wage_type_id",
        "on_pt",
        "on_nb",
        "in_pt",
        "in_nb",
        "move_pt",
        "move_nb",
        "home_pt",
        "home_nb",
        "move_b_pt",
        "move_b_nb",
        "send_pt",
        "send_nb",
        "dead_pt",
        "dead_nb",
        "non_voluntary_pt",
        "non_voluntary_nb",
        "ad_pt",
        "ad_nb",
        "patient_type5",
        "patient_type4",
        "patient_type3",
        "patient_type2",
        "patient_type1",
        "amount_bed",
        "em_hn",
        "em_rn",
        "em_tn",
        "em_pn",
        "em_aid",
        "i_status",
        "last_date",
        "user_update",
    ),
    "data_split_patient": ("ward", "idate", *SPLIT_FIELDS),
    "pressure": ("ward", "idate", "do_pressure", "risk_pressure"),
    "readmit": ("ward", "month1", "idate", "readmit_amount", "discharge_amount"),
    "tb_news": ("id", "title_news", "detail_news", "status_news", "date_news", "time_news", "user_update"),
    "data_confirm": ("ward", "idate", "wage_type_id", "cdate", "cuser"),
}

SUPPORTED_TABLES: tuple[str, ...] = tuple(DEFAULT_TABLE_COLUMNS.keys())

IGNORED_TABLE_REASONS: dict[str, str] = {
    "account": "ข้ามตารางบัญชีผู้ใช้และรหัสผ่านเพื่อความปลอดภัย (จัดการบัญชีผ่านหน้าจัดการผู้ใช้)",
    "ward": "ข้ามตารางข้อมูลหอผู้ป่วยอ้างอิง (จัดการผ่านหน้าจัดการหอผู้ป่วยและเวร)",
    "wage_type": "ข้ามตารางประเภทเวรอ้างอิง (จัดการผ่านหน้าจัดการหอผู้ป่วยและเวร)",
    "tb_month": "ข้ามตารางเดือนอ้างอิง (ระบบใหม่คำนวณชื่อเดือนอัตโนมัติ)",
}

TABLE_LABELS_TH: dict[str, str] = {
    "data_all": "ข้อมูลผู้ป่วยในประจำเวร (data_all)",
    "data_split_patient": "ข้อมูลแยกตามสาขา (data_split_patient)",
    "pressure": "ตัวชี้วัดแผลกดทับ (pressure)",
    "readmit": "ตัวชี้วัดกลับมารักษาซ้ำ (readmit)",
    "tb_news": "ข่าวประชาสัมพันธ์ (tb_news)",
    "data_confirm": "ประวัติการยืนยันข้อมูล (data_confirm)",
}

# Precompiled fast C-level regexes for scanning SQL dumps without creating millions of Token objects
_SKIP_WS_COMMENT_RE = re.compile(
    r"(?:\s+|/\*[\s\S]*?\*/|--(?:[ \t\r\n-][^\n]*)?(?:\n|$)|#[^\n]*(?:\n|$))*"
)
_INSERT_HEADER_RE = re.compile(
    r"(?is)\b(?:INSERT|REPLACE)\b"
    r"(?:\s+(?:LOW_PRIORITY|DELAYED|HIGH_PRIORITY|IGNORE|QUICK))*"
    r"(?:\s+INTO)?"
    r"\s+(?:(?:`[^`]+`|\"[^\"]+\"|[A-Za-z_][A-Za-z0-9_$]*)\s*\.\s*)?"
    r"(?P<table>`[^`]+`|\"[^\"]+\"|[A-Za-z_][A-Za-z0-9_$]*)"
    r"(?:\s*\((?P<cols>[^)]*)\))?"
    r"\s+VALUES?\s*"
)
_COL_IDENT_RE = re.compile(r"`([^`]+)`|\"([^\"]+)\"|([A-Za-z_][A-Za-z0-9_$]*)")
# Fast scanner inside VALUES (...) tuples: matches string literals, numbers, keywords, or parens/commas/semicolons
_TUPLE_CELL_RE = re.compile(
    r"\s*(?:"
    r"(?:_[A-Za-z0-9]+|N)?'(?P<squote>(?:\\.|''|[^'\\])*)'"
    r"|\"(?P<dquote>(?:\\.|\"\"|[^\"\\])*)\""
    r"|(?P<null>\b(?:NULL|DEFAULT)\b)"
    r"|(?P<num>[+-]?\d+(?:\.\d+)?)"
    r"|(?P<bare>[^,\s()]+)"
    r")\s*(?P<sep>[,\)])",
    re.IGNORECASE,
)
_SKIP_TO_SEMI_RE = re.compile(
    r"(?:'(?:\\.|''|[^'\\])*'|\"(?:\\.|\"\"|[^\"\\])*\"|/\*[\s\S]*?\*/|--[^\n]*|#[^\n]*|[^;'\"]|/(?!\*))*;?"
)
_UNESCAPE_SINGLE_RE = re.compile(r"\\(.)|''")
_UNESCAPE_DOUBLE_RE = re.compile(r'\\(.)|""')

_MYSQL_ESCAPES = {
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "0": "",
    "\\": "\\",
    "'": "'",
    '"': '"',
    "b": "\b",
    "Z": "\x1a",
}


def _unescape_single(value: str) -> str:
    if "\\" not in value and "''" not in value:
        return value
    return _UNESCAPE_SINGLE_RE.sub(lambda m: _MYSQL_ESCAPES.get(m.group(1), m.group(1)) if m.group(1) is not None else "'", value)


def _unescape_double(value: str) -> str:
    if "\\" not in value and '""' not in value:
        return value
    return _UNESCAPE_DOUBLE_RE.sub(lambda m: _MYSQL_ESCAPES.get(m.group(1), m.group(1)) if m.group(1) is not None else '"', value)


class SqlParseError(ValueError):
    """Raised when an uploaded SQL file fails safety or structural checks."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ParsedSqlRow:
    row_index: int
    source_table: str
    data: dict[str, str | None]
    parse_warnings: list[dict[str, str]] = field(default_factory=list)


@dataclass
class ParsedSqlDump:
    checksum: str
    file_size_bytes: int
    encoding_detected: str
    rows: list[ParsedSqlRow]
    ignored_tables: dict[str, dict[str, object]]
    skipped_statements: int
    file_warnings: list[str]


def decode_sql_bytes(raw: bytes) -> tuple[str, str]:
    if not raw:
        raise SqlParseError("empty_sql_file", "ไฟล์ .sql ว่างเปล่า ไม่มีข้อมูลสำหรับนำเข้า")
    if len(raw) > MAX_SQL_FILE_BYTES:
        raise SqlParseError("sql_file_too_large", "ไฟล์ .sql มีขนาดใหญ่เกินขีดจำกัด 25 MB")
    if b"\x00" in raw:
        raise SqlParseError("invalid_binary_file", "พบไบต์ NUL ในไฟล์ กรุณาอัปโหลดไฟล์ .sql แบบข้อความเท่านั้น")

    for encoding in ("utf-8-sig", "utf-8", "cp874", "tis-620"):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise SqlParseError("unsupported_sql_encoding", "ไม่สามารถอ่านรหัสภาษาในไฟล์ .sql ได้ (รองรับ UTF-8 และ TIS-620/Windows-874)")


def _normalize_column_name(table: str, col: str) -> str:
    cleaned = col.strip().lower()
    if table == "data_all":
        return PHP_COUNTER_ALIASES.get(cleaned, cleaned)
    return cleaned


_CANONICAL_COLUMNS_CACHE: dict[str, tuple[str, ...]] = {
    table: tuple(_normalize_column_name(table, c) for c in cols)
    for table, cols in DEFAULT_TABLE_COLUMNS.items()
}


def _strip_ident(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == "`" and s[-1] == "`":
        return s[1:-1].replace("``", "`").strip().lower()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('""', '"').strip().lower()
    return s.lower()


def _parse_single_tuple_fallback(text: str, pos: int) -> tuple[list[str | None], int]:
    """Fallback parser for unusual tuples containing nested expressions like NOW() or CONCAT()."""
    n = len(text)
    if pos >= n or text[pos] != "(":
        return [], pos
    pos += 1
    values: list[str | None] = []
    buf: list[str] = []
    depth = 0
    in_quote: str | None = None

    while pos < n:
        ch = text[pos]
        if in_quote:
            if ch == "\\" and pos + 1 < n:
                buf.append(_MYSQL_ESCAPES.get(text[pos + 1], text[pos + 1]))
                pos += 2
                continue
            if ch == in_quote:
                if pos + 1 < n and text[pos + 1] == in_quote:
                    buf.append(in_quote)
                    pos += 2
                    continue
                in_quote = None
                pos += 1
                continue
            buf.append(ch)
            pos += 1
            continue

        if ch in ("'", '"'):
            in_quote = ch
            pos += 1
            continue
        if ch == "(":
            depth += 1
            buf.append(ch)
            pos += 1
            continue
        if ch == ")":
            if depth == 0:
                raw_cell = "".join(buf).strip()
                if values or raw_cell:
                    values.append(None if raw_cell.upper() in ("NULL", "DEFAULT") else raw_cell)
                return values, pos + 1
            depth -= 1
            buf.append(ch)
            pos += 1
            continue
        if ch == "," and depth == 0:
            raw_cell = "".join(buf).strip()
            values.append(None if raw_cell.upper() in ("NULL", "DEFAULT") else raw_cell)
            buf.clear()
            pos += 1
            continue
        buf.append(ch)
        pos += 1
    return values, pos


_FAST_TUPLE_RE = re.compile(
    r"\(((?:'(?:\\.|''|[^'\\])*'|\"(?:\\.|\"\"|[^\"\\])*\"|[^()'\"]+)*)\)"
)
_NULL_KEYWORDS = frozenset({"NULL", "null", "Null", "DEFAULT", "default", "Default"})


def _parse_values_list(text: str, pos: int, *, collect_values: bool) -> tuple[list[list[str | None]], int, int]:
    """Parse `(v1, v2, ...), (v3, v4, ...)` rapidly using C-speed regex + csv.reader fast path."""
    n = len(text)
    tuples: list[list[str | None]] = []
    tuple_count = 0
    fast_tuple_match = _FAST_TUPLE_RE.match
    cell_match = _TUPLE_CELL_RE.match
    ws_match = _SKIP_WS_COMMENT_RE.match
    csv_reader = csv.reader

    while pos < n:
        m_ws = ws_match(text, pos)
        if m_ws:
            pos = m_ws.end()
        if pos >= n or text[pos] != "(":
            break

        m_fast = fast_tuple_match(text, pos)
        if m_fast:
            tuple_count += 1
            if collect_values:
                inner = m_fast.group(1)
                if not inner.strip():
                    tuples.append([])
                elif "\\" not in inner and '"' not in inner and "_utf8" not in inner and "'NULL'" not in inner and "'null'" not in inner:
                    # C-speed fast path (~34x faster than per-cell regex loop)
                    raw_row = next(csv_reader([inner], quotechar="'", doublequote=True, skipinitialspace=True))
                    tuples.append([None if v in _NULL_KEYWORDS else v for v in raw_row])
                else:
                    # Exact MySQL escape & quoted-literal path
                    vals: list[str | None] = []
                    cpos = 0
                    inner_with_close = inner + ")"
                    ilen = len(inner_with_close)
                    ok = True
                    while cpos < ilen:
                        mc = cell_match(inner_with_close, cpos)
                        if not mc:
                            ok = False
                            break
                        sq = mc.group("squote")
                        if sq is not None:
                            vals.append(_unescape_single(sq))
                        elif mc.group("num") is not None:
                            vals.append(mc.group("num"))
                        elif mc.group("null") is not None:
                            vals.append(None)
                        elif mc.group("dquote") is not None:
                            vals.append(_unescape_double(mc.group("dquote")))
                        else:
                            bare = mc.group("bare")
                            vals.append(None if bare and bare.upper() in ("NULL", "DEFAULT") else bare)
                        cpos = mc.end()
                        if mc.group("sep") == ")":
                            break
                    if ok:
                        tuples.append(vals)
                    else:
                        fb, _ = _parse_single_tuple_fallback(text, pos)
                        tuples.append(fb)
            pos = m_fast.end()
        else:
            fallback_vals, pos = _parse_single_tuple_fallback(text, pos)
            tuple_count += 1
            if collect_values:
                tuples.append(fallback_vals)

        m_ws3 = ws_match(text, pos)
        if m_ws3:
            pos = m_ws3.end()
        if pos < n and text[pos] == ",":
            pos += 1
            continue
        break

    # Skip optional ON DUPLICATE KEY UPDATE ... through statement semicolon
    m_semi = _SKIP_TO_SEMI_RE.match(text, pos)
    if m_semi:
        pos = m_semi.end()
    return tuples, tuple_count, pos


def parse_sql_dump(
    raw: bytes,
    *,
    on_progress: Callable[[int, int, int], None] | None = None,
) -> ParsedSqlDump:
    """Safely and rapidly parse a legacy MySQL .sql dump into staged row dictionaries."""
    text, encoding = decode_sql_bytes(raw)
    checksum = hashlib.sha256(raw).hexdigest()
    total_len = len(text)
    pos = 0

    rows: list[ParsedSqlRow] = []
    ignored_tables: dict[str, dict[str, object]] = {}
    skipped_statements = 0
    file_warnings: list[str] = []
    row_counter = 0
    last_progress_pos = 0
    progress_step = max(total_len // 15, 65_536)

    ws_match = _SKIP_WS_COMMENT_RE.match
    hdr_match = _INSERT_HEADER_RE.match
    semi_match = _SKIP_TO_SEMI_RE.match

    while pos < total_len:
        m_ws = ws_match(text, pos)
        if m_ws:
            pos = m_ws.end()
        if pos >= total_len:
            break

        if text[pos] == ";":
            pos += 1
            continue

        m_hdr = hdr_match(text, pos)
        if not m_hdr:
            skipped_statements += 1
            m_skip = semi_match(text, pos)
            next_pos = m_skip.end() if m_skip else total_len
            pos = next_pos if next_pos > pos else pos + 1
            continue

        table_name = _strip_ident(m_hdr.group("table"))
        raw_cols = m_hdr.group("cols")
        pos = m_hdr.end()

        is_supported = table_name in DEFAULT_TABLE_COLUMNS
        tuples, tuple_count, pos = _parse_values_list(text, pos, collect_values=is_supported)

        if not is_supported:
            if tuple_count > 0:
                entry = ignored_tables.setdefault(
                    table_name,
                    {
                        "rows": 0,
                        "reason": IGNORED_TABLE_REASONS.get(
                            table_name,
                            f"ตาราง {table_name} ไม่อยู่ในรายการตารางที่รองรับการนำเข้าอัตโนมัติ",
                        ),
                    },
                )
                entry["rows"] = int(entry["rows"]) + tuple_count
            continue

        expected_cols = _CANONICAL_COLUMNS_CACHE[table_name]
        if raw_cols is not None:
            parsed_cols = [
                _normalize_column_name(table_name, m.group(1) or m.group(2) or m.group(3))
                for m in _COL_IDENT_RE.finditer(raw_cols)
            ]
        else:
            parsed_cols = list(expected_cols)

        # Precompute safe (index, column_name) pairs without credential columns
        col_pairs = [
            (idx, col_name)
            for idx, col_name in enumerate(parsed_cols)
            if col_name not in FORBIDDEN_CREDENTIAL_FIELDS
        ]
        exact_default_match = (len(parsed_cols) == len(expected_cols) and tuple(parsed_cols) == expected_cols)
        expected_len = len(parsed_cols)

        for vals in tuples:
            row_counter += 1
            if row_counter > MAX_STAGING_ROWS:
                raise SqlParseError(
                    "too_many_sql_rows",
                    f"ไฟล์ .sql มีข้อมูลเกิน {MAX_STAGING_ROWS:,} แถว กรุณาแบ่งไฟล์เป็นช่วงเวลาเพื่อนำเข้า",
                )

            val_len = len(vals)
            if exact_default_match and val_len == expected_len:
                row_dict = dict(zip(expected_cols, vals))
                parse_warnings: list[dict[str, str]] = []
            else:
                row_dict = {c: None for c in expected_cols}
                for idx, col_name in col_pairs:
                    if idx < val_len:
                        row_dict[col_name] = vals[idx]
                parse_warnings = []
                if val_len != expected_len:
                    parse_warnings.append({
                        "field": "_row",
                        "code": "column_count_mismatch",
                        "message": f"จำนวนค่าในแถว ({val_len}) ไม่ตรงกับจำนวนคอลัมน์ ({expected_len})",
                    })

            rows.append(
                ParsedSqlRow(
                    row_index=row_counter,
                    source_table=table_name,
                    data=row_dict,
                    parse_warnings=parse_warnings,
                )
            )

        if on_progress and (pos - last_progress_pos >= progress_step):
            last_progress_pos = pos
            on_progress(pos, total_len, row_counter)

    if on_progress:
        on_progress(total_len, total_len, row_counter)

    if not rows:
        if ignored_tables:
            ignored_list = ", ".join(sorted(ignored_tables.keys()))
            raise SqlParseError(
                "no_importable_rows_found",
                f"ไม่พบข้อมูลในตารางที่รองรับการนำเข้า (พบเฉพาะตารางที่ข้ามเพื่อความปลอดภัย: {ignored_list})",
            )
        raise SqlParseError(
            "no_insert_statements_found",
            "ไม่พบคำสั่ง INSERT ของตารางระบบผู้ป่วยใน (เช่น data_all, data_split_patient, pressure, readmit, tb_news, data_confirm) ในไฟล์ .sql",
        )

    if encoding not in ("utf-8", "utf-8-sig"):
        file_warnings.append(f"ตรวจพบรหัสอักขระ {encoding.upper()} และแปลงเป็น UTF-8 อัตโนมัติแล้ว กรุณาตรวจภาษาไทยก่อนนำเข้า")
    if "account" in ignored_tables:
        file_warnings.append(f"ข้ามตาราง account ({ignored_tables['account']['rows']} แถว) โดยไม่เก็บรหัสผ่านเดิม เพื่อความปลอดภัย")

    return ParsedSqlDump(
        checksum=checksum,
        file_size_bytes=len(raw),
        encoding_detected=encoding,
        rows=rows,
        ignored_tables=ignored_tables,
        skipped_statements=skipped_statements,
        file_warnings=file_warnings,
    )


def get_editable_fields_for_table(source_table: str) -> list[dict[str, str]]:
    """Field metadata for frontend edit form and duplicate comparison labels."""
    if source_table == "data_all":
        labels = {
            "ward": "รหัสหอผู้ป่วย (ward)",
            "idate": "วันที่บริการ ค.ศ. (YYYY-MM-DD)",
            "wage_type_id": "รหัสเวร (1=ดึก, 2=เช้า, 3=บ่าย)",
            "amount_bed": "จำนวนเตียง (amount_bed)",
            "i_status": "สถานะยืนยัน (0=รอยืนยัน, 1=ยืนยันแล้ว)",
            "pt_on": "PT ยกมา (pt_on)",
            "pt_in": "PT รับใหม่ (pt_in)",
            "pt_move": "PT รับย้าย (pt_move)",
            "pt_home": "PT กลับบ้าน (pt_home)",
            "pt_move_b": "PT ย้ายตึก (pt_move_b)",
            "pt_send": "PT ส่งต่อ (pt_send)",
            "pt_dead": "PT เสียชีวิต (pt_dead)",
            "pt_non_voluntary": "PT ไม่สมัครใจอยู่ (pt_non_voluntary)",
            "pt_ad": "PT รับ-จำหน่ายวันเดียว A&D (pt_ad)",
            "nb_on": "NB ยกมา (nb_on)",
            "nb_in": "NB รับใหม่ (nb_in)",
            "nb_move": "NB รับย้าย (nb_move)",
            "nb_home": "NB กลับบ้าน (nb_home)",
            "nb_move_b": "NB ย้ายตึก (nb_move_b)",
            "nb_send": "NB ส่งต่อ (nb_send)",
            "nb_dead": "NB เสียชีวิต (nb_dead)",
            "nb_non_voluntary": "NB ไม่สมัครใจอยู่ (nb_non_voluntary)",
            "nb_ad": "NB รับ-จำหน่ายวันเดียว A&D (nb_ad)",
            "patient_type1": "ประเภทผู้ป่วย 1",
            "patient_type2": "ประเภทผู้ป่วย 2",
            "patient_type3": "ประเภทผู้ป่วย 3",
            "patient_type4": "ประเภทผู้ป่วย 4",
            "patient_type5": "ประเภทผู้ป่วย 5",
            "em_hn": "บุคลากร HN",
            "em_rn": "บุคลากร RN",
            "em_tn": "บุคลากร TN",
            "em_pn": "บุคลากร PN",
            "em_aid": "บุคลากร AID",
            "last_date": "เวลาแก้ไขเดิม (last_date)",
            "user_update": "ผู้แก้ไขเดิม (user_update)",
        }
        order = ["ward", "idate", "wage_type_id", "amount_bed", "i_status", *COUNTER_FIELDS, "last_date", "user_update"]
        return [{"field": f, "label": labels.get(f, f)} for f in order]

    if source_table == "data_split_patient":
        spec_labels = {
            "obs": "สูติกรรม",
            "nb": "ทารกแรกเกิด",
            "gyn": "นรีเวช",
            "surg": "ศัลยกรรม",
            "med": "อายุรกรรม",
            "psych": "จิตเวช",
            "skin": "ผิวหนัง",
            "ped": "กุมารเวชกรรม",
            "ortho": "ออร์โธปิดิกส์",
            "eye": "จักษุ",
            "ent": "หู คอ จมูก",
            "dent": "ทันตกรรม",
            "neuro_surg": "ประสาทศัลยศาสตร์",
        }
        fields = [
            {"field": "ward", "label": "รหัสหอผู้ป่วย (ward)"},
            {"field": "idate", "label": "วันที่บริการ ค.ศ. (YYYY-MM-DD)"},
        ]
        for category, cat_label in (("n", "สามัญ"), ("s", "พิเศษ")):
            for code in SPECIALTY_CODES:
                fields.append({"field": f"{code}_{category}", "label": f"{spec_labels.get(code, code)} ({cat_label})"})
        return fields

    if source_table == "pressure":
        return [
            {"field": "ward", "label": "รหัสหอผู้ป่วย (ward)"},
            {"field": "idate", "label": "วันที่บริการ ค.ศ. (YYYY-MM-DD)"},
            {"field": "do_pressure", "label": "จำนวนครั้งแผลกดทับระดับ 2–4 (do_pressure)"},
            {"field": "risk_pressure", "label": "วันนอนผู้ป่วยกลุ่มเสี่ยง (risk_pressure)"},
        ]

    if source_table == "readmit":
        return [
            {"field": "ward", "label": "รหัสหอผู้ป่วย (ward)"},
            {"field": "month1", "label": "เดือนรายงาน ค.ศ. (YYYY-MM)"},
            {"field": "idate", "label": "วันที่บันทึกเดิม (YYYY-MM-DD)"},
            {"field": "readmit_amount", "label": "จำนวนกลับมารักษาซ้ำ (readmit_amount)"},
            {"field": "discharge_amount", "label": "จำนวนจำหน่าย (discharge_amount)"},
        ]

    if source_table == "tb_news":
        return [
            {"field": "id", "label": "รหัสข่าวเดิม (id)"},
            {"field": "title_news", "label": "หัวข้อข่าว (title_news)"},
            {"field": "detail_news", "label": "เนื้อหาข่าว (detail_news)"},
            {"field": "status_news", "label": "สถานะเผยแพร่ (0=ไม่เผยแพร่, 1=เผยแพร่)"},
            {"field": "date_news", "label": "วันที่ข่าว ค.ศ. (YYYY-MM-DD)"},
            {"field": "time_news", "label": "เวลาข่าว (HH:MM:SS)"},
            {"field": "user_update", "label": "ผู้ประกาศเดิม (user_update)"},
        ]

    if source_table == "data_confirm":
        return [
            {"field": "ward", "label": "รหัสหอผู้ป่วย (ward)"},
            {"field": "idate", "label": "วันที่บริการ ค.ศ. (YYYY-MM-DD)"},
            {"field": "wage_type_id", "label": "รหัสเวร (1=ดึก, 2=เช้า, 3=บ่าย)"},
            {"field": "cdate", "label": "วันเวลายืนยัน (YYYY-MM-DD HH:MM:SS)"},
            {"field": "cuser", "label": "รหัสผู้ยืนยันเดิม (cuser)"},
        ]

    return []
