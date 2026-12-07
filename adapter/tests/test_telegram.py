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
    assert st["v18_population"] == "v18.12" and st["v18_kinds"] == ["PULLBACK", "SMART_SCALP"] and st["journal_modules"] == ["zigzag-pullback", "smc-ob"] and st["journal_timeframes"] == {"smc-ob": ["1h"]}


def test_system_route_reports_the_telegram_state_and_no_secret(client, monkeypatch):
    d = client.get("/api/terminal/system").json()
    assert d["telegram"]["state"] == "NOT CONFIGURED" and d["telegram"]["rule"] == "telegram-notice-v1"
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
    assert lines[0] == "WATCH ONLY - NOT TRADED"
    assert lines[1] == "V18 indicator · PULLBACK BUY" and lines[2] == "GOLD 15m · grade A · RR 0.92"
    assert lines[3] == "Entry 3793.82 · SL 3788.10" and lines[4] == "TP1 3799.00 · TP2 3805.25"
    assert re.fullmatch(r"bar closed \d\d:\d\d UTC · sent 1 min after", lines[5])
    assert lines[6] == "id PB-BUY-20270115081500 · Terminal v18.12"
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
    assert len(wire.sent) == 2 and "GOLD 15m" in wire.sent[0] and "SILVER 15m" in wire.sent[1]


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
    assert buy[0] == "WATCH ONLY - NOT TRADED" and buy[1] == "ZigZag · BUY LIMIT after HH" and buy[2] == "BTC 1h · price 99010.0"
    assert buy[3] == "Zone 98200.0 – 98500.5 · SL 97500.0" and buy[4] == "TP1 99900.0 · TP2 101200.0"
    assert buy[6] == "Terminal zigzag-v2 · a study's plan, performance NOT PROVEN"
    assert wire.sent[1].split("\n")[1] == "ZigZag · SELL LIMIT after LL"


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
    assert line[0] == "WATCH ONLY - NOT TRADED" and line[1] == "Smart Money · BUY LIMIT at the order block" and line[2] == "BTC 1h · price 99010.0"
    assert line[3] == "Zone 98200.0 – 98500.5 · SL 97500.0" and line[4] == "TP1 99900.0 · TP2 101200.0"
    assert line[6] == "Terminal smc-ob-v1 · a study's plan, performance NOT PROVEN"
    assert n.status()["journal_timeframes"] == {"smc-ob": ["1h"]} and n.counts["not_selected"] == 1
    sell = tg.journal_text(smc_plan("1h", "SHORT"), NOW).split("\n")[1]
    assert sell == "Smart Money · SELL LIMIT at the order block"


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
    assert wire.sent[0].startswith("TEST - NOT A SIGNAL")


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


def test_every_message_starts_with_the_watch_only_line():
    n = time.time()
    assert tg.v18_text("GOLD", "15m", fire(bar=int(n) - 900), "v18.12", "v18.12", n).split("\n")[0] == tg.HEAD == "WATCH ONLY - NOT TRADED"
    assert tg.journal_text(zz(), n).split("\n")[0] == tg.HEAD
