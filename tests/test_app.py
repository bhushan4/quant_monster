import json

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from qm import alerts, sources as src
from qm.cache import Cache, SourceError


def frame(closes, end="2026-12-23"):
    days = pd.bdate_range(end=end, periods=len(closes))
    c = pd.Series(closes, index=days, dtype=float)
    return pd.DataFrame({"Open": c, "High": c + 1, "Low": c - 1, "Close": c, "Volume": 1000})


@pytest.fixture
def yahoo(monkeypatch):
    data = {}
    monkeypatch.setattr(src, "_frames", lambda names, **kw: {s: data[s] for s in names if s in data})
    return data


# ---- input
def test_symbols_are_cleaned_and_checked():
    assert src.symbols("aapl, brk-b ^gspc  AAPL") == ["AAPL", "BRK-B", "^GSPC"]
    for bad in ("", "<b>", "A" * 16, "../x"):
        with pytest.raises(ValueError):
            src.symbols(bad)
    with pytest.raises(ValueError):
        src.symbols(" ".join(f"A{i}" for i in range(31)))


def test_num_drops_values_json_cannot_hold():
    assert src.num(float("nan")) is None and src.num(np.inf) is None and src.num("x") is None
    assert src.num(np.float64(1.23456)) == 1.2346


# ---- calculations
def test_quotes(yahoo):
    yahoo["AAPL"] = frame([100, 200, 150])
    q = src.quotes(["AAPL", "NOPE"])
    assert len(q) == 1
    assert (q[0]["price"], q[0]["change"], q[0]["change_pct"]) == (150, -50, -25)
    assert q[0]["high_52w"] == 201 and q[0]["low_52w"] == 99
    with pytest.raises(SourceError):
        src.quotes(["NOPE"])


def test_correlation(yahoo):
    rng = np.random.default_rng(1)
    r = rng.normal(0, 0.01, 60)
    yahoo["A"] = frame(100 * np.cumprod(1 + r))
    yahoo["B"] = frame(50 * np.cumprod(1 + 2 * r))
    yahoo["C"] = frame(80 * np.cumprod(1 - r))
    c = src.correlation(["A", "B", "C", "ZZZ"], 90)
    assert c["missing"] == ["ZZZ"] and c["observations"] == 59
    assert c["pairs"][0] == {"a": "A", "b": "B", "value": 1.0}
    assert c["matrix"][0][2] == -1.0
    with pytest.raises(ValueError):
        src.correlation(["A"], 90)


def test_curve_picks_the_nearest_earlier_day(monkeypatch):
    days = pd.bdate_range("2025-11-01", "2026-12-22")
    df = pd.DataFrame({"year_2": 4.0, "year_10": np.linspace(3.5, 5.0, len(days))}, index=days)
    monkeypatch.setattr(src, "_treasury", lambda: (df, "test"))
    c = src.curve()
    assert c["tenors"] == ["2Y", "10Y"]
    assert [x["date"] for x in c["lines"]] == ["2026-12-22", "2026-11-20", "2025-12-22"]
    assert c["spread"][0]["value"] == -0.5 and c["spread"][-1]["value"] == 1.0


def test_curve_uses_fred_when_a_key_is_set(monkeypatch):
    asked = []

    class Fred:
        def __init__(self, api_key):
            assert api_key == "k"

        def get_series(self, code, observation_start):
            asked.append(code)
            return pd.Series([4.0, 4.1], index=pd.to_datetime(["2026-12-21", "2026-12-22"]))

    monkeypatch.setenv("FRED_API_KEY", "k")
    monkeypatch.setattr("fredapi.Fred", Fred)
    c = src.curve()
    assert c["source"].startswith("FRED") and len(asked) == 11 and c["lines"][0]["values"][0] == 4.1


def test_which_ratios_are_percentages():
    pct = lambda name: bool(src._PERCENT.search(name))
    assert all(map(pct, ["Gross Margin", "Return on Equity", "Dividend Yield", "SGA-to-Revenue Ratio"]))
    assert not any(map(pct, ["Price-to-Earnings-Growth", "Price-to-Sales", "Current Ratio", "Days of Sales Outstanding"]))


# ---- cache
def test_cache_reuses_then_falls_back_to_old_data():
    now, calls = [0], []
    cache = Cache(clock=lambda: now[0])

    def load():
        calls.append(1)
        if len(calls) > 1:
            raise RuntimeError("down")
        return 7

    assert cache.get("k", 10, "s", load)["data"] == 7
    assert cache.get("k", 10, "s", load)["stale"] is False and len(calls) == 1
    now[0] = 11
    old = cache.get("k", 10, "s", load)
    assert old["data"] == 7 and old["stale"] is True
    with pytest.raises(SourceError, match="down"):
        cache.get("other", 10, "s", load)


# ---- alerts
def test_alert_fires_once_and_survives_restart(tmp_path):
    price, sent = {"AAPL": 99.0}, []
    quotes = lambda names: [{"symbol": s, "price": price[s]} for s in names]
    path = tmp_path / "a.json"
    book = alerts.AlertBook(path, quotes, lambda t, m: sent.append((t, m)) or True)
    book.add("aapl", "above", 100)
    book.check()
    assert not sent
    price["AAPL"] = 100.0
    book.check()
    book.check()
    assert sent == [("AAPL above 100", "AAPL is at 100")]
    again = alerts.AlertBook(path, quotes).list()[0]
    assert again["status"] == "fired" and again["phone"] == "sent"


def test_failed_phone_message_is_retried_with_the_price_that_fired(tmp_path):
    price, tries = {"X": 5.0}, []

    def send(title, message):
        tries.append(message)
        if len(tries) == 1:
            raise RuntimeError("offline")
        return True

    book = alerts.AlertBook(tmp_path / "a.json", lambda n: [{"symbol": "X", "price": price["X"]}], send)
    book.add("X", "below", 6)
    book.check()
    assert book.list()[0]["phone"] == "pending"
    price["X"] = 9.0
    book.check()
    assert tries == ["X is at 5", "X is at 5"] and book.list()[0]["phone"] == "sent"


def test_bad_alerts_are_refused(tmp_path):
    book = alerts.AlertBook(tmp_path / "a.json", lambda n: [])
    for args in (("X", "near", 1), ("X", "above", -1), ("X", "above", float("nan")), ("<x>", "above", 1)):
        with pytest.raises(ValueError):
            book.add(*args)
    with pytest.raises(ValueError):
        book.remove("nope")


def test_ntfy_request(monkeypatch):
    seen = {}

    class Ok:
        def raise_for_status(self): ...

    monkeypatch.setattr(alerts.httpx, "post", lambda url, json, timeout: seen.update(url=url, body=json) or Ok())
    monkeypatch.delenv("NTFY_TOPIC", raising=False)
    assert alerts.send_ntfy("t", "m") is None and not seen
    monkeypatch.setenv("NTFY_TOPIC", "secret")
    assert alerts.send_ntfy("t", "m") is True
    assert seen["url"] == "https://ntfy.sh" and seen["body"]["topic"] == "secret"


# ---- server
@pytest.fixture
def client(tmp_path, monkeypatch):
    from qm import server

    monkeypatch.setattr(server, "cache", Cache())
    monkeypatch.setattr(server, "book", alerts.AlertBook(tmp_path / "a.json", src.quotes))
    return TestClient(server.app)   # not used as a context manager, so the alert loop stays off


def test_routes(client, yahoo):
    yahoo["AAPL"] = frame([1, 2, 3])
    assert client.get("/").status_code == 200
    r = client.get("/api/history", params={"symbol": "aapl"}).json()
    assert r["data"][-1]["close"] == 3 and r["stale"] is False
    json.dumps(r, allow_nan=False)
    assert client.get("/api/history", params={"symbol": "<x>"}).status_code == 400
    assert client.get("/api/history", params={"symbol": "NOPE"}).status_code == 502
    assert client.get("/api/history", params={"symbol": "AAPL", "period": "2h"}).status_code == 400
    assert client.post("/api/alerts", json={"symbol": "NOPE", "direction": "above", "level": 1}).status_code == 502
    a = client.post("/api/alerts", json={"symbol": "AAPL", "direction": "above", "level": 1}).json()
    assert client.delete(f"/api/alerts/{a['id']}").json() == {"ok": True}


def test_other_hosts_are_refused(client):
    assert client.get("/api/status", headers={"host": "evil.example"}).status_code == 400


def test_filings_need_an_identity(client, monkeypatch):
    monkeypatch.delenv("SEC_IDENTITY", raising=False)
    r = client.get("/api/filings", params={"symbol": "AAPL"})
    assert r.status_code == 502 and "SEC_IDENTITY" in r.json()["error"]


# ---- real sources, only with: pytest -m live
@pytest.mark.live
@pytest.mark.parametrize("path,params", [
    ("indices", {}), ("history", {"symbol": "SAP.DE"}), ("quotes", {"symbols": "AAPL,MSFT"}),
    ("sectors", {"country": "Germany"}), ("ratios", {"symbol": "MSFT"}), ("curve", {}),
    ("news", {"symbol": "AAPL"}), ("filings", {"symbol": "AAPL"}), ("filings", {"symbol": "BRK-B"}),
    ("correlation", {"symbols": "AAPL,MSFT,SAP.DE"}),
])
def test_live(client, path, params):
    r = client.get(f"/api/{path}", params=params)
    assert r.status_code == 200, r.text
    assert r.json()["data"]
