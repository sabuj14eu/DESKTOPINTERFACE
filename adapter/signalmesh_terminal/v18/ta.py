"""Pine Script v6 built-ins with Pine's OWN semantics (not "close enough" versions).

Every function returns a full per-bar list aligned with its input, `NA` where Pine returns na.
The definitions are the ones TradingView documents for each built-in:

* ta.ema / ta.rma — seeded with ta.sma of the first `length` values (na before that), then
  alpha*src + (1-alpha)*prev with alpha 2/(n+1) (ema) or 1/n (rma).
* ta.sma — na whenever any of the last `length` values is na.
* ta.tr(true) — high-low on the first bar; ta.tr (handle_na=false) is na there.
* ta.atr(n) = ta.rma(ta.tr(true), n).
* ta.rsi — rma of gains / losses; 100 when the loss average is 0, 0 when the gain average is 0.
* ta.dmi — TradingView's reference implementation (rma smoothing, fixnan on DI, sum==0 -> 1).
* ta.pivothigh/low(src, L, L) — confirmed L bars later; the centre must be STRICTLY above every
  left bar and not below any right bar (ties resolve to the left-most bar).
* ta.highest/lowest — window includes the current bar; na until `length` bars exist.
* Pine math.round — half away from zero (Python's round() is banker's rounding and is not used).
"""
from __future__ import annotations

import math

NA = float("nan")


def na(x) -> bool:
    return x is None or (isinstance(x, float) and x != x)


def nz(x, y=0.0):
    return y if na(x) else x


def pmax(*a):
    return NA if any(na(v) for v in a) else max(a)


def pmin(*a):
    return NA if any(na(v) for v in a) else min(a)


def pround(x, nd: int = 0):
    """Pine math.round: half away from zero. NA stays NA."""
    if na(x):
        return NA
    m = 10 ** nd
    v = abs(x) * m
    r = math.floor(v + 0.5)
    # guard binary noise like 2.675*100 = 267.49999…
    if abs(v - (math.floor(v) + 0.5)) < 1e-9:
        r = math.floor(v) + 1
    out = math.copysign(r / m, x)
    return int(out) if nd == 0 else out


def sma(src: list, n: int) -> list:
    out, s, bad = [NA] * len(src), 0.0, 0
    for i, v in enumerate(src):
        if na(v):
            bad += 1
        else:
            s += v
        if i >= n:
            old = src[i - n]
            if na(old):
                bad -= 1
            else:
                s -= old
        if i >= n - 1 and bad == 0:
            out[i] = s / n
    return out


def _seeded(src: list, n: int, alpha: float) -> list:
    out, seed = [NA] * len(src), sma(src, n)
    prev = NA
    for i, v in enumerate(src):
        if na(prev):
            prev = seed[i]
        else:
            prev = NA if na(v) else alpha * v + (1 - alpha) * prev
        out[i] = prev
    return out


def ema(src: list, n: int) -> list:
    return _seeded(src, n, 2.0 / (n + 1))


def rma(src: list, n: int) -> list:
    return _seeded(src, n, 1.0 / n)


def tr(h: list, l: list, c: list, handle_na: bool) -> list:
    out = []
    for i in range(len(h)):
        if i == 0:
            out.append(h[0] - l[0] if handle_na else NA)
        else:
            out.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    return out


def atr(h, l, c, n: int) -> list:
    return rma(tr(h, l, c, True), n)


def rsi(c: list, n: int) -> list:
    up = [NA] + [max(c[i] - c[i - 1], 0.0) for i in range(1, len(c))]
    dn = [NA] + [max(c[i - 1] - c[i], 0.0) for i in range(1, len(c))]
    u, d = rma(up, n), rma(dn, n)
    out = []
    for a, b in zip(u, d):
        if na(a) or na(b):
            out.append(NA)
        elif b == 0:
            out.append(100.0)
        elif a == 0:
            out.append(0.0)
        else:
            out.append(100.0 - 100.0 / (1.0 + a / b))
    return out


def _fixnan(src: list) -> list:
    out, last = [], NA
    for v in src:
        if not na(v):
            last = v
        out.append(last)
    return out


def dmi(h, l, c, di_len: int, adx_len: int):
    n = len(h)
    up = [NA] + [h[i] - h[i - 1] for i in range(1, n)]
    down = [NA] + [-(l[i] - l[i - 1]) for i in range(1, n)]
    plus_dm = [NA if na(u) else (u if (u > d and u > 0) else 0.0) for u, d in zip(up, down)]
    minus_dm = [NA if na(d) else (d if (d > u and d > 0) else 0.0) for u, d in zip(up, down)]
    trur = rma(tr(h, l, c, False), di_len)
    rp, rm = rma(plus_dm, di_len), rma(minus_dm, di_len)
    plus = _fixnan([NA if na(a) or na(t) or t == 0 else 100 * a / t for a, t in zip(rp, trur)])
    minus = _fixnan([NA if na(a) or na(t) or t == 0 else 100 * a / t for a, t in zip(rm, trur)])
    ratio = []
    for p, m in zip(plus, minus):
        if na(p) or na(m):
            ratio.append(NA)
        else:
            s = p + m
            ratio.append(abs(p - m) / (1 if s == 0 else s))
    adx = [NA if na(v) else 100 * v for v in rma(ratio, adx_len)]
    return plus, minus, adx


def highest(src: list, n: int) -> list:
    return [max(src[i - n + 1:i + 1]) if i >= n - 1 else NA for i in range(len(src))]


def lowest(src: list, n: int) -> list:
    return [min(src[i - n + 1:i + 1]) if i >= n - 1 else NA for i in range(len(src))]


def pivothigh(src: list, ln: int) -> list:
    out = [NA] * len(src)
    for i in range(2 * ln, len(src)):
        c = i - ln
        pv = src[c]
        if all(src[k] < pv for k in range(c - ln, c)) and all(src[k] <= pv for k in range(c + 1, i + 1)):
            out[i] = pv
    return out


def pivotlow(src: list, ln: int) -> list:
    out = [NA] * len(src)
    for i in range(2 * ln, len(src)):
        c = i - ln
        pv = src[c]
        if all(src[k] > pv for k in range(c - ln, c)) and all(src[k] >= pv for k in range(c + 1, i + 1)):
            out[i] = pv
    return out


def tostr(x, fmt: str = "") -> str:
    """Pine str.tostring for the formats this script uses: '#.####', '#.##', '#.#', default."""
    if isinstance(x, bool):
        return "true" if x else "false"
    if na(x):
        return "NaN"
    if isinstance(x, int):
        return str(x)
    if fmt:
        nd = len(fmt.split(".")[1]) if "." in fmt else 0
        v = pround(x, nd)
        s = f"{v:.{nd}f}" if nd else str(int(v))
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    if float(x).is_integer():
        return str(int(x))
    s = f"{x:.10f}".rstrip("0").rstrip(".")
    return s
