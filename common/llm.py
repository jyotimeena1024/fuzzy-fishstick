"""Gemini client with a committed on-disk cache.

Every real call is appended to llm_cache/<purpose>.jsonl with its measured latency and token counts.
Re-running replays those records, so results reproduce without a key or quota. Anything not in the
cache needs GEMINI_API_KEY (environment or .env); without one the call raises, it never invents data.
"""
import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "llm_cache"
BASE = "https://generativelanguage.googleapis.com/v1beta"

FLASH, LITE, STRONG, DECIDE = "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-decision-2"
FLASH36 = "gemini-3.6-flash"
# USD per 1M tokens (input, output incl. thinking), paid tier, https://ai.google.dev/gemini-api/docs/pricing,
# read 17 Dec 2026. 3.6 and 3.8 Flash use the price that starts 1 Jan 2027 (it is half that until then).
PRICES = {FLASH: (1.50, 7.50), FLASH36: (1.50, 7.50), LITE: (0.30, 2.50), STRONG: (1.50, 7.50), DECIDE: (0.10, 0.0)}
MIN_GAP_S = {FLASH: 6.5, LITE: 4.5, STRONG: 13, FLASH36: 13, DECIDE: 0.4}  # stay under free-tier requests per minute

_lock = threading.Lock()
_mem: dict[str, dict] = {}
_last: dict[str, float] = {}


class LLMUnavailable(RuntimeError):
    pass


def cost_usd(rec: dict) -> float:
    i, o = PRICES[rec["model"]]
    return (rec["in_tokens"] * i + rec["out_tokens"] * o) / 1e6


def _key() -> str | None:
    env = ROOT / ".env"
    if not os.environ.get("GEMINI_API_KEY") and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                os.environ["GEMINI_API_KEY"] = value.strip().strip("\"'")
    return os.environ.get("GEMINI_API_KEY")


def _load(purpose: str) -> dict:
    if purpose not in _mem:
        f = CACHE / f"{purpose}.jsonl"
        lines = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
        _mem[purpose] = {r["key"]: r for r in map(json.loads, lines)}
    return _mem[purpose]


def _post(url: str, body: dict, model: str) -> tuple[dict, float]:
    key = _key()
    if not key:
        raise LLMUnavailable("Not in llm_cache and GEMINI_API_KEY is not set")
    for attempt in range(20):
        with _lock:
            wait = _last.get(model, 0) + MIN_GAP_S[model] - time.time()
            _last[model] = time.time() + max(0, wait)
        time.sleep(max(0, wait))
        t0 = time.perf_counter()
        try:
            r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=300)
        except requests.RequestException as e:
            if attempt == 19:
                raise LLMUnavailable(f"network error: {type(e).__name__}") from None
            time.sleep(5 * (attempt + 1))
            continue
        latency = time.perf_counter() - t0
        if r.status_code == 200:
            return r.json(), latency
        if r.status_code == 429 and "PerDay" in r.text:
            raise LLMUnavailable(f"daily free quota used up for {model}")
        if r.status_code not in (429, 500, 502, 503, 504):
            raise LLMUnavailable(f"HTTP {r.status_code} from {model}: {r.text[:400]}")
        delay = re.search(r'"retryDelay":\s*"([\d.]+)s"', r.text)
        time.sleep(float(delay.group(1)) + 1 if delay else min(20, 3 * 2**attempt))
    raise LLMUnavailable(f"{model} kept failing: HTTP {r.status_code}")


def _cached(purpose: str, model: str, url: str, body: dict, sample: int, parse) -> dict:
    """`sample` separates deliberate repeats of one request (for determinism tests)."""
    key = hashlib.sha256(json.dumps([model, url, body, sample], sort_keys=True).encode()).hexdigest()[:24]
    with _lock:
        hit = _load(purpose).get(key)
    if hit:
        return hit
    data, latency = _post(url, body, model)
    rec = {"key": key, "model": model, "sample": sample, "latency_s": round(latency, 3), **parse(data)}
    with _lock:
        CACHE.mkdir(exist_ok=True)
        with open(CACHE / f"{purpose}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _mem[purpose][key] = rec
    return rec


def generate(purpose: str, prompt: str, schema: dict | None = None, model: str = FLASH, thinking: str = "low", sample: int = 0) -> dict:
    """One text (or JSON, when `schema` is given) answer: {text, latency_s, in_tokens, out_tokens, model}."""
    config = {"temperature": 0, "thinkingConfig": {"thinkingLevel": thinking}}
    if schema:
        config |= {"responseMimeType": "application/json", "responseJsonSchema": schema}
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}

    def parse(d):
        u = d.get("usageMetadata", {})
        parts = (d.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        return {"text": "".join(p.get("text", "") for p in parts if not p.get("thought")),
                "in_tokens": u.get("promptTokenCount", 0),
                "out_tokens": u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)}

    return _cached(purpose, model, f"{BASE}/models/{model}:generateContent", body, sample, parse)


def decide(purpose: str, text: str, questions: dict, sample: int = 0) -> dict:
    """Yes/no questions to the Decisions API: {answers: {id: probability of yes}, ...}."""
    body = {"model": DECIDE, "input": text, "questions": questions}

    def parse(d):
        return {"answers": {k: a["noul"] for k, a in d["answers"].items()},
                "in_tokens": d["usage"]["total_input_tokens"], "out_tokens": d["usage"].get("total_output_tokens", 0)}

    return _cached(purpose, DECIDE, f"{BASE}/decisions", body, sample, parse)
