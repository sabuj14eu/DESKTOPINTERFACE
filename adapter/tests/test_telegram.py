"""telegram-notice-v1 — the terminal's one Telegram line (Shyam, 2026-12-06: V18 indicator fires and ZigZag BUY / SELL).

What must hold: OFF without a token and a chat id; one line per NEW LIVE fire, keyed by sender + population + id + symbol + tf
(never the id alone); BACKFILL and stale fires are never sent; DELIVERED only when Telegram answered ok with a message id;
the token and the chat id never reach a log line, a status field or an error text; a failing notice never touches a recorder."""
import logging
import re
import time
from pathlib import Path

import pytest

from signalmesh_terminal import journal as fj
from signalmesh_terminal import recorder as rec
from signalmesh_terminal import telegram as tg
from signalmesh_terminal.v18 import engine, service

SRC = Path(tg.__file__).parent
TOKEN, CHAT = "123456:AAsecretTOKENvalue", "-100987654321"
NOW = 1_800_000_000 + 900 * 500 + 60          # one minute after a 15m bar closed
BAR = NOW - 60 - 900                          # that bar's open


class Wire:
    """Stands in for Telegram: remembers every text, answers as told."""
    def __init__(self, answers=None):
        self.sent, self.answers = [], list(answers or [])

    def __call__(self, token, chat, text):
        assert (token, chat) == (TOKEN, CHAT)
        self.sent.append(text)
        a = self.answers.pop(0) if self.answers else {"ok": True, "result": {"message_id": 100 + len(self.sent)}}
        if isinstance(a, Exception):
            raise a
        return a


def notifier(wire=None, now=NOW, **kw):
    clock = {"t": now}
    n = tg.Notifier(TOKEN, CHAT, transport=wire or Wire(), clock=lambda: clock["t"], pace_s=0, retry_s=0, **kw)
    n._test_clock = clock
    return n


def fire(kind="PULLBACK", side="BUY", bar=BAR, sid=None, **levels):
    p = {"signal_id": sid or f"{'PB' if kind == 'PULLBACK' else 'SS'}-{side}-20270115081500", "entry": 3793.82, "sl": 3788.10,
         "tp1": 3799.0, "tp2": 3805.25, "grade": "A", "rr": 0.92, **levels}
    return {"type": kind, "direction": side, "bar_time": bar, "bar": 400, "payload": p, "alert": "{}"}


def zz(side="LONG", bar=None, tf="1h", module="zigzag-pullback"):
    span = fj.TF_SECONDS[tf]
    bar = (NOW // span) * span - span if bar is None else bar
    return {"symbol": "BTC", "timeframe": tf, "module": module, "method_version": "zigzag-v2", "direction": side, "entry_mode": "zone",
            "pattern": "ZIGZAG BUY LIMIT pullback after HH (HL-HH leg)", "entry_low": 98200.0, "entry_high": 98500.5, "sl": 97500.0,
            "tp1": 99900.0, "tp2": 101200.0, "made_bar": bar, "made_price": 99010.0, "detail": {"after": "HH"}}


send = lambda n: n.drain(sleep=lambda s: None)  # noqa: E731


# ------------------------------------------------------------------ off by default
def test_without_a_token_and_a_chat_nothing_is_sent_and_the_state_says_so():
    wire = Wire()
    for token, chat in (("", ""), (TOKEN, ""), ("", CHAT)):
        n = tg.Notifier(token, chat, transport=wire, clock=lambda: NOW)
        assert n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12") == "NOT_CONFIGURED"
        assert n.journal_forecast(zz(), "id1", "LIVE") == "NOT_CONFIGURED"
        n.start()
        assert n.status()["state"] == "NOT CONFIGURED" and n.status()["worker"] is False and n.send_test()["delivered"] is False
    assert wire.sent == []


def test_the_default_settings_send_nothing(fixture_app):
    from signalmesh_terminal import routes
    st = routes.notifier().status()
    assert st["state"] == "NOT CONFIGURED" and st["token_set"] is False and st["chat_set"] is False
    assert st["v18_population"] == "v18.12" and st["v18_kinds"] == ["PULLBACK", "SMART_SCALP"] and st["journal_modules"] == ["zigzag-pullback", "smc-ob", "us-index-open", "sweep-ifvg", "smc-ob-confirm"] and st["journal_timeframes"] == {"smc-ob": ["1h"], "sweep-ifvg": ["5m"], "smc-ob-confirm": ["1h"]}


def test_system_route_reports_the_telegram_state_and_no_secret(client, monkeypatch):
    d = client.get("/api/terminal/system").json()
    assert d["telegram"]["state"] == "NOT CONFIGURED" and d["telegram"]["rule"] == "telegram-notice-v2"
    from signalmesh_terminal import routes
    monkeypatch.setenv("SMT_TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("SMT_TELEGRAM_CHAT_ID", CHAT)
    routes.reset_for_tests()
    try:
        text = client.get("/api/terminal/system").text
        assert '"state":"ON"' in text.replace(" ", "") and TOKEN not in text and CHAT not in text
    finally:
        routes.reset_for_tests()


# ------------------------------------------------------------------ the v18 line
def test_a_new_live_v18_fire_is_one_line_with_the_fires_own_levels():
    wire = Wire()
    n = notifier(wire)
    assert n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12") == "QUEUED"
    assert send(n) == 1 and len(wire.sent) == 1
    lines = wire.sent[0].split("\n")
    assert lines[0] == "<b>GOLD</b> 15m · V18 PULLBACK BUY · grade A · RR 0.92"             # the asset name bold, no header line
    assert lines[1] == "Entry 3793.82 · SL 3788.10 (0.15%)" and lines[2] == "TP1 3799.00 (0.14%) · TP2 3805.25 (0.30%)"
    assert lines[3] == "Day: NOT AVAILABLE (no daily forecast for this instrument)"        # a bare notifier has no daily forecast: said, not guessed
    assert re.fullmatch(r"bar closed \d\d:\d\d UTC · sent 1 min after", lines[4])
    assert lines[5] == "id PB-BUY-20270115081500 · v18.12" and len(lines) == 6
    st = n.status()
    assert st["counts"]["delivered"] == 1 and st["recent"][0]["state"] == "DELIVERED" and st["recent"][0]["message_id"] == 101


def test_the_same_fire_twice_is_one_line_and_one_id_on_two_symbols_is_two():
    wire = Wire()
    n = notifier(wire)
    f = fire()
    assert n.v18_fire("GOLD", "15m", f, "LIVE", "v18.12", "v18.12") == "QUEUED"
    assert n.v18_fire("GOLD", "15m", f, "LIVE", "v18.12", "v18.12") == "DUPLICATE"
    assert n.v18_fire("SILVER", "15m", f, "LIVE", "v18.12", "v18.12") == "QUEUED"      # a Pine id holds no symbol
    send(n)
    assert len(wire.sent) == 2 and "<b>GOLD</b> 15m" in wire.sent[0] and "<b>SILVER</b> 15m" in wire.sent[1]


def test_one_population_speaks_so_a_fire_is_never_two_messages():
    wire = Wire()
    n = notifier(wire)
    assert n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.13 (fixes)", "v18.13") == "NOT_SELECTED"
    assert n.v18_fire("GOLD", "15m", fire(kind="PULLBACK_FILL"), "LIVE", "v18.12", "v18.12") == "NOT_SELECTED"
    assert n.v18_fire("GOLD", "15m", fire(kind="MANUAL_GATE"), "LIVE", "v18.12", "v18.12") == "NOT_SELECTED"
    assert send(n) == 0 and wire.sent == []
    other = notifier(wire, v18_population="v18.13")
    assert other.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12") == "NOT_SELECTED"
    assert other.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.13 (fixes)", "v18.13") == "QUEUED"


def test_backfill_and_stale_fires_are_never_sent():
    wire = Wire()
    n = notifier(wire)
    assert n.v18_fire("GOLD", "15m", fire(), "BACKFILL", "v18.12", "v18.12") == "NOT_LIVE"
    assert n.v18_fire("GOLD", "15m", fire(bar=BAR - 900), "LIVE", "v18.12", "v18.12") == "TOO_OLD"      # closed 16 min ago on 15m
    assert n.journal_forecast(zz(tf="4h", bar=NOW - 4 * 3600 - 1900), "old", "LIVE") == "TOO_OLD"          # 4h bar, closed 31 min ago: the 30 min cap
    assert n.journal_forecast(zz(), "back", "BACKFILL") == "NOT_LIVE"
    assert send(n) == 0 and wire.sent == []
    assert n.status()["counts"]["too_old"] == 2 and n.status()["counts"]["not_live"] == 2
    assert tg.max_age("15m") == 900 and tg.max_age("1h") == 1800 and tg.max_age("4h") == 1800


def test_a_fire_that_waited_past_its_window_is_dropped_not_sent_late():
    wire = Wire()
    n = notifier(wire)
    assert n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12") == "QUEUED"
    n._test_clock["t"] = NOW + 900
    send(n)
    assert wire.sent == [] and n.status()["counts"]["failed"] == 1 and "too long ago" in n.status()["recent"][0]["detail"]


# ------------------------------------------------------------------ the ZigZag line
def test_a_live_zigzag_plan_is_one_buy_or_sell_line():
    wire = Wire()
    n = notifier(wire)
    assert n.journal_forecast(zz("LONG"), "a", "LIVE") == "QUEUED"
    assert n.journal_forecast({**zz("SHORT"), "detail": {"after": "LL"}}, "b", "LIVE") == "QUEUED"
    assert n.journal_forecast(zz(module="swing-setup"), "c", "LIVE") == "NOT_SELECTED"        # only the modules named in the setting
    send(n)
    assert len(wire.sent) == 2
    buy = wire.sent[0].split("\n")
    assert buy[0] == "<b>BTC</b> 1h · ZigZag · BUY LIMIT after HH" and buy[1] == "Price 99010.0 · Zone 98200.0 – 98500.5"
    assert buy[2] == "SL 97500.0 (0.86%) · TP1 99900.0 (1.58%) · TP2 101200.0 (2.90%)"       # percent from the middle of the zone, 98350.25
    assert buy[3].startswith("Day: NOT AVAILABLE") and buy[4].startswith("bar closed ") and len(buy) == 5
    assert wire.sent[1].split("\n")[0] == "<b>BTC</b> 1h · ZigZag · SELL LIMIT after LL"


def smc_plan(tf="1h", side="LONG"):
    return {**zz(side, tf=tf, module="smc-ob"), "method_version": "smc-ob-v1", "pattern": "SMART MONEY BUY LIMIT — order block of the BOS above 99900",
            "detail": {"break": "BOS", "level": 99900.0}}


def test_the_smart_money_plan_sends_on_1h_only_and_stays_recorded_on_15m():
    # Shyam, 7 Dec 2026: "15m and 1h: display sl, tp, entry and message 1H only"
    wire = Wire()
    n = notifier(wire, journal_modules=("zigzag-pullback", "smc-ob"), journal_timeframes={"smc-ob": ("1h",)})
    assert n.journal_forecast(smc_plan("1h"), "h", "LIVE") == "QUEUED"
    assert n.journal_forecast(smc_plan("15m"), "m", "LIVE") == "NOT_SELECTED"
    assert n.journal_forecast(zz("LONG", tf="15m"), "z", "LIVE") == "QUEUED"                  # ZigZag is not limited: it sends on every timeframe it records
    assert n.journal_forecast(smc_plan("1h"), "b", "BACKFILL") == "NOT_LIVE"
    send(n)
    assert len(wire.sent) == 2
    line = wire.sent[0].split("\n")
    assert line[0] == "<b>BTC</b> 1h · Smart Money · BUY LIMIT at the order block" and line[1] == "Price 99010.0 · Zone 98200.0 – 98500.5"
    assert line[2] == "SL 97500.0 (0.86%) · TP1 99900.0 (1.58%) · TP2 101200.0 (2.90%)"
    assert n.status()["journal_timeframes"] == {"smc-ob": ["1h"]} and n.counts["not_selected"] == 1
    sell = tg.journal_text(smc_plan("1h", "SHORT"), NOW).split("\n")[0]
    assert sell == "<b>BTC</b> 1h · Smart Money · SELL LIMIT at the order block"


def test_a_timeframe_setting_with_a_typo_narrows_never_widens():
    assert tg.parse_timeframes("smc-ob:1h") == {"smc-ob": ("1h",)}
    assert tg.parse_timeframes(" smc-ob : 1h + 4h , zigzag-pullback:1h") == {"smc-ob": ("1h", "4h"), "zigzag-pullback": ("1h",)}
    assert tg.parse_timeframes("smc-ob:1hour") == {"smc-ob": ()}                               # an unknown timeframe: the module sends nothing, not everything
    assert tg.parse_timeframes("") == {} and tg.parse_timeframes("smc-ob") == {} and tg.parse_timeframes(":1h") == {}
    n = notifier(journal_modules=("smc-ob",), journal_timeframes=tg.parse_timeframes("smc-ob:1hour"))
    assert n.journal_forecast(smc_plan("1h"), "x", "LIVE") == "NOT_SELECTED"


# ------------------------------------------------------------------ delivered means Telegram said so
def test_delivered_only_when_telegram_answers_ok_with_a_message_id(caplog):
    wire = Wire([{"ok": True}, {"ok": True}, {"ok": True}])                 # ok without a message id is not a delivery
    n = notifier(wire)
    n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12")
    with caplog.at_level(logging.INFO):
        send(n)
    assert len(wire.sent) == tg.TRIES and n.status()["counts"] == {**n.status()["counts"], "delivered": 0, "failed": 1}
    assert n.status()["recent"][0]["state"] == "FAILED"


def test_a_wrong_token_is_not_repeated_and_a_network_fault_is():
    wire = Wire([{"ok": False, "error_code": 401, "description": "Unauthorized"}])
    n = notifier(wire)
    n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12")
    send(n)
    assert len(wire.sent) == 1 and n.status()["recent"][0]["detail"] == "401 Unauthorized"
    wire2 = Wire([OSError("connection reset"), {"ok": False, "error_code": 429, "description": "Too Many Requests", "parameters": {"retry_after": 1}}])
    n2 = notifier(wire2)
    n2.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12")
    send(n2)
    assert len(wire2.sent) == 3 and n2.status()["counts"]["delivered"] == 1


def test_the_token_and_the_chat_id_never_reach_a_log_a_status_or_an_error(caplog):
    wire = Wire([OSError(f"cannot reach https://api.telegram.org/bot{TOKEN}/sendMessage chat {CHAT}")] * tg.TRIES)
    n = notifier(wire)
    n.v18_fire("GOLD", "15m", fire(), "LIVE", "v18.12", "v18.12")
    with caplog.at_level(logging.DEBUG):
        send(n)
        test = notifier(Wire([ValueError(TOKEN)])).send_test()
    everything = caplog.text + repr(n.status()) + repr(test)
    assert TOKEN not in everything and CHAT not in everything and "***" in everything
    assert n.status()["recent"][0]["state"] == "FAILED" and test["state"] == "FAILED"


def test_the_test_line_says_it_is_not_a_signal():
    wire = Wire()
    out = notifier(wire).send_test()
    assert out == {"state": "DELIVERED", "delivered": True, "detail": "Telegram answered ok", "message_id": 101}
    assert wire.sent[0].startswith("<b>TEST</b> - NOT A SIGNAL")


def test_a_flood_is_counted_never_sent():
    wire = Wire()
    n = notifier(wire)
    words = [n.v18_fire(f"S{i}", "15m", fire(), "LIVE", "v18.12", "v18.12") for i in range(tg.MAX_QUEUE + 5)]
    assert words.count("QUEUED") == tg.MAX_QUEUE and words.count("QUEUE_FULL") == 5 and n.status()["counts"]["queue_full"] == 5


# ------------------------------------------------------------------ the recorders tell, and are never touched
@pytest.fixture(scope="module")
def result():
    from test_v18 import T0, _ctx, _gen
    return engine.run("GOLD", "15m", _gen(T0, 900, 1000, 4000, 3, 4), _ctx(4), mintick=0.01)


def test_the_v18_recorder_tells_only_about_rows_it_wrote_for_the_first_time(tmp_path, result):
    st = service.Store(tmp_path / "v18.sqlite")
    last = result["fires"][-1]
    now = last["bar_time"] + 900 + 60
    told = []
    out = service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=now, on_new=lambda *a: told.append(a))
    assert out["recorded"] == len(told) > 0
    assert {a[3] for a in told} <= {"LIVE", "BACKFILL"} and all(a[5] == "v18.12" for a in told)
    assert [a for a in told if a[2] is last][0][3] == "LIVE"
    again = []
    assert service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=now, on_new=lambda *a: again.append(a))["recorded"] == 0
    assert again == []                                                    # a restart cannot send a fire twice


def test_a_failing_listener_never_changes_a_recorder_pass(tmp_path, result):
    def boom(*a):
        raise RuntimeError("telegram is down")
    st = service.Store(tmp_path / "v18.sqlite")
    now = result["fires"][-1]["bar_time"] + 900 + 60
    quiet = service.record_pass(service.Store(tmp_path / "ref.sqlite"), lambda s, tf: result, ["GOLD"], ["15m"], now=now)
    loud = service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=now, on_new=boom)
    assert loud["recorded"] == quiet["recorded"] > 0 and loud["errors"] == quiet["errors"] == []
    from test_journal import STEP, walk
    bars = walk(seed=3)
    j1, j2 = fj.Journal(tmp_path / "a.sqlite"), fj.Journal(tmp_path / "b.sqlite")
    try:
        a = rec.run_once(j1, lambda s, tf: bars, lambda tf: ["GOLD"], [rec.FixtureDemoModule()], now=bars[-1]["t"] + STEP)
        told = []
        b = rec.run_once(j2, lambda s, tf: bars, lambda tf: ["GOLD"], [rec.FixtureDemoModule()], now=bars[-1]["t"] + STEP,
                         on_new=lambda f, fid, origin: (told.append((f["module"], fid, origin)), boom())[1])
        assert a["recorded"] == b["recorded"] == len(told) > 0 and b["errors"] == []
        assert {t[2] for t in told} <= {"LIVE", "BACKFILL"} and all(t[0] == "fixture-demo" for t in told)
        assert rec.run_once(j2, lambda s, tf: bars, lambda tf: ["GOLD"], [rec.FixtureDemoModule()], now=bars[-1]["t"] + STEP,
                            on_new=lambda *x: told.append("again"))["recorded"] == 0 and "again" not in told
    finally:
        j1.close(); j2.close()


def test_the_recorder_of_the_app_is_wired_to_the_notifier(fixture_app, monkeypatch, tmp_path):
    from signalmesh_terminal import routes
    monkeypatch.setenv("SMT_JOURNAL_PATH", str(tmp_path / "journal.sqlite"))
    routes.reset_for_tests()
    try:
        assert routes.recorder().on_new == routes.notifier().journal_forecast
        assert routes.v18_recorder().on_new == routes.notifier().v18_fire
    finally:
        routes.reset_for_tests()


# ------------------------------------------------------------------ pins
def test_telegram_is_the_only_door_out_and_it_reaches_telegram_only():
    for p in SRC.rglob("*.py"):
        t = p.read_text()
        if p.name != "telegram.py":
            assert "api.telegram.org" not in t and "sendMessage" not in t, f"{p} can send a Telegram message; only telegram.py may"
    src = (SRC / "telegram.py").read_text()
    assert src.count("urlopen(") == 1 and src.count('API = "https://api.telegram.org"') == 1
    assert "httpx" not in src and "requests" not in src            # their loggers print the request URL, which holds the token
    assert "providers" not in src and "brokers" not in src and "sqlite" not in src
    for word in ("log.info", "log.warning", "log.exception"):
        for line in (ln for ln in src.splitlines() if word in ln):
            assert "_token" not in line and "_chat" not in line and "text" not in line
    routes = (SRC / "routes.py").read_text()
    assert not re.search(r'@router\.(post|put|patch|delete)\("/telegram', routes)      # no route sends or configures it


def test_no_header_and_no_footer_line_and_the_asset_name_is_the_only_bold():
    # Shyam, 8 Dec 2026: "remove extra text - WATCH ONLY - NOT TRADED, Terminal smc-ob-v1 · a study's plan, performance NOT PROVEN make asset name bold"
    n = time.time()
    for text in (tg.v18_text("GOLD", "15m", fire(bar=int(n) - 900), "v18.12", "v18.12", n), tg.journal_text(zz(), n), tg.journal_text(smc_plan(), n)):
        assert "WATCH ONLY" not in text and "NOT PROVEN" not in text and "a study's plan" not in text
        assert text.count("<b>") == 1 and text.startswith("<b>") and text.count("</b>") == 1


def test_everything_but_the_bold_tag_is_escaped_for_telegram_html():
    f = {**zz(), "symbol": "A<B&C", "detail": {"after": "<HH>"}}
    line = tg.journal_text(f, NOW).split("\n")[0]
    assert line.startswith("<b>A&lt;B&amp;C</b> 1h") and "after &lt;HH&gt;" in line
    sent = {}
    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"ok": true, "result": {"message_id": 1}}'
    import json as _json
    def fake_open(req, timeout=0):
        sent.update(_json.loads(req.data.decode())); return Resp()
    real = tg.urllib.request.urlopen
    tg.urllib.request.urlopen = fake_open
    try:
        tg.post("T", "C", "<b>X</b>")
    finally:
        tg.urllib.request.urlopen = real
    assert sent["parse_mode"] == "HTML" and sent["text"] == "<b>X</b>"


DAY = {"state": "OK", "used_pct": 62.0, "move_pct": -31.0, "top": 100000.0, "bottom": 97000.0}


def test_the_day_line_uses_the_daily_forecasts_own_state_and_the_room_to_the_days_top_or_bottom():
    # Shyam, 8 Dec 2026: "should understand day top, bottom, when first move asset when sleep asset ... add that information possible %move"
    buy = tg.day_lines("BTC", "BUY", 98350.25, 99900.0, DAY)
    assert buy[0] == "Day: MOVING DOWN · 62% of a normal day's range used · room up 1.68% to the day top 100000.0"
    assert buy[1] == "Aim: TP1 (small) - against the day's move"
    sell = tg.day_lines("BTC", "SELL", 98350.25, 97800.0, DAY)
    assert sell[0].endswith("room down 1.37% to the day bottom 97000.0") and sell[1] == "Aim: TP2 (big) - with the day's move"
    assert tg.day_lines("BTC", "BUY", 98350.25, 99900.0, {**DAY, "move_pct": 12.0})[1] == "Aim: TP2 (big) - with the day's move"


def test_the_aim_is_small_when_the_day_is_quiet_late_or_full_and_a_quiet_asset_still_gets_its_message():
    # Shyam, 8 Dec 2026: "system should trade all time similar like v18 but ... when small tp or when big tp, not should sleep"
    quiet = tg.day_lines("BTC", "BUY", 98350.25, 98600.0, {**DAY, "used_pct": 18.0, "move_pct": 3.0})
    assert quiet[0].startswith("Day: FRESH (quiet) · 18%") and quiet[1] == "Aim: TP1 (small) - quiet so far today"
    assert tg.day_lines("BTC", "BUY", 98350.25, 98600.0, {**DAY, "used_pct": 85.0})[1] == "Aim: TP1 (small) - late in the day's range"
    assert tg.day_lines("BTC", "SELL", 98350.25, 98000.0, {**DAY, "used_pct": 120.0})[1] == "Aim: TP1 (small) - the day's range is full"
    wire = Wire()
    n = notifier(wire, journal_modules=("smc-ob",), day_context=lambda sym: {**DAY, "used_pct": 18.0, "move_pct": 3.0})
    assert n.journal_forecast(smc_plan("1h"), "q", "LIVE") == "QUEUED"          # quiet is words on the line, never a reason to stay silent
    send(n)
    assert "Day: FRESH (quiet)" in wire.sent[0] and "Aim: TP1 (small)" in wire.sent[0]


def test_a_target_beyond_the_days_forecast_edge_is_said():
    far = tg.day_lines("BTC", "BUY", 98350.25, 100500.0, {**DAY, "move_pct": 20.0})
    assert far[1] == "Aim: TP2 (big) - with the day's move · TP1 is beyond the day top"
    past = tg.day_lines("BTC", "BUY", 100200.0, 100500.0, DAY)
    assert "entry is already beyond the day top 100000.0" in past[0]


def test_without_a_daily_forecast_the_line_says_not_available_and_no_aim_is_invented():
    for ctx in (None, {"state": "NOT_AVAILABLE"}, {"state": "OK", "used_pct": None}, {"state": "OK"}):
        assert tg.day_lines("BTC", "BUY", 98350.25, 99900.0, ctx) == ["Day: NOT AVAILABLE (no daily forecast for this instrument)"]
    wire = Wire()
    def broken(sym): raise RuntimeError("upstream down")
    n = notifier(wire, journal_modules=("smc-ob",), day_context=broken)
    assert n.journal_forecast(smc_plan("1h"), "x", "LIVE") == "QUEUED"
    send(n)
    assert len(wire.sent) == 1 and "Day: NOT AVAILABLE" in wire.sent[0] and "Aim:" not in wire.sent[0]      # the message is not lost with the forecast


def test_gold_and_silver_also_send_smart_money_on_15m_and_no_other_instrument_does():
    # Shyam, 8 Dec 2026: "i want more message even 15m Smart Money special gold, silver"
    wire = Wire()
    n = notifier(wire, journal_modules=("smc-ob",), journal_timeframes={"smc-ob": ("1h",)},
                 journal_symbol_timeframes=tg.parse_symbol_timeframes("smc-ob:GOLD:15m,smc-ob:SILVER:15m"))
    plan = lambda sym, tf: {**smc_plan(tf), "symbol": sym}
    assert n.journal_forecast(plan("GOLD", "15m"), "g", "LIVE") == "QUEUED"
    assert n.journal_forecast(plan("SILVER", "15m"), "s", "LIVE") == "QUEUED"
    assert n.journal_forecast(plan("GOLD", "1h"), "g1", "LIVE") == "QUEUED"
    assert n.journal_forecast(plan("BTC", "15m"), "b", "LIVE") == "NOT_SELECTED"
    assert n.journal_forecast(plan("BTC", "1h"), "b1", "LIVE") == "QUEUED"
    assert n.status()["journal_symbol_timeframes"] == {"smc-ob:GOLD": ["15m"], "smc-ob:SILVER": ["15m"]}


def test_a_typo_in_the_instrument_setting_adds_nothing():
    assert tg.parse_symbol_timeframes("smc-ob:GOLD:15m, smc-ob:silver:15m+1h") == {("smc-ob", "GOLD"): ("15m",), ("smc-ob", "SILVER"): ("15m", "1h")}
    assert tg.parse_symbol_timeframes("smc-ob:GOLD:15mins,smc-ob:GOLD,GOLD:15m:,::,") == {}
    assert tg.parse_symbol_timeframes("") == {} and tg.parse_symbol_timeframes(None) == {}


# ---------------------------------------------------------------- smc-ob-v2 (Shyam, 17 Dec 2026: "send telegram message … otherwise i will not see")
def smc2_entry(tf="1h", side="SHORT", sym="BTC"):
    f = zz(side, tf=tf, module="smc-ob-confirm")
    px = f["made_price"]
    return {**f, "symbol": sym, "method_version": "smc-ob-v2", "entry_mode": "at_close", "entry_low": px, "entry_high": px,
            "pattern": "SMART MONEY v2 SELL — order block of the BOS below 98000: rejection candle, then confirmation",
            "detail": {"break": "BOS", "level": 98000.0, "after": "rejection + confirmation"}}


def test_smart_money_v2_follows_v1s_timeframes_and_says_rejection_and_confirmation():
    from signalmesh_terminal.config import Settings
    n = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT))
    assert "smc-ob-confirm" in n.journal_modules and n.journal_timeframes["smc-ob-confirm"] == n.journal_timeframes["smc-ob"] == ("1h",)
    assert n.journal_symbol_timeframes[("smc-ob-confirm", "GOLD")] == n.journal_symbol_timeframes[("smc-ob", "GOLD")] == ("15m",)
    wire = Wire()
    m = notifier(wire, journal_modules=n.journal_modules, journal_timeframes=n.journal_timeframes, journal_symbol_timeframes=n.journal_symbol_timeframes)
    assert m.journal_forecast(smc2_entry("1h"), "a", "LIVE") == "QUEUED"
    assert m.journal_forecast(smc2_entry("15m"), "b", "LIVE") == "NOT_SELECTED"                 # recorded and drawn on 15m, sent on 1h — as v1
    assert m.journal_forecast(smc2_entry("15m", sym="GOLD"), "c", "LIVE") == "QUEUED"           # gold and silver also on 15m — as v1
    assert m.journal_forecast(smc2_entry("1h"), "d", "BACKFILL") == "NOT_LIVE"
    assert m.journal_forecast(smc_plan("1h"), "e", "LIVE") == "QUEUED"                          # v1 still sends its own line: two studies, two senders
    send(m)
    head = wire.sent[0].split("\n")
    assert head[0] == "<b>BTC</b> 1h · Smart Money v2 · SELL at the order block after rejection + confirmation"
    assert head[1].startswith("Price ") and " · Entry " in head[1] and "Zone" not in head[1] and "LIMIT" not in head[0]
    assert head[2].startswith("SL ") and " · TP1 " in head[2] and " · TP2 " in head[2]
    assert any("Smart Money · BUY LIMIT at the order block" in t for t in wire.sent)


def test_smart_money_v2_has_its_own_switch_and_a_setting_that_names_it_wins():
    from signalmesh_terminal.config import Settings
    off = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_smc_confirm=False))
    assert "smc-ob-confirm" not in off.journal_modules and "smc-ob-confirm" not in off.journal_timeframes
    own = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_journal_timeframes="smc-ob:1h,smc-ob-confirm:15m+1h",
                                    telegram_journal_symbol_timeframes="smc-ob:GOLD:15m"))
    assert own.journal_timeframes["smc-ob-confirm"] == ("15m", "1h") and ("smc-ob-confirm", "GOLD") in own.journal_symbol_timeframes
    listed = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_journal_modules="zigzag-pullback"))
    assert listed.journal_modules[-1] == "smc-ob-confirm" and "smc-ob" not in listed.journal_modules      # a list written before v2 existed need not change


def test_strategy_7_sends_on_5m_only_and_the_one_bar_limit_is_not_moved():
    """22 Dec 2026, on the box: two 1m calls were seen 95 and 109 seconds after their bars closed and neither was sent — the recorder
    passes about once a minute, and a message may be late by one bar at most. The limit stays; the study sends on 5m, where it holds."""
    from signalmesh_terminal.config import Settings
    assert tg.max_age("1m") == 60.0 and tg.max_age("5m") == 300.0                              # the limit itself: one bar, unchanged
    n = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT))
    assert n.journal_timeframes["sweep-ifvg"] == ("5m",)
    wire = Wire()
    m = notifier(wire, journal_modules=n.journal_modules, journal_timeframes=n.journal_timeframes, journal_symbol_timeframes=n.journal_symbol_timeframes)
    call = lambda tf: {**smc_plan(tf), "module": "sweep-ifvg", "symbol": "US100", "made_bar": NOW - tg.TF_SECONDS[tf] - 100}   # seen 100 s after its bar closed
    assert m.journal_forecast(call("1m"), "a", "LIVE") == "NOT_SELECTED"                       # drawn and recorded on 1m, not sent
    assert m.journal_forecast(call("5m"), "b", "LIVE") == "QUEUED"                             # 100 s after a 5m bar is inside one bar
    assert m.journal_forecast(call("5m"), "c", "BACKFILL") == "NOT_LIVE"
    # a list that names the module wins, a typo sends nothing, empty = every timeframe it runs on
    named = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_journal_timeframes="smc-ob:1h,sweep-ifvg:1m+5m"))
    assert named.journal_timeframes["sweep-ifvg"] == ("1m", "5m")
    typo = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_sweep_ifvg_timeframes="5min"))
    assert typo.journal_timeframes["sweep-ifvg"] == ()
    every = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_sweep_ifvg_timeframes=""))
    assert "sweep-ifvg" not in every.journal_timeframes and "sweep-ifvg" in every.journal_modules
    off = tg.from_settings(Settings(telegram_bot_token=TOKEN, telegram_chat_id=CHAT, telegram_sweep_ifvg=False))
    assert "sweep-ifvg" not in off.journal_modules and "sweep-ifvg" not in off.journal_timeframes

