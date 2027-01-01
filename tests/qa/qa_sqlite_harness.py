import json
import math
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXE_PATH = ROOT / "tests" / "qa" / "tmp" / "blood_stats_qa.exe"


def build_runner() -> None:
    EXE_PATH.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["blood", "build", "blood_stats_qa.main", "-o", str(EXE_PATH)]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        raise RuntimeError(f"Failed to build blood_stats_qa.exe (exit {proc.returncode})")


def populate_fixtures(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()

        # 1. SPD 3x3 matrix + RHS
        cur.execute("CREATE TABLE mat_spd (row_idx INTEGER, c0 REAL, c1 REAL, c2 REAL);")
        cur.executemany(
            "INSERT INTO mat_spd VALUES (?, ?, ?, ?);",
            [
                (0, 4.0, 1.0, 0.5),
                (1, 1.0, 5.0, 1.0),
                (2, 0.5, 1.0, 3.0),
            ],
        )
        cur.execute("CREATE TABLE spd_rhs (idx INTEGER PRIMARY KEY, b REAL);")
        cur.executemany("INSERT INTO spd_rhs VALUES (?, ?);", [(0, 1.0), (1, 2.0), (2, 3.0)])

        # 2. Optim Rosenbrock start
        cur.execute("CREATE TABLE optim_params (idx INTEGER PRIMARY KEY, x0 REAL);")
        cur.executemany("INSERT INTO optim_params VALUES (?, ?);", [(0, -1.2), (1, 1.0)])

        # 3. Preprocess series (with NULL and outlier)
        cur.execute("CREATE TABLE prep_series (idx INTEGER PRIMARY KEY, val REAL);")
        prep_rows = []
        for i in range(40):
            if i == 7 or i == 23:
                prep_rows.append((i, None))
            elif i == 15:
                prep_rows.append((i, 500.0))
            else:
                prep_rows.append((i, 10.0 + 0.1 * i + math.sin(i * 0.4)))
        cur.executemany("INSERT INTO prep_series VALUES (?, ?);", prep_rows)

        # 4. Metrics eval
        cur.execute("CREATE TABLE metrics_eval (idx INTEGER PRIMARY KEY, actual REAL, predicted REAL);")
        cur.executemany(
            "INSERT INTO metrics_eval VALUES (?, ?, ?);",
            [(i, 2.0 + i * 0.5, 2.1 + i * 0.5) for i in range(20)],
        )

        # 5. Distribution inputs
        cur.execute("CREATE TABLE dist_grid (idx INTEGER PRIMARY KEY, x REAL, p REAL);")
        cur.executemany(
            "INSERT INTO dist_grid VALUES (?, ?, ?);",
            [(i, -1.5 + 0.3 * i, 0.05 + 0.09 * i) for i in range(10)],
        )

        # 6. Two-sample test groups
        cur.execute("CREATE TABLE two_sample (idx INTEGER PRIMARY KEY, grp INTEGER, val REAL);")
        ts_rows = []
        for i in range(20):
            ts_rows.append((i, 0, 10.0 + 0.2 * ((i * 7) % 11) - 1.0))
            ts_rows.append((20 + i, 1, 16.0 + 0.2 * ((i * 5) % 11) - 1.0))
        cur.executemany("INSERT INTO two_sample VALUES (?, ?, ?);", ts_rows)

        # 7. Panel data for regression / PCA / KMeans / transaction rollback test
        cur.execute("CREATE TABLE panel_data (idx INTEGER PRIMARY KEY, y REAL, x1 REAL, x2 REAL, grp INTEGER);")
        panel_rows = []
        for i in range(30):
            x1 = (i + 1) * 0.5
            x2 = math.sin(i * 0.5) * 2.0 + 3.0
            y = 2.0 + 1.5 * x1 - 0.7 * x2 + (0.05 if i % 2 == 0 else -0.05)
            panel_rows.append((i, y, x1, x2, i % 2))
        cur.executemany("INSERT INTO panel_data VALUES (?, ?, ?, ?, ?);", panel_rows)

        # 8. Seasonal monthly time series (48 obs) + GARCH returns (60 obs)
        cur.execute("CREATE TABLE ts_monthly (t INTEGER PRIMARY KEY, y REAL);")
        cur.executemany(
            "INSERT INTO ts_monthly VALUES (?, ?);",
            [(t, 100.0 + 0.5 * t + 8.0 * math.sin(2.0 * math.pi * t / 12.0)) for t in range(48)],
        )
        cur.execute("CREATE TABLE garch_ret (t INTEGER PRIMARY KEY, ret REAL);")
        cur.executemany(
            "INSERT INTO garch_ret VALUES (?, ?);",
            [(t, (1.0 if t % 2 == 0 else -1.0) * (0.4 + 0.8 * abs(math.sin(t * 0.37)))) for t in range(60)],
        )

        # 9. Malformed / edge tables
        cur.execute("CREATE TABLE malformed_text (txt TEXT);")
        cur.executemany("INSERT INTO malformed_text VALUES (?);", [("abc",), ("xyz",)])
        cur.execute("CREATE TABLE malformed_blob (raw BLOB);")
        cur.executemany("INSERT INTO malformed_blob VALUES (?);", [(b"\xde\xad\xbe\xef",)])
        cur.execute("CREATE TABLE malformed_null (val REAL);")
        cur.executemany("INSERT INTO malformed_null VALUES (?);", [(None,), (None,)])
        cur.execute("CREATE TABLE empty_tbl (val REAL);")

        conn.commit()
    finally:
        conn.close()


def verify_python_rollback(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        before = conn.execute("SELECT COUNT(*) FROM panel_data;").fetchone()[0]
        conn.execute("BEGIN TRANSACTION;")
        conn.execute("INSERT INTO panel_data VALUES (777, 1.0, 1.0, 1.0, 0);")
        during = conn.execute("SELECT COUNT(*) FROM panel_data;").fetchone()[0]
        assert during == before + 1
        conn.rollback()
        after = conn.execute("SELECT COUNT(*) FROM panel_data;").fetchone()[0]
        assert after == before
    finally:
        conn.close()


def main() -> int:
    build_runner()
    with tempfile.TemporaryDirectory(prefix="blood_stats_qa_") as tmpdir:
        tmp_path = Path(tmpdir)
        db_path = tmp_path / "qa_isolated.db"
        out_dir = tmp_path / "eda_out"
        out_dir.mkdir(parents=True, exist_ok=True)

        populate_fixtures(db_path)
        verify_python_rollback(db_path)

        proc = subprocess.run(
            [str(EXE_PATH), str(db_path), str(out_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print("STDOUT:", proc.stdout)
            print("STDERR:", proc.stderr, file=sys.stderr)
            return proc.returncode

        payload = json.loads(proc.stdout.strip())
        assert payload["ok"] is True, payload
        assert payload["modules"] == 14, payload
        assert payload["rollback_verified"] is True, payload
        assert payload["errors_verified"] >= 9, payload

        # Confirm Blood rollback left panel_data untouched
        conn = sqlite3.connect(str(db_path))
        try:
            count = conn.execute("SELECT COUNT(*) FROM panel_data;").fetchone()[0]
            assert count == 30, f"Expected 30 rows after Blood rollback, got {count}"
        finally:
            conn.close()

        # Confirm exported artifacts exist inside temp out_dir
        assert (out_dir / "REPORT.md").is_file()
        svgs = list((out_dir / "charts").glob("*.svg"))
        assert len(svgs) == 4, f"Expected 4 SVGs, found {len(svgs)}"
        print(f"QA SQLite Harness PASSED: {json.dumps(payload)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
