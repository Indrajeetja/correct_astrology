"""LLM orchestration wrapper around the Anthropic API (Claude).

Uses the official `anthropic` SDK with Claude Opus 4.8, adaptive thinking, and
streaming (per Anthropic's guidance for longer outputs). Credentials resolve
from the environment (`ANTHROPIC_API_KEY`). If the SDK or a key is absent, the
wrapper degrades gracefully to `None` so the report pipeline can fall back to
deterministic, rule-based text — the app stays fully runnable offline.

The model is constrained to *narrate the supplied findings* and must not invent
facts; that constraint is what keeps outputs explainable.
"""
from __future__ import annotations

import os

MODEL = "claude-opus-4-8"

try:
    import anthropic
    _SDK = True
except Exception:  # pragma: no cover - import guard
    _SDK = False


def available() -> bool:
    return _SDK and bool(
        os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
    )


_client = None


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def generate(system: str, user: str, max_tokens: int = 3000) -> str | None:
    """Return Claude's text for one section, or None if the LLM is unavailable."""
    if not available():
        return None
    try:
        client = _get_client()
        with client.messages.stream(
            model=MODEL,
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            output_config={"effort": "medium"},
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            msg = stream.get_final_message()
        return "".join(b.text for b in msg.content if b.type == "text").strip()
    except Exception as e:  # pragma: no cover - network/runtime guard
        return f"[LLM synthesis unavailable: {type(e).__name__}]"


def chat(system: str, messages: list, max_tokens: int = 1500) -> str | None:
    """Multi-turn chat completion grounded by ``system``. ``messages`` is a list
    of {"role": "user"|"assistant", "content": str}. Returns None if no LLM."""
    if not available():
        return None
    try:
        client = _get_client()
        with client.messages.stream(
            model=MODEL,
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            output_config={"effort": "low"},
            system=system,
            messages=messages,
        ) as stream:
            msg = stream.get_final_message()
        return "".join(b.text for b in msg.content if b.type == "text").strip()
    except Exception as e:  # pragma: no cover
        return f"[chat unavailable: {type(e).__name__}]"
