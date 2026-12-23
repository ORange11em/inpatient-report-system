"""Compare three PHP channels on the private LegacyProbe, with synthetic data only.

Run from backend with python -m tests.run_phase6_legacy on the XAMPP test host.
The probe creates its own MariaDB instance and substitutes the connection include.
"""
from pathlib import Path
import tempfile
from unittest.mock import patch

from tests import legacy_report_probe as legacy
from tests.bed_fixtures import variants


def render(db, stem, status):
    channels = []
    for channel in ("screen", "print", "excel"):
        params = dict(year1="2570", i_status=status)
        if channel == "screen":
            report = db.run(stem + channel, stem + ".php", post=params)
        else:
            params["ac"] = "e" if channel == "excel" else "p"
            report = db.run(stem + channel, f"report/{stem}_r.php", get=params)
        assert report["exit_code"] == 0, (stem, channel)
        table = next(t for t in report["tables"] if any(row and row[0] == "QA 10" for row in t))
        header = table[0]
        assert len(header) == len(set(header))
        rows = {row[0]: dict(zip(header[1:], row[1:], strict=True)) for row in table[1:]}
        assert set(rows) == {"QA 10", "QA 11", "รวม"} and len(table) == 4
        channels.append(rows)
    assert channels[0] == channels[1] == channels[2], stem
    return channels[0]


def exercise(db):
    for code in ("10", "11"):
        db.insert("ward", dict(ward=code, shortname="QA " + code, ward_group=1, ordering=int(code)))
    for m in range(1, 13):
        db.insert("tb_month", dict(month_id=f"{m:02}", month_sname=f"{m:02}", ordering=(m+2) % 12))
    columns = ("ward,idate,wage_type_id,i_status,amount_bed,on_pt,in_pt,move_pt,"
               "home_pt,move_b_pt,send_pt,dead_pt,non_voluntary_pt,ad_pt")
    for case, rows in variants():
        values = ",".join("(" + ",".join(map(legacy.quote, row)) + ")" for row in rows)
        db.sql(f"USE parity_phase4; DELETE FROM data_all; INSERT INTO data_all({columns}) VALUES {values};")
        for status in (("all", "1", "0") if case == "forward" else ("all",)):
            turnover, los, occ = [render(db, stem, status) for stem in ("bed_turn_overrate", "los", "bed_rate")]
            if case == "sparse":
                assert los["QA 11"]["11 69"] == "0.55"  # Stale opening in legacy ward loop.
            elif case == "partial":
                assert occ["รวม"]["06 70"] == ""
            elif status == "0":
                assert turnover["QA 10"]["08 70"] == "0.00"
            else:
                assert turnover["QA 10"]["06 70"] == "0.20"
                assert los["รวม"]["11 69"] == "8.57"
                assert occ["รวม"]["11 69"] == "66.67"
                assert occ["QA 10"]["04 70"] == occ["QA 10"]["ปีงบ 69"] == "0.13"
                assert occ["QA 10"]["06 70"] == "40.00"
                if status == "1":
                    assert occ["รวม"]["08 70"] == ""
                # GROUP BY can choose either monthly snapshot. Record, never prescribe the order.
                assert turnover["รวม"]["06 70"] in {"0.20", "0.23"}
                assert occ["รวม"]["06 70"] in {"45.71", "53.33"}
            print("PASS", case, status, "June totals", turnover["รวม"]["06 70"], occ["รวม"]["06 70"])


def main():
    with tempfile.TemporaryDirectory() as tmp, patch.object(legacy, "OUT", Path(tmp)):
        with legacy.LegacyProbe() as db:
            exercise(db)


if __name__ == "__main__":
    main()
