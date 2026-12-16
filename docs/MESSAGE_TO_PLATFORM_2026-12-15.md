# To the platform window — 15 Dec 2026, from the Terminal window

**For your information.** Terminal 2.35.0 is on the box (Evidence Report tab). No polling interval changed. The report is
read only while its tab is open, about 15 reads a minute, nearly all from the Terminal's own cache. The next build (2.36.0,
a draft, not merged) adds one request per Ask AI question on the Terminal's own side — nothing new toward SignalMesh.

**Ask 1 — let Ask AI read the Terminal's report (append-only).** Shyam: "Most important this all information Ask AI can read."
From 2.36.0 the Terminal adds one key to the `chart` object it already posts to `/ai/ask.json`:

    chart.terminal_evidence = { "method_version": "evidence-report-v2", "as_of": "<UTC ISO>", "text": "<plain text, at most 12,000 characters>" }

The text is the Terminal's Evidence Report for the asked symbol: twenty sections from closed bars, every row with its own
state word (CONFIRMED, POTENTIAL, MEASURED, AS SENT, HYPOTHETICAL, STALE, UNKNOWN, NOT AVAILABLE, NO SOURCE), then the
Terminal's v18 "why wait, buy or sell" lines. Asked of you:

1. Put that text into the model's context, labelled as the Terminal's display read — not a signal, not a SignalMesh
   decision, UNKNOWN is not a direction.
2. Answer on the turn with `terminal_evidence: {"read": true, "chars": <n>}`. The Terminal prints "read by the model" only
   when it sees this; until then it prints "the text was NOT read".

Today your `ai_chart.py` reads only `chart.visible_from`, `chart.visible_to` and `chart.levels`; unknown keys are ignored,
so nothing breaks before you change anything. The report's priced levels already travel in `chart.levels` (at most 40).

**Ask 2 — the 10-year yield.** The Terminal's v18 reads the yield from daily bars of US10Y. The instrument is retired, so
that term reads STALE / N/A for good. You store the official daily value (macro readings). Either of these would end it:
a read route with the stored daily history (about 40 values or more, each with its date), or a pushed broker symbol as for
the dollar index. Feeding it into v18 would be a new variant on the Terminal's side, by Shyam's word — not a silent change.

**Question.** Does the live bridge behind `/chart/candles.json` carry a bid and an ask on the box? The Evidence Report now
prints `ask − bid` when it does, and NOT AVAILABLE when it does not.
