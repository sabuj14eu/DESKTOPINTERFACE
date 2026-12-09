"""stress-box-v1 — the small Stress Monitor box per instrument (9 Dec 2026).

Shyam's decision of 8 Dec 2026: the PLATFORM makes the engine (stress-monitor-v1, platform 5.268,
GET /api/v1/market/stress), the terminal draws the box. The terminal computes NOTHING here: every word, sentence,
coverage, date and indicator below is SignalMesh's, untouched. The contract, as the platform wrote it:

  a. UNKNOWN IS NOT NORMAL. It has its own look ("not measured") and is never blank or green.
  b. THE COVERAGE IS PRINTED WITH THE WORD: the box prints `display` as sent ("NORMAL (1 of 2 indicators measured)").
  c. THE DATE IS PRINTED: `as_of` is yesterday's close or older (daily data). Not animated, not an alarm.
  d. NO ANSWER IS NOT A WORD: a failed call, a 404, or a name missing from the answer reads NO ANSWER — never the
     last word without its age, never NORMAL.

ONE call for all instruments, at most once in ASK_EVERY_S. DISPLAY ONLY: not a signal, not a gate, read by nothing
that decides. Switched by SMT_STRESS — ON by Shyam's word of 9 Dec 2026 ("turn it on"); false = no box and SignalMesh is not asked."""
from __future__ import annotations

RULE = "stress-box-v1"
ASK_EVERY_S = 300.0          # the platform asked: at most once every 5 minutes (its data is daily)
MAX_SYMBOLS = 200            # the platform's own limit for one request
WORDS = ("NORMAL", "ELEVATED", "CRITICAL", "UNKNOWN")
NO_ANSWER = "NO_ANSWER"
_IND_KEYS = ("key", "name", "state", "word", "value", "unit", "as_of", "age_days", "pct", "n", "history_from", "source", "added", "why",
             "freshness", "descriptive")      # the last two: platform 5.270 (FRESH / AGING / STALE; a descriptive reading gives no word)
AUTHORITY = ("DISPLAY ONLY — SignalMesh's description of where each market sits in its own record (daily data). "
             "Not a signal, not a gate; nothing in the terminal reads it for a decision.")


def _none(symbol: str, why: str) -> dict:
    return {"symbol": symbol, "state": NO_ANSWER, "word": None, "display": "STRESS: NO ANSWER", "text": "", "coverage": None,
            "driver": None, "as_of": None, "module": None, "module_label": None, "stored_as": None, "why": why,
            "basis": None, "measured": None, "of": None, "indicators": [], "descriptive": [], "blind": []}


def _count(asset: dict, key: str) -> int | None:
    c = asset.get("completeness")
    v = c.get(key) if isinstance(c, dict) else None
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def no_answer(symbols: list[str], asked_at: str, why: str) -> dict:
    """The whole call failed: every instrument reads NO ANSWER, with the reason."""
    return {"rule": RULE, "state": NO_ANSWER, "why": why, "asked_at": asked_at, "ask_every_s": ASK_EVERY_S, "authority": AUTHORITY,
            "platform_rule": None, "platform_computed_at": None, "platform_coverage": None,
            "assets": [_none(s, why) for s in symbols]}


def view(payload: dict | None, symbols: list[str], asked_at: str) -> dict:
    """SignalMesh's answer, one row per asked instrument in the asked order. Values untouched; a row the answer does
    not hold, or whose word this terminal does not know, is NO ANSWER."""
    if not isinstance(payload, dict) or not isinstance(payload.get("assets"), list):
        return no_answer(symbols, asked_at, "SignalMesh's answer carries no list of assets")
    modules = {m.get("module"): m for m in (payload.get("modules") or []) if isinstance(m, dict)}
    by: dict[str, dict] = {}
    for a in payload["assets"]:
        if isinstance(a, dict) and a.get("asked"):
            by.setdefault(str(a["asked"]).upper(), a)
    rows = []
    for sym in symbols:
        a = by.get(sym.upper())
        if a is None:
            rows.append(_none(sym, "SignalMesh's answer holds no entry for this name"))
            continue
        word, display = a.get("word"), a.get("display")
        if word not in WORDS or not isinstance(display, str) or not display.strip():
            rows.append(_none(sym, f"SignalMesh sent a word this terminal does not know ({word!r}) or no display text — nothing is guessed"))
            continue
        m = modules.get(a.get("module")) or {}
        inds = [i for i in (m.get("indicators") or []) if isinstance(i, dict)]
        # Platform 5.270: a named asset (GOLD, SILVER) reads its OWN word — the module's shared indicators plus its own, never
        # another asset's — and the answer names the keys that stand behind it. Only those are listed under this asset.
        # An older answer names no keys: then the word is the module's and every judged indicator of the module stands behind it.
        mk, xk = a.get("measured_keys"), a.get("missing_keys")
        if isinstance(mk, list) and isinstance(xk, list):
            behind = [i for i in inds if i.get("key") in mk or i.get("key") in xk]
        else:
            behind = [i for i in inds if not i.get("descriptive")]
        keys = {i.get("key") for i in behind}
        rows.append({"symbol": sym, "state": "ANSWERED", "word": word, "display": display, "text": str(a.get("text") or ""),
                     "coverage": a.get("coverage"), "driver": a.get("driver"), "as_of": a.get("as_of"),
                     "module": a.get("module"), "module_label": m.get("label"), "stored_as": a.get("stored_as"), "why": str(a.get("why") or ""),
                     "basis": a.get("basis"),
                     # platform 5.270's own count behind `coverage` (completeness.measured / .of), for the short form "1/3"; None on an older answer
                     "measured": _count(a, "measured"), "of": _count(a, "of"),
                     "indicators": [{k: i.get(k) for k in _IND_KEYS} for i in behind],
                     "descriptive": [{k: i.get(k) for k in _IND_KEYS} for i in inds if i.get("descriptive")],
                     "blind": [b for b in (m.get("blind") or []) if isinstance(b, dict) and b.get("key") in keys]})
    return {"rule": RULE, "state": "ANSWERED", "why": "", "asked_at": asked_at, "ask_every_s": ASK_EVERY_S, "authority": AUTHORITY,
            "platform_rule": payload.get("rule"), "platform_computed_at": payload.get("computed_at"), "platform_coverage": payload.get("coverage"),
            "assets": rows}


def off() -> dict:
    return {"rule": RULE, "state": "OFF", "why": "SMT_STRESS is not on — the box is not drawn and SignalMesh is not asked",
            "asked_at": None, "ask_every_s": ASK_EVERY_S, "authority": AUTHORITY, "platform_rule": None, "platform_computed_at": None,
            "platform_coverage": None, "assets": []}
