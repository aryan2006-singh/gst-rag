"""Vercel serverless entry: the gst-rag FastAPI app with keyword (BM25) search.

Vercel's free tier cannot hold torch or the embedding/reranker models, so this
runs the same code as the Render deploy: hashing embedder, no reranker, and
"BM25 only" as the default variant. The index is built from the committed
starter corpus on a cold start (it takes about a second) into /tmp.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

os.environ.setdefault("EMBEDDER", "hashing")
os.environ.setdefault("RERANK", "0")
os.environ.setdefault("DEFAULT_VARIANT", "BM25 only")
# Vercel puts exactly one proxy in front of the function.
os.environ.setdefault("TRUSTED_PROXY_HOPS", "1")
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "60")
os.environ.setdefault("QUERY_CACHE_SIZE", "256")

INDEX_DIR = Path("/tmp/index_cbic")
os.environ["INDEX_DIR"] = str(INDEX_DIR)


def _bootstrap():
    from src.index.build import build_index, load_documents, make_embedder
    from src.serve import app as app_module

    if not (INDEX_DIR / "manifest.json").exists():
        build_index(
            load_documents(REPO_ROOT / "data/corpus/cbic_gst_starter.documents.jsonl.gz"),
            "section",
            make_embedder("hashing"),
            str(INDEX_DIR),
        )

    # Load now rather than relying on the platform to run ASGI lifespan events.
    try:
        app_module.load_state()
    except Exception as exc:  # noqa: BLE001 - surfaced via /health and /query
        app_module.STATE["error"] = f"{type(exc).__name__}: {exc}"
    return app_module.app


try:
    app = _bootstrap()
except Exception:  # noqa: BLE001 - show the cause instead of an opaque 500
    import traceback

    from fastapi import FastAPI
    from fastapi.responses import PlainTextResponse

    _trace = traceback.format_exc()
    app = FastAPI()

    @app.get("/{path:path}")
    def _failed(path: str):
        return PlainTextResponse(f"backend failed to start:\n{_trace}", status_code=500)
