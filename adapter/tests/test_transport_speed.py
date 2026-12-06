"""Speed without touching a number (Shyam, 6 Dec 2026: "make terminal faster"): the content-hashed script is cacheable, answers are
compressed for a browser that asks, and every DATA answer stays no-store with the same bytes."""
import gzip
import json

from fastapi.testclient import TestClient


def test_a_data_answer_is_compressed_only_when_asked_and_decodes_to_the_same_json(client):
    path = "/api/terminal/candles?symbol=GOLD&tf=15m&n=500"
    plain = client.get(path, headers={"Accept-Encoding": "identity"})
    assert plain.status_code == 200 and "content-encoding" not in plain.headers
    packed = client.get(path, headers={"Accept-Encoding": "gzip"})
    assert packed.headers["content-encoding"] == "gzip" and packed.headers["cache-control"] == "no-store"
    a, b = plain.json(), packed.json()
    a.pop("provenance"), b.pop("provenance")                                      # carries the time of each read
    assert a == b and len(json.dumps(a)) > 5000                                # the same answer either way
    assert len(gzip.compress(plain.content, 5)) < len(plain.content) / 2      # and worth doing


def test_a_small_answer_is_not_compressed(client):
    r = client.get("/api/terminal/health", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and (len(r.content) >= 1024 or "content-encoding" not in r.headers)


def test_hashed_assets_are_kept_by_the_browser_and_the_page_itself_is_not(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><script src=/assets/index-abc123.js></script>")
    (dist / "assets" / "index-abc123.js").write_text("console.log(1);" * 200)
    for k, v in (("SMT_PROVIDER", "fixture"), ("SMT_ENV", "test"), ("SMT_ACCESS_TOKEN", ""), ("SMT_AUTH", "open"), ("SMT_WEB_DIST", str(dist))):
        monkeypatch.setenv(k, v)
    from signalmesh_terminal import routes
    from signalmesh_terminal.main import create_app
    routes.reset_for_tests()
    c = TestClient(create_app())
    js = c.get("/assets/index-abc123.js", headers={"Accept-Encoding": "gzip"})
    assert js.status_code == 200 and js.headers["cache-control"] == "public, max-age=31536000, immutable" and js.headers["content-encoding"] == "gzip"
    assert js.text == "console.log(1);" * 200
    assert c.get("/").headers["cache-control"] == "no-store"                    # index.html names the new files after a release
    assert c.get("/assets/nope.js").headers["cache-control"] == "no-store"      # a miss is never cached
    assert c.get("/api/terminal/health").headers["cache-control"] == "no-store"
    assert json.loads(c.get("/api/terminal/health").content)["build"]
    routes.reset_for_tests()
