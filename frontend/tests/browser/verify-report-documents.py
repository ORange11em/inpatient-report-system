"""Check cells and layout in actual Chromium PDFs against the validated print tables."""
import argparse
import json
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree

import fitz
import pdfplumber

REPORT_NOTE = "หากไม่มีรายชื่อตึก แสดงว่าในวันดังกล่าว ตึกยังไม่มีการบันทึกข้อมูล"


def normalized(value):
    # Line wrapping and Unicode composition can vary across PDF readers.
    return "".join(c for c in unicodedata.normalize("NFKC", value or "") if not c.isspace())


def pdf_rows(table, page):
    return [[page.get_text(clip=fitz.Rect(cell) + (-0.3, -0.3, 0.3, 0.3)) if cell else None
             for cell in row.cells] for row in table.rows]


def verify(case):
    panels = case["panels"]
    metadata = case["printMeta"]
    title = metadata["title"]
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    evidence = json.loads(args.manifest.read_text(encoding="utf-8"))
    cases = evidence["checks"]
    # Reopen the stored downloads after the browser has exited. The in-browser
    # assertions already checked values, number types, styles and permission scope.
    exports = [case["key"] for case in cases]
    exports.extend("scope-" + scope["actor"] for scope in evidence["permissions"])
    namespace = "{urn:schemas-microsoft-com:office:spreadsheet}"
    for key in exports:
        path = args.manifest.parent / "exports" / (key + ".xml")
        try:
            workbook = ElementTree.parse(path).getroot()
        except ElementTree.ParseError as exc:
            raise AssertionError(f"Invalid exported workbook {path.name}") from exc
        assert workbook.tag == namespace + "Workbook" and workbook.find(".//" + namespace + "Row") is not None, path
    print("PASS reopened", len(exports), "XML workbooks")
    reviewed = []
    for case in cases:
        result = verify(case)
        print("PASS PDF", result["key"], result["pages"], "pages,", result["body_cells"], "cells")
        reviewed.append(result)
    print("PASS", len(reviewed), "PDFs,", sum(r["pages"] for r in reviewed), "pages,",
          sum(r["body_cells"] for r in reviewed), "body cells")
    args.manifest.with_name("pdf-cell-results.json").write_text(json.dumps(reviewed, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
