"""Verify local source integrity without exporting user identifiers."""

import hashlib
import sys
from pathlib import Path


def snapshot(directory):
    files = sorted(directory.glob("mahjong_soul_steam_reviews*.csv"))
    files += sorted(directory.glob("dec/*/*.json"))
    assert len(files) > 2
    return "".join(
        hashlib.sha256(f.read_bytes()).hexdigest()
        + "  "
        + f.relative_to(directory).as_posix()
        + "\n"
        for f in files
    )


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "results" / "sources.sha256"
    value = snapshot(Path(sys.argv[1]))
    if out.exists():
        if value != out.read_text():
            raise SystemExit(
                "Source mismatch. Preserve the frozen copy and investigate."
            )
        print("Snapshot verified", len(value.splitlines()))
    else:
        out.write_text(value)
