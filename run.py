"""Restore the original relative paths in scratch space without modifying source files."""

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def restore(dest):
    dest = dest.resolve()
    if dest.exists():
        raise FileExistsError(f"Choose a new, empty destination path: {dest}")
    dest.mkdir(parents=True)
    with (ROOT / "layout.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            source = (ROOT / row["file"]).resolve()
            target = (dest / row["runtime"]).resolve()
            if not source.is_relative_to(ROOT) or not target.is_relative_to(dest):
                raise ValueError("Invalid path in layout.csv")
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source, target)
    stage = dest / "stage"
    meta = json.loads((stage / "results/v2_manifest.json").read_text())
    for file, key in [
        ("annotate.py", "prior_screen_sha256"),
        ("fairness_v2.py", "screen_sha256"),
    ]:
        if hashlib.sha256((stage / file).read_bytes()).hexdigest() != meta[key]:
            raise ValueError(f"Frozen annotation rule changed: {file}")
    return stage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=["lab", "check", "full", "export", "prepare"],
        nargs="?",
        default="check",
    )
    parser.add_argument("destination", nargs="?", type=Path)
    parser.add_argument("--task", type=int, choices=range(1, 5))
    args = parser.parse_args()
    if args.mode == "lab":
        if bool(args.task) != bool(args.destination):
            parser.error("Use lab alone or lab query.sql --task 1")
        with tempfile.TemporaryDirectory() as tmp:
            stage = restore(Path(tmp) / "project")
            args_sql = (
                [str(args.destination.resolve()), "--task", str(args.task)]
                if args.task
                else []
            )
            subprocess.run(
                [sys.executable, "-B", "practice/lab.py", *args_sql],
                cwd=stage,
                check=True,
            )
        return
    if args.task:
        parser.error("--task requires lab")
    if (args.mode in ("export", "prepare")) != bool(args.destination):
        parser.error("Only export and prepare require a new destination folder.")
    if args.mode == "prepare":
        print(restore(args.destination.resolve()))
        return
    with tempfile.TemporaryDirectory() as tmp:
        stage = restore(Path(tmp) / "project")

        def run(*args):
            subprocess.run([sys.executable, "-B", *args], cwd=stage, check=True)

        run("portfolio_check.py")
        if args.mode == "check":
            return
        run("-m", "unittest", "discover", "-p", "test_*.py")
        run("product_view.py", "preview.html")
        files = ["ByHours.csv", "Windows.csv", "DecemberVotes.csv"]
        expected = {name: (stage / "tableau" / name).read_bytes() for name in files}
        run("tableau/build.py")
        dashboard = stage / "preview.html"
        if (
            dashboard.read_bytes()
            != (stage / "results/Player_Research.html").read_bytes()
        ):
            raise ValueError("Dashboard differs from the bundled version.")
        for name in files:
            if expected[name] != (stage / "tableau" / name).read_bytes():
                raise ValueError(f"Tableau data changed: {name}")
        print("PASS dashboard and three Tableau exports match byte for byte")
        if args.mode == "export":
            out = args.destination
            out.mkdir(parents=True, exist_ok=False)
            shutil.copyfile(dashboard, out / "Player_Research.html")
            for name in files:
                shutil.copyfile(stage / "tableau" / name, out / name)


if __name__ == "__main__":
    main()
