"""One function per terminal screen. Each returns plain JSON-ready data."""
import importlib.util
import logging
import math
import os
import re
import threading
from datetime import date, datetime, timedelta

import pandas as pd
import yfinance as yf

from .cache import BadInput, SourceError

# yfinance keeps shared state while downloading, so calls must not overlap.
_yahoo = threading.Lock()
_SYMBOL = re.compile(r"^[A-Z0-9^][A-Z0-9.^=\-]{0,14}$")

INDICES = {
    "^GSPC": ("S&P 500", "Americas"), "^NDX": ("Nasdaq 100", "Americas"),
    "^DJI": ("Dow Jones", "Americas"), "^RUT": ("Russell 2000", "Americas"),
    "^GSPTSE": ("S&P/TSX", "Americas"), "^BVSP": ("Bovespa", "Americas"),
    "^STOXX50E": ("Euro Stoxx 50", "Europe"), "^GDAXI": ("DAX", "Europe"),
    "^FTSE": ("FTSE 100", "Europe"), "^FCHI": ("CAC 40", "Europe"),
    "^N225": ("Nikkei 225", "Asia-Pacific"), "^HSI": ("Hang Seng", "Asia-Pacific"),
    "^NSEI": ("Nifty 50", "Asia-Pacific"), "^BSESN": ("Sensex", "Asia-Pacific"),
    "000001.SS": ("Shanghai", "Asia-Pacific"), "^AXJO": ("ASX 200", "Asia-Pacific"),
}
# Home exchanges only. FinanceDatabase also lists the same company on many foreign and regional ones.
EXCHANGES = {
    "United States": ["NYQ", "NMS", "NGM", "NCM", "ASE"], "Germany": ["GER"], "United Kingdom": ["LSE"],
    "France": ["PAR"], "Netherlands": ["AMS"], "Switzerland": ["EBS"], "India": ["NSI", "BSE"], "Japan": ["JPX"],
    "Canada": ["TOR"], "Australia": ["ASX"],
}
COUNTRIES = list(EXCHANGES)
RANGES = {"1mo": "1d", "6mo": "1d", "1y": "1d", "5y": "1wk", "max": "1mo"}
TENORS = {"month_1": ("1M", "DGS1MO"), "month_3": ("3M", "DGS3MO"), "month_6": ("6M", "DGS6MO"),
          "year_1": ("1Y", "DGS1"), "year_2": ("2Y", "DGS2"), "year_3": ("3Y", "DGS3"),
          "year_5": ("5Y", "DGS5"), "year_7": ("7Y", "DGS7"), "year_10": ("10Y", "DGS10"),
          "year_20": ("20Y", "DGS20"), "year_30": ("30Y", "DGS30")}
CAPS = ["Mega Cap", "Large Cap", "Mid Cap", "Small Cap", "Micro Cap", "Nano Cap"]


def symbol(text):
    s = str(text).strip().upper()
    if not _SYMBOL.match(s):
        raise BadInput(f"Not a valid symbol: {text!r}")
    return s


def symbols(text, limit=30):
    out = list(dict.fromkeys(symbol(s) for s in re.split(r"[,\s]+", text) if s))
    if not out:
        raise BadInput("Give at least one symbol")
    if len(out) > limit:
        raise BadInput(f"At most {limit} symbols")
    return out


def num(v, digits=4):
    """A finite float, or None. JSON has no NaN."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return round(v, digits) if math.isfinite(v) else None


def pct(now, then):
    return num((now / then - 1) * 100, 2) if now and then else None


def before(series, day):
    """Last value on or before a day."""
    past = series[series.index <= pd.Timestamp(day)]
    return float(past.iloc[-1]) if len(past) else None


def _frames(names, **kw):
    """{symbol: daily rows} from Yahoo. Symbols without data are left out."""
    with _yahoo:
        df = yf.download(names, group_by="ticker", progress=False, threads=16, **kw)
    if df is None or df.empty:
        return {}
    out = {}
    for s in names:
        if s in df.columns.get_level_values(0):
            rows = df[s].dropna(subset=["Close"])
            if len(rows):
                out[s] = rows
    return out


# WEI: world indices, through OpenBB
def world_indices():
    from openbb import obb

    start = (date.today() - timedelta(days=400)).isoformat()
    with _yahoo:
        df = obb.yfinance.index.price.historical(symbol=",".join(INDICES), start_date=start).to_df()
    df.index = pd.to_datetime(df.index)
    out = []
    for s, (name, region) in INDICES.items():
        close = df.loc[df["symbol"] == s, "close"].dropna().sort_index()
        if len(close) < 2:
            continue
        last, day = float(close.iloc[-1]), close.index[-1]
        out.append({
            "symbol": s, "name": name, "region": region, "last": num(last, 2),
            "day": pct(last, float(close.iloc[-2])),
            "week": pct(last, before(close, day - timedelta(days=7))),
            "ytd": pct(last, before(close, date(day.year - 1, 12, 31))),
            "year": pct(last, before(close, day - pd.DateOffset(years=1))),
            "date": day.date().isoformat(),
        })
    if not out:
        raise SourceError("No index data came back")
    return out


# GP: candles
def history(s, period):
    if period not in RANGES:
        raise BadInput(f"Range must be one of {', '.join(RANGES)}")
    rows = _frames([s], period=period, interval=RANGES[period], auto_adjust=True).get(s)
    if rows is None:
        raise SourceError(f"No price history for {s}")
    rows = rows.dropna(subset=["Open", "High", "Low"])
    return [{"time": t.date().isoformat(), "open": num(r.Open), "high": num(r.High), "low": num(r.Low),
             "close": num(r.Close), "volume": num(r.Volume, 0) or 0} for t, r in rows.iterrows()]


# W: watchlist quotes, also used by the alerts
def quotes(names):
    out = []
    for s, rows in _frames(names, period="1y", auto_adjust=False).items():
        close = rows["Close"]
        last = float(close.iloc[-1])
        prev = float(close.iloc[-2]) if len(close) > 1 else None
        high, low = float(rows["High"].max()), float(rows["Low"].min())
        out.append({"symbol": s, "price": num(last), "change": num(last - prev) if prev else None,
                    "change_pct": pct(last, prev), "volume": num(rows["Volume"].iloc[-1], 0),
                    "high_52w": num(high), "low_52w": num(low), "from_high_pct": pct(last, high),
                    "date": rows.index[-1].date().isoformat()})
    if not out:
        raise SourceError(f"No quotes for {', '.join(names)}")
    return out


# IMAP: companies by country and sector
_equities = {}


def _companies(country):
    if country not in COUNTRIES:
        raise BadInput(f"Country must be one of {', '.join(COUNTRIES)}")
    if country not in _equities:
        import financedatabase as fd

        df = fd.Equities().select(country=country, exchange=EXCHANGES[country]).reset_index()
        df = df[df["sector"].notna() & df["market_cap"].isin(CAPS)]
        df = df.assign(rank=df["market_cap"].map(CAPS.index)).sort_values(["rank", "symbol"])
        _equities[country] = df.drop_duplicates("name")   # one share class per company
    return _equities[country]


def sectors(country, sample=8):
    df = _companies(country)
    picks = {sec: list(g["symbol"].head(sample)) for sec, g in df.groupby("sector")}
    prices = _frames(sorted({s for p in picks.values() for s in p}), period="5d", auto_adjust=False)
    moves = {s: pct(float(r["Close"].iloc[-1]), float(r["Close"].iloc[-2]))
             for s, r in prices.items() if len(r) > 1}
    out = []
    for sec, names in picks.items():
        got = [moves[s] for s in names if moves.get(s) is not None]
        out.append({"sector": sec, "companies": int((df["sector"] == sec).sum()),
                    "day": num(sum(got) / len(got), 2) if got else None, "sampled": len(got)})
    return sorted(out, key=lambda x: -x["companies"])


def companies(country, sector, limit=100):
    df = _companies(country)
    df = df[df["sector"] == sector]
    if df.empty:
        raise BadInput(f"No sector {sector!r} for {country}")
    rows = df.head(limit)[["symbol", "name", "industry", "exchange", "market_cap"]]
    return {"total": len(df), "rows": rows.astype(object).where(rows.notna(), None).to_dict("records")}


# FA: ratios
_PERCENT = re.compile(r"^(?!price-to|days).*(margin|return on|yield|growth|tax rate|payout|intensity|to[ -]revenue|to sales)", re.I)


def ratios(s):
    from financetoolkit import Toolkit

    logging.getLogger("financetoolkit").setLevel(logging.CRITICAL)
    start = date(date.today().year - 5, 1, 1).isoformat()
    groups = {}
    with _yahoo:
        kit = Toolkit([s], start_date=start, enforce_source="YahooFinance",
                      benchmark_ticker=None, progress_bar=False)
        for group in ("valuation", "profitability", "liquidity", "solvency", "efficiency"):
            try:
                df = getattr(kit.ratios, f"collect_{group}_ratios")()
            except Exception as e:  # one group can fail, for example inventory ratios for a bank
                logging.getLogger("qm").warning("%s ratios for %s: %s", group, s, e)
                continue
            if isinstance(df.index, pd.MultiIndex):
                df = df.droplevel(0)
            df = df.loc[:, df.notna().mean() > 0.2]   # drop years with hardly any figures
            rows = [{"name": str(name), "percent": bool(_PERCENT.search(str(name))),
                     "values": [num(v) for v in row]} for name, row in zip(df.index, df.to_numpy())]
            rows = [r for r in rows if any(v is not None for v in r["values"])]
            if rows:
                groups[group] = {"periods": [str(c) for c in df.columns], "rows": rows}
    if not groups:
        raise SourceError(f"No financial statements for {s}. Funds, indices and currencies have none.")
    return groups


# GC: US Treasury yield curve
def _treasury():
    start = date.today() - timedelta(days=760)
    key = os.getenv("FRED_API_KEY")
    if key:
        from fredapi import Fred

        fred = Fred(api_key=key)
        return pd.DataFrame({c: fred.get_series(code, observation_start=start)
                             for c, (_, code) in TENORS.items()}), "FRED (fredapi)"
    from openbb import obb

    df = obb.federal_reserve.treasury_rates(start_date=start.isoformat()).to_df() * 100
    return df, "Federal Reserve (OpenBB)"


def curve():
    df, source = _treasury()
    df.index = pd.to_datetime(df.index)
    df = df[[c for c in TENORS if c in df.columns]].dropna(how="all").sort_index()
    if df.empty:
        raise SourceError("No Treasury rates came back")
    last = df.index[-1]
    lines = []
    for label, day in (("Latest", last), ("1 month ago", last - pd.DateOffset(months=1)),
                       ("1 year ago", last - pd.DateOffset(years=1))):
        row = df[df.index <= day].tail(1)
        if len(row):
            lines.append({"label": label, "date": row.index[0].date().isoformat(),
                          "values": [num(v, 3) for v in row.iloc[0]]})
    spread = (df["year_10"] - df["year_2"]).dropna()
    return {"tenors": [TENORS[c][0] for c in df.columns], "lines": lines, "source": source,
            "spread": [{"time": t.date().isoformat(), "value": num(v, 3)} for t, v in spread.items()]}


# TOP: headlines with FinBERT sentiment
_finbert = None
_finbert_lock = threading.Lock()


def sentiment_ready():
    return all(importlib.util.find_spec(m) for m in ("torch", "transformers"))


def sentiment(titles):
    """[{label, score}] where score runs from -1 to 1, or None when FinBERT is not installed."""
    global _finbert
    if not titles or not sentiment_ready():
        return None
    with _finbert_lock:
        if _finbert is None:
            from transformers import pipeline

            _finbert = pipeline("text-classification", model="ProsusAI/finbert", top_k=None)
        out = []
        for scores in _finbert(titles, truncation=True):
            p = {x["label"]: x["score"] for x in scores}
            out.append({"label": max(p, key=p.get), "score": round(p["positive"] - p["negative"], 2)})
        return out


def news(s):
    with _yahoo:
        raw = yf.Ticker(s).get_news(count=20)
    items = []
    for x in raw or []:
        c = x.get("content") or {}
        url = (c.get("canonicalUrl") or c.get("clickThroughUrl") or {}).get("url") or ""
        if c.get("title") and url.startswith(("https://", "http://")):
            items.append({"title": c["title"], "url": url, "time": c.get("pubDate"),
                          "publisher": (c.get("provider") or {}).get("displayName")})
    if not items:
        raise SourceError(f"No headlines for {s}")
    note = None
    try:
        scores = sentiment([i["title"] for i in items])
        if scores is None:
            note = 'Sentiment is off. Install it with: pip install -e ".[sentiment]"'
    except Exception as e:
        scores, note = None, f"Sentiment failed: {str(e)[:150]}"
    for i, item in enumerate(items):
        item["sentiment"] = scores[i] if scores else None
    return {"items": items, "note": note}


# CF: SEC filings, insider trades and 13F holdings
def filings(s):
    identity = os.getenv("SEC_IDENTITY")
    if not identity:
        raise SourceError('Set SEC_IDENTITY="Your Name you@example.com" in .env. The SEC requires it.')
    import edgar

    edgar.set_identity(identity)
    try:
        company = edgar.Company(s)
    except Exception as e:
        if "NotFound" in type(e).__name__:
            raise SourceError(f"{s} does not file with the SEC. Try a US-listed symbol.") from e
        raise
    recent = company.get_filings(form=["10-K", "10-Q", "8-K", "20-F", "6-K", "DEF 14A"])
    listed = [{"form": f.form, "date": str(f.filing_date), "url": f.homepage_url}
              for f in (recent.head(20) if recent else [])]
    trades = []
    form4 = company.get_filings(form="4")
    for f in (form4.head(12) if form4 else []):
        try:
            df = f.obj().to_dataframe()
        except Exception as e:
            logging.getLogger("qm").warning("Form 4 %s: %s", f.accession_no, e)
            continue
        for r in df.to_dict("records"):
            when = r.get("Date")
            trades.append({"insider": r.get("Insider"), "position": r.get("Position"), "code": r.get("Code"),
                           "what": r.get("Description") or r.get("Transaction Type"),
                           "shares": num(r.get("Shares"), 0), "price": num(r.get("Price"), 2),
                           "value": num(r.get("Value"), 0),
                           "date": pd.Timestamp(when).date().isoformat() if pd.notna(when) else None,
                           "url": f.homepage_url})
    return {"name": company.name, "filings": listed, "insiders": trades, "holdings": _holdings(company)}


def _holdings(company, top=20):
    reports = company.get_filings(form="13F-HR", amendments=False)
    if not reports:
        return None
    f = reports[0]
    table = f.obj().infotable
    if table is None or not len(table):
        return None
    options = table["PutCall"].fillna("").astype(str).str.strip()
    by = table[options == ""].groupby("Issuer").agg(
        value=("Value", "sum"), shares=("SharesPrnAmount", "sum"), ticker=("Ticker", "first"))
    total = by["value"].sum()
    rows = [{"issuer": i, "ticker": r.ticker if isinstance(r.ticker, str) else None, "value": num(r.value, 0),
             "shares": num(r.shares, 0), "weight": num(r.value / total * 100, 2)}
            for i, r in by.sort_values("value", ascending=False).head(top).iterrows()]
    return {"filed": str(f.filing_date), "count": len(by), "total": num(total, 0), "rows": rows}


# CORR: correlation of daily returns
def correlation(names, days):
    if len(names) < 2:
        raise BadInput("Give at least two symbols")
    if not 30 <= days <= 1500:
        raise BadInput("Days must be between 30 and 1500")
    start = (date.today() - timedelta(days=days)).isoformat()
    frames = _frames(names, start=start, auto_adjust=True)
    found = [s for s in names if s in frames]
    if len(found) < 2:
        raise SourceError("Fewer than two of those symbols have price history")
    # Only days on which every symbol traded, so all pairs use the same dates.
    prices = pd.DataFrame({s: frames[s]["Close"] for s in found}).dropna()
    returns = prices.pct_change().dropna()
    if len(returns) < 20:
        raise SourceError("Fewer than 20 shared trading days: too few to compare")
    m = returns.corr()
    pairs = [{"a": a, "b": b, "value": num(m.loc[a, b], 2)}
             for i, a in enumerate(found) for b in found[i + 1:]]
    return {"symbols": found, "missing": [s for s in names if s not in found],
            "matrix": [[num(v, 2) for v in row] for row in m.to_numpy()],
            "pairs": sorted((p for p in pairs if p["value"] is not None), key=lambda p: -p["value"]),
            "observations": len(returns), "from": returns.index[0].date().isoformat(),
            "to": returns.index[-1].date().isoformat()}


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")
