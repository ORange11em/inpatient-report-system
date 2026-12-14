"""Read a single immutable UTF-8 snapshot. Never include source values in diagnostics."""
import csv
import hashlib
import io
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

CREDENTIALS = {"pass_login", "password", "password_hash"}
NULLS = {"", r"\N", "NULL", "null"}
MISSING_TIMES = NULLS | {"0000-00-00", "0000-00-00 00:00:00"}


def read_csv(path: Path, required: set[str], *, aliases=None, account_map=False):
    if not path.is_file():
        raise RuntimeError("source CSV file was not found")
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise RuntimeError("source_csv_requires_utf8") from None
    if "\0" in text:
        raise RuntimeError("source_csv_contains_nul")
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        headers = [(aliases or {}).get(h.strip(), h.strip()) for h in next(reader, [])]
        names = {h.casefold() for h in headers}
        if names & CREDENTIALS:
            kind = "account_map" if account_map else "source_csv"
            raise RuntimeError(kind + "_must_not_contain_credentials")
        if "" in names or len(names) != len(headers):
            raise RuntimeError("empty_or_duplicate_csv_header")
        missing = required - set(headers)
        if missing:
            raise RuntimeError("source CSV is missing required columns: " + ", ".join(sorted(missing)))
        rows = []
        for cells in reader:
            if not cells:
                continue
            if len(cells) != len(headers):
                raise RuntimeError("csv_row_width_mismatch")
            rows.append(dict(zip(headers, cells)))
    except csv.Error:
        raise RuntimeError("invalid_csv_format") from None
    return hashlib.sha256(raw).hexdigest(), rows, set(headers)


def load_account_map(map_path: Path | None) -> dict[str, str]:
    if not map_path:
        return {}
    _, rows, _ = read_csv(map_path, {"legacy_account_id", "target_username"}, account_map=True)
    result = {}
    for item in rows:
        key = item["legacy_account_id"].strip()
        username = item["target_username"].strip()
        if key in NULLS or username in NULLS:
            raise RuntimeError("incomplete_account_mapping")
        if key in result:
            raise RuntimeError("account map contains duplicate legacy_account_id")
        result[key] = username.casefold()
    return result


def parse_timestamp(raw):
    value = (raw or "").strip()
    if value in MISSING_TIMES:
        return None
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[ T][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.\d{1,6})?)?(Z|[+-][0-9]{2}:[0-9]{2})?", value):
        raise ValueError("invalid_timestamp")
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("invalid_timestamp") from None


def key_counts(rows, *fields):
    """Count keys before validating the payload, including a duplicate with a bad counter."""
    return Counter(row_key(row, *fields) for row in rows)


def row_key(row, *fields):
    values = []
    for field in fields:
        value = row[field].strip()
        if field in {"id", "wage_type_id"} and value.isdecimal() and len(value) <= 10:
            value = str(int(value))
        values.append(value)
    return tuple(values)
