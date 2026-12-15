"""Safe lexical SQL dump parser for legacy inpatient MySQL dumps.

SECURITY INVARIANT:
This module NEVER executes SQL against any database engine. It tokenizes text in memory
and extracts only INSERT/REPLACE value tuples for an explicit allowlist of legacy tables,
while stripping credential fields and ignoring administrative/DDL statements.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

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


class _Token:
    __slots__ = ("kind", "value")

    def __init__(self, kind: str, value: str):
        self.kind = kind  # 'WORD', 'IDENT', 'STRING', 'NUMBER', 'SYMBOL'
        self.value = value


def _tokenize_sql(text: str) -> list[_Token]:
    """Lexical tokenizer for MySQL/SQL dumps without executing anything."""
    tokens: list[_Token] = []
    n = len(text)
    i = 0

    while i < n:
        ch = text[i]

        # Whitespace
        if ch.isspace():
            i += 1
            continue

        # Single-line comment: -- ...
        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            nxt = text[i + 2] if i + 2 < n else " "
            if nxt.isspace() or nxt in ("\r", "\n", "-"):
                nl = text.find("\n", i + 2)
                i = n if nl == -1 else nl + 1
                continue

        # Single-line comment: # ...
        if ch == "#":
            nl = text.find("\n", i + 1)
            i = n if nl == -1 else nl + 1
            continue

        # Block comment: /* ... */ (including /*!40101 ... */)
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end == -1:
                break
            i = end + 2
            continue

        # Backtick quoted identifier
        if ch == "`":
            j = i + 1
            buf: list[str] = []
            while j < n:
                if text[j] == "`":
                    if j + 1 < n and text[j + 1] == "`":
                        buf.append("`")
                        j += 2
                        continue
                    j += 1
                    break
                buf.append(text[j])
                j += 1
            tokens.append(_Token("IDENT", "".join(buf)))
            i = j
            continue

        # Double-quoted identifier or string
        if ch == '"':
            j = i + 1
            buf = []
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(_unescape_mysql_char(text[j + 1]))
                    j += 2
                    continue
                if c == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    j += 1
                    break
                buf.append(c)
                j += 1
            tokens.append(_Token("STRING", "".join(buf)))
            i = j
            continue

        # Single-quoted string literal
        if ch == "'":
            j = i + 1
            buf = []
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(_unescape_mysql_char(text[j + 1]))
                    j += 2
                    continue
                if c == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    j += 1
                    break
                buf.append(c)
                j += 1
            tokens.append(_Token("STRING", "".join(buf)))
            i = j
            continue

        # Punctuation symbols
        if ch in "(),.;=":
            tokens.append(_Token("SYMBOL", ch))
            i += 1
            continue

        # Signed or unsigned number
        if ch.isdigit() or (ch in "+-" and i + 1 < n and text[i + 1].isdigit()):
            j = i + 1
            while j < n and (text[j].isdigit() or text[j] == "."):
                j += 1
            tokens.append(_Token("NUMBER", text[i:j]))
            i = j
            continue

        # Bareword identifier / keyword
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] in ("_", "$")):
                j += 1
            tokens.append(_Token("WORD", text[i:j]))
            i = j
            continue

        # Any other symbol
        tokens.append(_Token("SYMBOL", ch))
        i += 1

    return tokens


def _unescape_mysql_char(ch: str) -> str:
    return {
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "0": "",
        "\\": "\\",
        "'": "'",
        '"': '"',
        "b": "\b",
        "Z": "\x1a",
    }.get(ch, ch)


def _normalize_column_name(table: str, col: str) -> str:
    cleaned = col.strip().lower()
    if table == "data_all":
        return PHP_COUNTER_ALIASES.get(cleaned, cleaned)
    return cleaned


def _canonical_columns_for_table(table: str) -> tuple[str, ...]:
    if table == "data_all":
        return tuple(_normalize_column_name("data_all", c) for c in DEFAULT_TABLE_COLUMNS["data_all"])
    return DEFAULT_TABLE_COLUMNS[table]


def _extract_table_name(tokens: list[_Token], pos: int) -> tuple[str | None, int]:
    """Extract table name, supporting optional schema prefix like `db`.`table`."""
    n = len(tokens)
    if pos >= n or tokens[pos].kind not in ("IDENT", "WORD", "STRING"):
        return None, pos
    name = tokens[pos].value
    pos += 1
    if pos + 1 < n and tokens[pos].kind == "SYMBOL" and tokens[pos].value == ".":
        if tokens[pos + 1].kind in ("IDENT", "WORD", "STRING"):
            name = tokens[pos + 1].value
            pos += 2
    return name.strip().lower(), pos


def _skip_to_semicolon(tokens: list[_Token], pos: int) -> int:
    n = len(tokens)
    while pos < n:
        if tokens[pos].kind == "SYMBOL" and tokens[pos].value == ";":
            return pos + 1
        pos += 1
    return n


def _parse_tuple_values(tokens: list[_Token], pos: int) -> tuple[list[str | None], int]:
    """Parse one `(...)` value tuple starting at `(`."""
    n = len(tokens)
    if pos >= n or not (tokens[pos].kind == "SYMBOL" and tokens[pos].value == "("):
        return [], pos
    pos += 1
    values: list[str | None] = []

    while pos < n:
        tok = tokens[pos]
        if tok.kind == "SYMBOL" and tok.value == ")":
            return values, pos + 1

        # Collect expression for this cell up to `,` or `)`
        depth = 0
        cell_tokens: list[_Token] = []
        while pos < n:
            cur = tokens[pos]
            if cur.kind == "SYMBOL" and cur.value == "(":
                depth += 1
                cell_tokens.append(cur)
                pos += 1
                continue
            if cur.kind == "SYMBOL" and cur.value == ")":
                if depth == 0:
                    break
                depth -= 1
                cell_tokens.append(cur)
                pos += 1
                continue
            if cur.kind == "SYMBOL" and cur.value == "," and depth == 0:
                pos += 1
                break
            cell_tokens.append(cur)
            pos += 1

        values.append(_evaluate_cell_tokens(cell_tokens))

        if pos < n and tokens[pos].kind == "SYMBOL" and tokens[pos].value == ")":
            return values, pos + 1

    return values, pos


def _evaluate_cell_tokens(cell_tokens: list[_Token]) -> str | None:
    if not cell_tokens:
        return None
    if len(cell_tokens) == 1:
        tok = cell_tokens[0]
        if tok.kind == "WORD" and tok.value.upper() in ("NULL", "DEFAULT"):
            return None
        if tok.kind in ("STRING", "NUMBER", "IDENT", "WORD"):
            return tok.value
    # Support mysql charset prefix like _utf8'abc' or N'abc'
    if len(cell_tokens) == 2 and cell_tokens[0].kind == "WORD" and cell_tokens[1].kind == "STRING":
        return cell_tokens[1].value
    # Support unary +/- before number
    if len(cell_tokens) == 2 and cell_tokens[0].kind == "SYMBOL" and cell_tokens[0].value in ("+", "-") and cell_tokens[1].kind == "NUMBER":
        return cell_tokens[0].value + cell_tokens[1].value
    # Fallback: concatenate token values as plain string (never evaluated as SQL)
    return "".join(t.value for t in cell_tokens).strip() or None


def parse_sql_dump(raw: bytes) -> ParsedSqlDump:
    """Safely parse a legacy MySQL .sql dump into staged row dictionaries."""
    text, encoding = decode_sql_bytes(raw)
    checksum = hashlib.sha256(raw).hexdigest()
    tokens = _tokenize_sql(text)
    n = len(tokens)
    pos = 0

    rows: list[ParsedSqlRow] = []
    ignored_tables: dict[str, dict[str, object]] = {}
    skipped_statements = 0
    file_warnings: list[str] = []
    row_counter = 0

    while pos < n:
        tok = tokens[pos]
        if tok.kind == "SYMBOL" and tok.value == ";":
            pos += 1
            continue

        kw = tok.value.upper() if tok.kind == "WORD" else ""
        if kw not in ("INSERT", "REPLACE"):
            skipped_statements += 1
            pos = _skip_to_semicolon(tokens, pos)
            continue

        pos += 1
        # Optional LOW_PRIORITY / DELAYED / HIGH_PRIORITY / IGNORE
        while pos < n and tokens[pos].kind == "WORD" and tokens[pos].value.upper() in (
            "LOW_PRIORITY", "DELAYED", "HIGH_PRIORITY", "IGNORE", "QUICK",
        ):
            pos += 1
        # Optional INTO
        if pos < n and tokens[pos].kind == "WORD" and tokens[pos].value.upper() == "INTO":
            pos += 1

        table_name, pos = _extract_table_name(tokens, pos)
        if not table_name:
            skipped_statements += 1
            pos = _skip_to_semicolon(tokens, pos)
            continue

        # Optional column list: (col1, col2, ...)
        explicit_columns: list[str] | None = None
        if pos < n and tokens[pos].kind == "SYMBOL" and tokens[pos].value == "(":
            pos += 1
            explicit_columns = []
            while pos < n:
                cur = tokens[pos]
                if cur.kind == "SYMBOL" and cur.value == ")":
                    pos += 1
                    break
                if cur.kind in ("IDENT", "WORD", "STRING"):
                    explicit_columns.append(cur.value.strip())
                pos += 1

        # Expect VALUES or VALUE
        if pos >= n or not (tokens[pos].kind == "WORD" and tokens[pos].value.upper() in ("VALUES", "VALUE")):
            skipped_statements += 1
            pos = _skip_to_semicolon(tokens, pos)
            continue
        pos += 1

        # Parse all value tuples in this statement
        tuples: list[list[str | None]] = []
        while pos < n:
            if tokens[pos].kind == "SYMBOL" and tokens[pos].value == "(":
                vals, pos = _parse_tuple_values(tokens, pos)
                tuples.append(vals)
                if pos < n and tokens[pos].kind == "SYMBOL" and tokens[pos].value == ",":
                    pos += 1
                    continue
            break

        # Advance past trailing ON DUPLICATE KEY UPDATE ... or semicolon
        pos = _skip_to_semicolon(tokens, pos)

        if table_name not in DEFAULT_TABLE_COLUMNS:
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
            entry["rows"] = int(entry["rows"]) + len(tuples)
            continue

        columns = explicit_columns if explicit_columns is not None else list(DEFAULT_TABLE_COLUMNS[table_name])
        canonical_cols = [_normalize_column_name(table_name, c) for c in columns]

        for vals in tuples:
            row_counter += 1
            if row_counter > MAX_STAGING_ROWS:
                raise SqlParseError(
                    "too_many_sql_rows",
                    f"ไฟล์ .sql มีข้อมูลเกิน {MAX_STAGING_ROWS:,} แถว กรุณาแบ่งไฟล์เป็นช่วงเวลาเพื่อนำเข้า",
                )

            parse_warnings: list[dict[str, str]] = []
            row_dict: dict[str, str | None] = {}

            # Ensure all canonical keys exist for clean UI editing
            for expected_col in _canonical_columns_for_table(table_name):
                row_dict[expected_col] = None

            if len(vals) != len(canonical_cols):
                parse_warnings.append({
                    "field": "_row",
                    "code": "column_count_mismatch",
                    "message": f"จำนวนค่าในแถว ({len(vals)}) ไม่ตรงกับจำนวนคอลัมน์ ({len(canonical_cols)})",
                })

            for idx, col_name in enumerate(canonical_cols):
                if col_name in FORBIDDEN_CREDENTIAL_FIELDS:
                    continue
                row_dict[col_name] = vals[idx] if idx < len(vals) else None

            rows.append(
                ParsedSqlRow(
                    row_index=row_counter,
                    source_table=table_name,
                    data=row_dict,
                    parse_warnings=parse_warnings,
                )
            )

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
