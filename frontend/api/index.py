"""Vercel serverless entry: the gst-rag FastAPI app with keyword (BM25) search.

Vercel's free tier cannot hold torch or the embedding/reranker models, so this
runs the same code as the Render deploy: hashing embedder, no reranker, and
"BM25 only" as the default variant. The backend code is a copy under _backend/
(see scripts/sync_vercel_backend.py); the index is built from the starter
corpus on a cold start, which takes about a second, into /tmp.
"""

import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent / "_backend"
# Put the copy first so `src` is not the React app's frontend/src folder.
sys.path.insert(0, str(BACKEND))

os.environ.setdefault("EMBEDDER", "hashing")
os.environ.setdefault("RERANK", "0")
os.environ.setdefault("DEFAULT_VARIANT", "BM25 only")
# Vercel puts exactly one proxy in front of the function.
os.environ.setdefault("TRUSTED_PROXY_HOPS", "1")
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "60")
os.environ.setdefault("QUERY_CACHE_SIZE", "256")

INDEX_DIR = Path("/tmp/index_cbic")
os.environ["INDEX_DIR"] = str(INDEX_DIR)

from src.index.build import build_index, load_documents, make_embedder
from src.serve import app as app_module

if not (INDEX_DIR / "manifest.json").exists():
    build_index(
        load_documents(BACKEND / "data/corpus/cbic_gst_starter.documents.jsonl.gz"),
        "section",
        make_embedder("hashing"),
        str(INDEX_DIR),
    )

# Load now rather than relying on the platform to run ASGI lifespan events.
try:
    app_module.load_state()
except Exception as exc:  # surfaced via /health and /query
    app_module.STATE["error"] = f"{type(exc).__name__}: {exc}"

app = app_module.app
