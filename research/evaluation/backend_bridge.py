"""
Bridge to SchemaSense AI's existing Backend/backend modules.

Adds Backend/backend to sys.path cleanly so adapters and runners reuse existing
sql_validator, nl2sql, llm, schema, semantic_metadata, and semantic_embeddings
without touching production database.sqlite or metadata_store.json.

Heavy modules (nl2sql, semantic_embeddings) are lazy-loaded on attribute access
so lightweight scripts (question verification, metrics, reporting, unit tests)
execute in <1 second.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "Backend" / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import llm  # type: ignore  # noqa: E402
import schema  # type: ignore  # noqa: E402
import semantic_metadata  # type: ignore  # noqa: E402
import sql_validator  # type: ignore  # noqa: E402
import sql_runner  # type: ignore  # noqa: E402

_LAZY_MODULES = {"nl2sql", "semantic_embeddings"}


def __getattr__(name: str) -> Any:
    if name in _LAZY_MODULES:
        mod = importlib.import_module(name)
        globals()[name] = mod
        return mod
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def call_qwen(
    prompt: str,
    temperature: float = 0.0,
    num_predict: int = 256,
    top_p: float = 0.9,
    timeout_seconds: Optional[int] = None,
) -> str:
    """
    Calls the configured local Ollama Qwen model using the exact same chat endpoint,
    message parser, keep_alive, and think flags as Backend/backend/llm.py,
    with deterministic evaluation generation parameters (temperature=0.0).
    """
    payload = {
        "model": llm.MODEL_NAME,
        "messages": llm._prompt_messages(prompt),
        "stream": False,
        "keep_alive": llm.OLLAMA_KEEP_ALIVE,
        "think": llm.OLLAMA_THINK,
        "options": {
            "temperature": temperature,
            "top_p": top_p,
            "num_predict": num_predict,
        },
    }
    timeout = timeout_seconds or llm.REQUEST_TIMEOUT_SECONDS
    response = requests.post(llm._ollama_chat_url(), json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    return (data.get("message", {}) or {}).get("content", data.get("response", "")).strip()


def check_ollama_status() -> Dict[str, Any]:
    """Reuses Backend/backend/llm.health_check() to verify local Ollama & model."""
    return llm.health_check()


def get_ollama_model_digest(model_name: Optional[str] = None) -> Optional[str]:
    """Queries Ollama /api/tags to capture the exact model digest for reproducibility."""
    target = model_name or llm.MODEL_NAME
    try:
        tags_url = llm.OLLAMA_URL.replace("/api/generate", "/api/tags")
        resp = requests.get(tags_url, timeout=5)
        resp.raise_for_status()
        for m in resp.json().get("models", []):
            if m.get("name") == target:
                return m.get("digest")
    except Exception:
        return None
    return None
