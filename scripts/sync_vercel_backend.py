"""Copy the backend into frontend/api/_backend for the Vercel function.

The Vercel project's root directory is `frontend/`, so a function there cannot
import ../src. This copies only what the API needs (serve, retrieve, index and
the starter corpus). Run it after changing those, and commit the result.
CI runs it with --check.

    python scripts/sync_vercel_backend.py [--check]
"""

from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "frontend" / "api" / "_backend"
PACKAGES = ["serve", "retrieve", "index"]
CORPUS = "cbic_gst_starter.documents.jsonl.gz"


def wanted() -> dict[Path, Path]:
    files = {ROOT / "src" / "__init__.py": DEST / "src" / "__init__.py"}
    for package in PACKAGES:
        for path in sorted((ROOT / "src" / package).rglob("*.py")):
            files[path] = DEST / path.relative_to(ROOT)
    corpus = ROOT / "data" / "corpus" / CORPUS
    files[corpus] = DEST / "data" / "corpus" / CORPUS
    return files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if the copy is stale")
    args = parser.parse_args()
    files = wanted()

    stale = [
        str(dst.relative_to(ROOT))
        for src, dst in files.items()
        if not dst.exists() or not filecmp.cmp(src, dst, shallow=False)
    ]
    extra = (
        [str(p.relative_to(ROOT)) for p in DEST.rglob("*") if p.is_file() and p.suffix != ".pyc" and p not in files.values()]
        if DEST.exists()
        else []
    )
    if args.check:
        if stale or extra:
            print("frontend/api/_backend is out of date; run scripts/sync_vercel_backend.py")
            for name in stale + extra:
                print("  ", name)
            return 1
        print("frontend/api/_backend is in sync")
        return 0

    if DEST.exists():
        shutil.rmtree(DEST)
    for src, dst in files.items():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    print(f"copied {len(files)} files to {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
