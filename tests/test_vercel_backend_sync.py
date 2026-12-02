"""frontend/api/_backend must match src/ (copied by scripts/sync_vercel_backend.py)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_vercel_backend_copy_is_in_sync():
    result = subprocess.run(
        [sys.executable, "scripts/sync_vercel_backend.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
