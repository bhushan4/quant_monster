"""The local web server: JSON for each screen, plus the page itself."""
import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import sources as src
from .alerts import AlertBook, send_ntfy
from .cache import Cache, SourceError

load_dotenv()
log = logging.getLogger("qm")
cache = Cache()
MIN, HOUR = 60, 3600


def get_quotes(names):
    return cache.get(("quotes", tuple(names)), 25, "Yahoo Finance (yfinance)", lambda: src.quotes(names))


book = AlertBook(Path(os.getenv("QM_DATA_DIR") or "data") / "alerts.json", src.quotes)


async def watch_alerts():
    every = max(15, int(os.getenv("QM_ALERT_INTERVAL") or 60))
    while True:
        try:
            await asyncio.to_thread(book.check)
        except Exception as e:
            log.warning("alert check: %s", e)
        await asyncio.sleep(every)


@asynccontextmanager
async def lifespan(_):
    task = asyncio.create_task(watch_alerts())
    yield
    task.cancel()


app = FastAPI(title="quant_monster", lifespan=lifespan)
# Refuse other host names, so a web page elsewhere cannot reach this server through DNS tricks.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])


@app.exception_handler(ValueError)
def bad_request(_: Request, e: ValueError):
    return JSONResponse({"error": str(e)}, 400)


@app.exception_handler(SourceError)
def source_failed(_: Request, e: SourceError):
    return JSONResponse({"error": str(e)}, 502)


@app.get("/api/status")
def status():
    return {"sec": bool(os.getenv("SEC_IDENTITY")), "fred": bool(os.getenv("FRED_API_KEY")),
            "phone": bool(os.getenv("NTFY_TOPIC")), "sentiment": src.sentiment_ready(),
            "countries": src.COUNTRIES}


@app.get("/api/indices")
def indices():
    return cache.get("indices", 5 * MIN, "Yahoo Finance (OpenBB)", src.world_indices)


@app.get("/api/history")
def history(symbol: str, period: str = "1y"):
    s = src.symbol(symbol)
    return cache.get(("history", s, period), 5 * MIN, "Yahoo Finance (yfinance)", lambda: src.history(s, period))


@app.get("/api/quotes")
def quotes(symbols: str):
    return get_quotes(src.symbols(symbols))


@app.get("/api/sectors")
def sectors(country: str = "United States"):
    return cache.get(("sectors", country), 15 * MIN, "FinanceDatabase, prices from Yahoo Finance",
                     lambda: src.sectors(country))


@app.get("/api/companies")
def companies(country: str, sector: str):
    return cache.get(("companies", country, sector), 24 * HOUR, "FinanceDatabase",
                     lambda: src.companies(country, sector))


@app.get("/api/ratios")
def ratios(symbol: str):
    s = src.symbol(symbol)
    return cache.get(("ratios", s), 12 * HOUR, "FinanceToolkit, statements from Yahoo Finance",
                     lambda: src.ratios(s))


@app.get("/api/curve")
def curve():
    return cache.get("curve", HOUR, lambda d: d["source"], src.curve)


@app.get("/api/news")
def news(symbol: str):
    s = src.symbol(symbol)
    return cache.get(("news", s), 10 * MIN,
                     lambda d: "Yahoo Finance" + ("" if d["note"] else ", sentiment by FinBERT"),
                     lambda: src.news(s))


@app.get("/api/filings")
def filings(symbol: str):
    s = src.symbol(symbol)
    return cache.get(("filings", s), 30 * MIN, "SEC EDGAR (edgartools)", lambda: src.filings(s))


@app.get("/api/correlation")
def correlation(symbols: str, days: int = 365):
    names = src.symbols(symbols, limit=15)
    return cache.get(("corr", tuple(names), days), 30 * MIN, "Yahoo Finance (yfinance)",
                     lambda: src.correlation(names, days))


class NewAlert(BaseModel):
    symbol: str
    direction: str
    level: float


@app.get("/api/alerts")
def list_alerts():
    return {"data": book.list(), "source": "ntfy", "as_of": src.now(), "stale": False}


@app.post("/api/alerts")
def add_alert(a: NewAlert):
    s = src.symbol(a.symbol)
    get_quotes([s])  # rejects a symbol that has no price
    return book.add(s, a.direction, a.level)


@app.delete("/api/alerts/{alert_id}")
def delete_alert(alert_id: str):
    book.remove(alert_id)
    return {"ok": True}


@app.post("/api/alerts/test")
def test_alert():
    try:
        sent = send_ntfy("quant_monster", "Test message. Your alerts will arrive here.")
    except Exception as e:
        raise SourceError(f"ntfy did not accept the message: {str(e)[:150]}") from e
    if not sent:
        raise ValueError("Set NTFY_TOPIC in .env and restart first")
    return {"ok": True}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
