"""Synthetic two-ward fiscal records shared by the Phase 6 comparison probes.

Tuple order: ward code, date, legacy shift, confirmation flag, beds, PT
opening, admissions, transfers in, home, transfers out, referrals, deaths,
non-voluntary discharges and same-day admissions/discharges.
"""

from datetime import date, timedelta
from random import Random

def records():
    day = date(2025, 10, 1)
    while day < date(2027, 10, 1):
        for shift in (1, 2, 3):
            for code in ("10", "11"):
                a = code == "10"
                m = day.month
                first = shift == 1 and day.day == 1
                on, beds, paid = (10, 20, 5) if a else (6, 10, 2)
                if day < date(2026, 10, 1):
                    if a:
                        on, beds, paid = 1, 800, {10: 8, 11: 232}.get(m, 0)
                elif m == 11:
                    on, paid = (15, 30) if a else (5, 20)
                elif m == 4 and a:
                    on, beds = int(day.day <= 3), 80
                elif m == 5 and a:
                    on, beds = 15, 20 if day.day <= 15 else 25
                elif m == 6 and a:
                    beds = 20 if day.day <= 15 else 25
                elif m == 7 and a:
                    on, paid = 0, 0
                elif m == 8:
                    beds = shift * 5 + 15 if a else (10 if day.day < 20 else 15)
                elif m == 9 and a:
                    on = 22
                status = int((day, shift) != (date(2027, 8, 31), 3))
                yield (code, day, shift, status, beds, on, paid if first else 0, 0,
                       paid if first else 0, 0, 0, 0, 0, 0)
        day += timedelta(days=1)

def variants():
    rows = list(records())
    yield "forward", rows
    yield "reverse", rows[::-1]
    yield "shift", sorted(rows, key=lambda x: (x[1], -x[2]))
    yield "wards", sorted(rows, key=lambda x: (x[1], x[2], -int(x[0])))
    shuffled = rows.copy()
    Random(2570).shuffle(shuffled)
    yield "random", shuffled
    yield "partial", [r for r in rows if r[1].month <= 6 and r[1].year == 2027
                      and r[1:3] != (date(2027, 6, 30), 3)]
    yield "sparse", [
        ("10", date(2026, m, 1), 1, 1, 15, 0, 100, 0, paid, 0, 0, 0, 0, 0)
        for m, paid in [(10, 99), (11, 94)]
    ] + [
        ("11", date(2026, 10, 1), 1, 1, 10, 10, 1, 0, 1, 0, 0, 0, 0, 0),
        ("11", date(2026, 11, 2), 1, 1, 10, 6, 1, 0, 1, 0, 0, 0, 0, 0),
    ]
