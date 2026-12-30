"""Optional offline test with a disposable MySQL 8 distribution. Never connects to existing servers."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from build import QUERIES, SCHEMA, query_list

HERE = Path(__file__).resolve().parent


def convert(s):
    return (
        s.replace("CREATE VIEW", "CREATE SQL SECURITY INVOKER VIEW")
        .replace(
            "strftime('%Y-%m',created_utc,'unixepoch')",
            "DATE_FORMAT(FROM_UNIXTIME(created_utc),'%Y-%m')",
        )
        .replace("body TEXT", "body LONGTEXT")
        .replace("100.0*AVG", "100.0000000000*AVG")
        .replace("100.0*positive", "100.0000000000*positive")
    )


def check(base, dist, results):
    os.umask(0o077)
    if "'" in str(base):
        raise ValueError("Use a simple absolute directory")
    with tempfile.TemporaryDirectory(dir=base) as td:
        wd = Path(td)
        statements = [
            "CREATE DATABASE validation CHARACTER SET utf8mb4",
            "USE validation",
            "SET time_zone='+00:00'",
            "SET NAMES utf8mb4",
        ]
        clean = "\n".join(
            l for l in convert(SCHEMA).splitlines() if not l.startswith("--")
        )
        statements.extend(clean.strip().rstrip(";").split(";"))
        statements.append(
            "INSERT INTO app VALUES (1329410,'Chinese edition'),(2739990,'Global edition')"
        )
        for table in ["review", "observation"]:
            statements.append(
                f"LOAD DATA INFILE '{base}/{table}.tsv' INTO TABLE {table} CHARACTER SET utf8mb4 IGNORE 1 LINES"
            )
        for name, q in query_list():
            statements.append(convert(q) + f" INTO OUTFILE '{wd}/{name}.tsv'")
        script = wd / "init.sql"
        script.write_text(
            "".join(" ".join(x.splitlines()).strip() + ";\n" for x in statements)
        )
        p = subprocess.run(
            [
                dist / "bin/mysqld",
                "--no-defaults",
                "--initialize-insecure",
                "--basedir=" + str(dist),
                "--datadir=" + str(wd / "data"),
                "--secure-file-priv=" + str(base),
                "--init-file=" + str(script),
            ],
            capture_output=True,
            text=True,
        )
        if p.returncode or "[ERROR]" in p.stderr:
            raise RuntimeError(p.stderr[-1600:])
        for name, _ in query_list():
            ref = pd.read_csv(results / (name + ".csv"))
            obs = pd.read_csv(
                wd / (name + ".tsv"), sep="\t", names=ref.columns, na_values=["\\N"]
            )
            pd.testing.assert_frame_equal(
                obs, ref, check_dtype=False, atol=0.000001, rtol=0
            )
            print(
                "PASS",
                name,
                len(obs),
                "rows. Max numeric discrepancy:",
                (obs.select_dtypes("number") - ref.select_dtypes("number"))
                .abs()
                .max()
                .max(),
            )


if __name__ == "__main__":
    (HERE / "mysql8.sql").write_text(
        "-- Use an empty schema. Load the two private TSV files as directed below.\nSET time_zone='+00:00';\n"
        + convert(SCHEMA)
        + "\nINSERT INTO app VALUES (1329410,'Chinese edition'),(2739990,'Global edition');\n"
        + "-- Load review.tsv then observation.tsv using the session's permitted import directory.\n"
        + "-- LOAD DATA INFILE '/path/review.tsv' INTO TABLE review CHARACTER SET utf8mb4 IGNORE 1 LINES;\n"
        + "-- LOAD DATA INFILE '/path/observation.tsv' INTO TABLE observation CHARACTER SET utf8mb4 IGNORE 1 LINES;\n"
        + convert(QUERIES)
    )
    check(*(Path(p).resolve() for p in sys.argv[1:]))
