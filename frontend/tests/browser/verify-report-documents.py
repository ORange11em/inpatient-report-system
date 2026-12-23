"""Check cells and layout in actual Chromium PDFs against the validated print tables."""
import argparse
import json
from pathlib import Path
import re
import tempfile
import unicodedata
from xml.etree import ElementTree

import fitz
import pdfplumber

REPORT_NOTE = "หากไม่มีรายชื่อตึก แสดงว่าในวันดังกล่าว ตึกยังไม่มีการบันทึกข้อมูล"
SPREADSHEET_NS = "urn:schemas-microsoft-com:office:spreadsheet"
NS = f"{{{SPREADSHEET_NS}}}"


def normalized(value):
    # Line wrapping and Unicode composition can vary across PDF readers.
    return "".join(c for c in unicodedata.normalize("NFKC", value or "") if not c.isspace())


def pdf_rows(table, page):
    return [[page.get_text(clip=fitz.Rect(cell) + (-0.3, -0.3, 0.3, 0.3)) if cell else None
             for cell in row.cells] for row in table.rows]


def verify_pdf_file(pdf_path, key):
    pdf_path = Path(pdf_path)
    raw = pdf_path.read_bytes()
    assert len(raw) > 0, (key, "empty PDF file (0 bytes)")
    assert not raw.startswith(b"\x00"), (key, "PDF starts with NUL bytes")
    assert raw.startswith(b"%PDF-"), (key, "invalid PDF signature")
    assert b"%%EOF" in raw[-1024:], (key, "truncated PDF missing %%EOF trailer")
    return raw


def verify(case):
    panels = case["panels"]
    metadata = case["printMeta"]
    title = metadata["title"]
    verify_pdf_file(case["pdf"], case["key"])
    actual = [[] for _ in panels]
    previous_panel = 0
    with fitz.open(case["pdf"]) as document, pdfplumber.open(case["pdf"]) as geometry:
        assert not document.is_repaired and len(document) > 0, (case["key"], "damaged or empty PDF")
        for page, layout in zip(document, geometry.pages, strict=True):
            label = (case["key"], page.number + 1)
            width, height = page.rect.width, page.rect.height
            assert abs(width - 841.89) < 2 and abs(height - 595.28) < 2, (label, width, height)
            for drawing in page.get_drawings():
                if drawing["fill"] and drawing["rect"].get_area() > page.rect.get_area() * 0.5:
                    assert min(drawing["fill"]) >= 0.99, (label, "colored page background")
            text = page.get_text()
            assert not re.search(r"20\d{2}-\d{2}-\d{2}", text), (label, "Gregorian ISO date")
            assert "ข้ามไปเนื้อหาหลัก" not in text, (label, "navigation")
            words = page.get_text("words")
            assert words and all(-1 <= x0 < x1 <= width + 1 and -1 <= y0 < y1 <= height + 1
                                 for x0, y0, x1, y1, *_ in words), (label, "page bounds")
            tables = layout.find_tables()
            assert len(tables) == 1, (label, "expected one table per page")
            banner, header, *body = pdf_rows(tables[0], page)
            assert all(normalized(v) in normalized(banner[0])
                       for v in [metadata["organization"], title, *metadata["context"], "ผู้พิมพ์", "พิมพ์เมื่อ"]), (
                label, "repeated report metadata", banner[0],
            )
            panel = next((i for i, group in enumerate(panels)
                          if [normalized(v) for v in group["head"]] == [normalized(v) for v in header]), None)
            assert panel in (previous_panel, previous_panel + 1), (label, "table headers", header)
            previous_panel = panel
            rows = []
            for row in body:
                if not any(normalized(value) for value in row):
                    continue
                # Some PDF extractors include R02's trailing note in the last grid.
                if case["kind"] == "daily-all" and normalized(REPORT_NOTE) in normalized("".join(v or "" for v in row)):
                    continue
                assert len(row) == len(header) and all(value is not None for value in row), (label, "row shape", row)
                rows.append(row)
            assert rows, (label, "page missing body rows")
            actual[panel].extend(rows)
        pages = len(document)
    cell_count = 0
    for i, (rows, expected) in enumerate(zip(actual, panels, strict=True)):
        values = [[normalized(v) for v in row] for row in expected["rows"]]
        assert len(rows) == len(values), (title, i, "row count", len(rows), len(values))
        for j, (got, wanted) in enumerate(zip(rows, values, strict=True)):
            assert [normalized(v) for v in got] == wanted, (title, i, j, "PDF cells", got, wanted)
            cell_count += len(wanted)
    return {"key": case["key"], "pages": pages, "body_cells": cell_count}


def verify_xml_workbook(path, case=None, scope=None):
    path = Path(path)
    raw = path.read_bytes()
    assert len(raw) > 0, f"Empty XML workbook {path.name}"
    assert b"\x00" not in raw, f"Corrupt NUL bytes in {path.name}"
    try:
        text = raw.decode("utf-8")
        workbook = ElementTree.fromstring(text)
    except (UnicodeDecodeError, ElementTree.ParseError) as exc:
        raise AssertionError(f"Invalid exported workbook {path.name}") from exc
    assert workbook.tag == NS + "Workbook", (path.name, "unexpected root tag", workbook.tag)
    styles = {}
    for style in workbook.findall(f".//{NS}Styles/{NS}Style"):
        style_id = style.attrib.get(NS + "ID")
        nf = style.find(NS + "NumberFormat")
        if style_id and nf is not None:
            styles[style_id] = nf.attrib.get(NS + "Format")
    for variant in ("Even", "Odd", "Subtotal", "Total"):
        assert styles.get(f"{variant}Num0") == "#,##0", (path.name, f"{variant}Num0", styles.get(f"{variant}Num0"))
        assert styles.get(f"{variant}Num2") == "#,##0.00", (path.name, f"{variant}Num2", styles.get(f"{variant}Num2"))
        assert styles.get(f"{variant}Num3") == "#,##0.000", (path.name, f"{variant}Num3", styles.get(f"{variant}Num3"))
    worksheet = workbook.find(NS + "Worksheet")
    assert worksheet is not None, (path.name, "missing Worksheet")
    table = worksheet.find(NS + "Table")
    assert table is not None, (path.name, "missing Table")
    xml_rows = []
    for row_el in table.findall(NS + "Row"):
        parsed_cells = []
        for cell_el in row_el.findall(NS + "Cell"):
            data_el = cell_el.find(NS + "Data")
            assert data_el is not None, (path.name, "cell missing Data element")
            cell_type = data_el.attrib.get(NS + "Type")
            assert cell_type in ("String", "Number"), (path.name, "invalid Data Type", cell_type)
            cell_text = data_el.text or ""
            if cell_type == "Number":
                float(cell_text)
            style_id = cell_el.attrib.get(NS + "StyleID")
            parsed_cells.append({
                "type": cell_type,
                "value": cell_text,
                "style": style_id,
                "format": styles.get(style_id) if cell_type == "Number" else None,
            })
        xml_rows.append(parsed_cells)
    assert len(xml_rows) > 0, (path.name, "no rows in Table")
    all_text = "\n".join(c["value"] for r in xml_rows for c in r)
    assert not re.search(r"20\d{2}-\d{2}-\d{2}", all_text), (path.name, "Gregorian ISO date in XML")
    assert "โรงพยาบาลอากาศอำนวย" in all_text, (path.name, "missing hospital name in XML")
    numeric_cells = sum(1 for r in xml_rows for c in r if c["type"] == "Number")

    if case is not None:
        meta = case["printMeta"]
        assert [r[0]["value"] for r in xml_rows[:5]] == [meta["title"], meta["organization"], *meta["context"]], (
            path.name, "XML metadata mismatch"
        )
        if "xmlHeaderIndex" in case and "xmlHeader" in case and "xmlBody" in case:
            h_idx = case["xmlHeaderIndex"]
            assert [c["value"] for c in xml_rows[h_idx]] == case["xmlHeader"], (path.name, "XML header mismatch")
            body = xml_rows[h_idx + 1:h_idx + 1 + len(case["xmlBody"])]
            assert len(body) == len(case["xmlBody"]), (path.name, "XML body row count mismatch")
            normalized_body = [
                [{"type": c["type"], "value": c["value"], "format": c["format"]} for c in r]
                for r in body
            ]
            assert normalized_body == case["xmlBody"], (path.name, "XML body values/types/decimal styles mismatch")
            body_numeric = sum(1 for r in body for c in r if c["type"] == "Number")
            assert body_numeric == case["xmlNumericCells"], (path.name, "XML numeric count mismatch")
        if "xmlBytes" in case:
            assert len(raw) == case["xmlBytes"], (path.name, "XML file byte size changed on disk")
        return {"key": case["key"], "rows": len(xml_rows), "body_cells": case.get("xmlCells", 0), "numeric_cells": numeric_cells}

    if scope is not None:
        header_idx = next((i for i, r in enumerate(xml_rows) if r and r[0]["value"] == "หอผู้ป่วย"), -1)
        assert header_idx >= 0, (path.name, "missing ward header row")
        header = [c["value"] for c in xml_rows[header_idx]]
        pt_col = header.index("คงเหลือ PT")
        records = [r for r in xml_rows[header_idx + 1:] if len(r) == len(header)]
        names = sorted(r[0]["value"] for r in records)
        assert names == sorted(scope["xmlNames"]), (path.name, "scope ward names mismatch", names, scope["xmlNames"])
        assert float(records[-1][pt_col]["value"]) == scope["totalPT"], (path.name, "scope total PT mismatch")
        if scope["actor"] == "reader":
            assert "หอสมมติ B" not in all_text, (path.name, "unauthorized ward leaked into reader XML")
        return {"key": "scope-" + scope["actor"], "rows": len(xml_rows), "numeric_cells": numeric_cells}

    return {"key": path.stem, "rows": len(xml_rows), "numeric_cells": numeric_cells}


def run_negative_tests(sample_case, sample_xml_path):
    """Run all 8 corruption negative tests on isolated temporary copies without touching originals."""
    orig_pdf_bytes = Path(sample_case["pdf"]).read_bytes()
    orig_xml_bytes = Path(sample_xml_path).read_bytes()
    results = []
    with tempfile.TemporaryDirectory(prefix="inpatient-doc-neg-") as tmp:
        tmp_dir = Path(tmp)
        pdf_mutants = [
            ("pdf-zero-bytes", b""),
            ("pdf-corrupt-header", b"NOT_A_PDF" + orig_pdf_bytes[9:]),
            ("pdf-truncated", orig_pdf_bytes[:max(32, len(orig_pdf_bytes) // 3)]),
            ("pdf-nul-prefix", b"\x00" * min(4096, len(orig_pdf_bytes)) + orig_pdf_bytes[min(4096, len(orig_pdf_bytes)):]),
        ]
        for name, data in pdf_mutants:
            bad_pdf = tmp_dir / f"{name}.pdf"
            bad_pdf.write_bytes(data)
            mutated_case = {**sample_case, "key": name, "pdf": str(bad_pdf)}
            rejected = False
            reason = ""
            try:
                verify(mutated_case)
            except Exception as exc:
                rejected = True
                reason = f"{type(exc).__name__}: {exc}"
            assert rejected, f"Negative test failed: verifier accepted corrupt PDF {name}"
            results.append({"case": name, "rejected": True, "reason": reason[:160]})

        xml_mutants = [
            ("xml-zero-bytes", b""),
            ("xml-invalid-syntax", orig_xml_bytes.replace(b"</Workbook>", b"<BrokenTag></Workbook>")),
            ("xml-truncated", orig_xml_bytes[:max(64, len(orig_xml_bytes) // 2)]),
            ("xml-nul-bytes", b"\x00" * 128 + orig_xml_bytes[128:]),
        ]
        for name, data in xml_mutants:
            bad_xml = tmp_dir / f"{name}.xml"
            bad_xml.write_bytes(data)
            rejected = False
            reason = ""
            try:
                verify_xml_workbook(bad_xml, case=sample_case)
            except Exception as exc:
                rejected = True
                reason = f"{type(exc).__name__}: {exc}"
            assert rejected, f"Negative test failed: verifier accepted corrupt XML {name}"
            results.append({"case": name, "rejected": True, "reason": reason[:160]})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--negative-tests", action="store_true",
                        help="Run 8 corrupt PDF/XML negative tests on temporary copies")
    args = parser.parse_args()
    evidence = json.loads(args.manifest.read_text(encoding="utf-8"))
    cases = evidence["checks"]
    scopes = evidence.get("permissions", [])
    # Reopen every stored download after the browser has exited and validate full structure,
    # values, types, decimal styles, Thai/BE dates, totals, and permission boundaries.
    xml_reviewed = []
    for case in cases:
        xml_path = args.manifest.parent / "exports" / (case["key"] + ".xml")
        xml_reviewed.append(verify_xml_workbook(xml_path, case=case))
    for scope in scopes:
        xml_path = args.manifest.parent / "exports" / ("scope-" + scope["actor"] + ".xml")
        xml_reviewed.append(verify_xml_workbook(xml_path, scope=scope))
    main_xml_cells = sum(r.get("body_cells", 0) for r in xml_reviewed[:len(cases)])
    main_xml_numeric = sum(c.get("xmlNumericCells", 0) for c in cases)
    print(f"PASS reopened {len(xml_reviewed)} XML workbooks ({len(cases)} main: {main_xml_cells} cells, {main_xml_numeric} numeric + {len(scopes)} permission scopes)")

    reviewed = []
    for case in cases:
        result = verify(case)
        print("PASS PDF", result["key"], result["pages"], "pages,", result["body_cells"], "cells")
        reviewed.append(result)
    print("PASS", len(reviewed), "PDFs,", sum(r["pages"] for r in reviewed), "pages,",
          sum(r["body_cells"] for r in reviewed), "body cells")
    args.manifest.with_name("pdf-cell-results.json").write_text(json.dumps(reviewed, indent=2), encoding="utf-8")

    if args.negative_tests:
        neg = run_negative_tests(cases[0], args.manifest.parent / "exports" / (cases[0]["key"] + ".xml"))
        args.manifest.with_name("negative-test-results.json").write_text(json.dumps(neg, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"PASS negative tests {len(neg)}/8 corrupt PDF/XML cases rejected")


if __name__ == "__main__":
    main()
