"""Generate report PDF and Excel XML from P1 on a temporary PostgreSQL cluster."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

from tests import run_daily_workflow as shared
from tests.run_phase3_entries import sandbox

# The older standalone parity driver imports its helper without the package name.
sys.modules["run_daily_workflow"] = shared
from tests import run_report_parity as parity

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--responsive", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT):
        parser.error("--out must be outside the repository, as required for raw report evidence")
    out.mkdir(parents=True, exist_ok=False)
    parity.OUT = out
    frontend = ROOT / "frontend"
    with sandbox(args.pg_bin.resolve()) as (_, origin, admin):
        credentials = {role: dict(username="phase10_" + role, password="T9!" + secrets.token_urlsafe(24))
                       for role in ("reader", "multi")}
        credentials["admin"] = admin
        info = parity.exercise(origin, credentials)
        proof = out / "api-results.json"
        results = json.loads(proof.read_text(encoding="utf-8"))
        results["tables"]["daily-all-all-shifts"] = shared.Client(origin).login(admin).call(
            "GET", "/reports/summary/daily-all?selected=2026-11-01")
        proof.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
        print("PASS report fixture", results["http_assertions"], "HTTP,", len(parity.checks), "values", flush=True)
        port = shared.free_port()
        site = f"http://127.0.0.1:{port}"
        with (out / "next.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen(
                ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", str(port)],
                cwd=frontend, stdout=log, stderr=log,
            )
            try:
                for _ in range(80):
                    try:
                        with urlopen(site + "/login", timeout=1) as response:
                            if response.status == 200:
                                break
                    except (URLError, TimeoutError):
                        if server.poll() is not None:
                            raise RuntimeError("Next.js stopped; see the private next.log") from None
                        time.sleep(0.2)
                else:
                    raise RuntimeError("Next.js unavailable; build frontend before this test")
                command = ["node", "tests/browser/report-parity.cjs"]
                if not args.responsive:
                    command.append("--documents-only")
                subprocess.run(
                    command, cwd=frontend, check=True,
                    input=json.dumps(dict(origin=origin, credentials=credentials, **info)).encode(),
                    env={**os.environ, "UI_BASE_URL": site, "REPORT_PARITY_OUT": str(out), "REPORT_PARITY_STDIN": "1"},
                )
            finally:
                server.terminate()
                server.wait(timeout=15)


if __name__ == "__main__":
    main()
