# quant_monster

A market terminal that runs on your own computer, built from the ten free tools in [this post by @pukocharts](https://x.com/pukocharts/status/2136224241586405544). Two panels, a command line and ten screens.

![Watchlist and price chart](docs/screenshot.png)

## Start

You need Python 3.11 or newer. The libraries take up roughly 1 GB.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
cp .env.example .env             # optional settings, see below
quant-monster
```

When it says so, open http://127.0.0.1:8321. The first start takes longer because OpenBB sets itself up.

## Screens

Type a command such as `AAPL GP` and press Enter. It opens in the highlighted panel. Clicking a company or index opens its chart in the other panel.

| Command | Shows | Built on |
|---|---|---|
| `WEI` | World indices: day, week, year to date, year | [OpenBB](https://github.com/OpenBB-finance/OpenBB) |
| `AAPL GP` | Candles and volume | [Lightweight Charts](https://github.com/tradingview/lightweight-charts) |
| `W AAPL MSFT SAP.DE` | Watchlist, refreshed every 30 seconds | [Perspective](https://github.com/perspective-dev/perspective) |
| `IMAP` | Sectors and their companies, for ten countries | [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) |
| `AAPL FA` | About 120 ratios over several years | [FinanceToolkit](https://github.com/JerBouma/FinanceToolkit) |
| `GC` | US Treasury yield curve and the 10-year minus 2-year spread | [fredapi](https://github.com/mortada/fredapi) |
| `AAPL TOP` | Headlines, with their tone | [FinBERT](https://github.com/ProsusAI/finBERT) |
| `AAPL CF` | SEC reports and insider trades, plus 13F holdings (try `BRK-B CF`) | [edgartools](https://github.com/dgunning/edgartools) |
| `CORR AAPL MSFT GLD` | Correlation of daily returns | [yfinance](https://github.com/ranaroussi/yfinance) |
| `ALRT` | Price alerts on your phone | [ntfy](https://github.com/binwiederhier/ntfy) |

Symbols follow Yahoo Finance: `SAP.DE` for Xetra, `RELIANCE.NS` for NSE, `BTC-USD`, `^GDAXI`.

## Optional settings

Put these in `.env` and restart.

| Setting | Needed for |
|---|---|
| `SEC_IDENTITY` | `CF`. The SEC requires a name and email address with each request. |
| `FRED_API_KEY` | Reading `GC` from FRED. Without it, the same Treasury rates come from the Federal Reserve through OpenBB. |
| `NTFY_TOPIC` | Phone alerts. Install the ntfy app and follow the same topic. Topics on ntfy.sh are readable by anyone who knows the name, so use a long random one. |

For the tone of headlines, install FinBERT. It runs on your computer and downloads about 440 MB the first time, on top of PyTorch:

```bash
pip install -e ".[sentiment]"
```

## Know the limits

- **Prices can be delayed or wrong.** Most of them come from Yahoo Finance through an unofficial library that can break or be rate-limited. Yahoo intends that data for personal use.
- **Sector moves are a sample.** Each is a simple average of up to eight of the larger companies, not an index.
- **Alerts only work while the program runs.** They are checked once a minute, so a quick spike can be missed.
- **FinBERT reads headlines only** and misjudges some of them.
- **It is not Bloomberg.** There are no licensed real-time feeds, dealer bond quotes or chat.
- **It places no trades**, and nothing here is investment advice.

The server only listens on your own computer and has no login. Do not put it on the internet as it is.

## Work on it

```bash
pip install -e ".[dev]"
pytest                               # offline
SEC_IDENTITY="Your Name you@example.com" pytest -m live    # calls the real sources
node --test tests/commands.test.mjs
```

| File | Holds |
|---|---|
| `qm/sources.py` | One function per screen. Add a data source here. |
| `qm/server.py` | The JSON routes |
| `qm/cache.py` | Caching, and falling back to the last good data |
| `qm/alerts.py` | Alerts and phone messages |
| `qm/static/` | The page. No build step. The chart and table libraries load from jsDelivr. |

Each tool has its own licence. Note that `openbb-yfinance`, used for `WEI`, is AGPL-3.0, which has conditions if you share this program or run it as a service for others.
