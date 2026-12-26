# The power of quant_monster

The [README](README.md) gets the terminal running. This guide is about getting the most out of it: what each screen can tell you, how to combine them, how to script the data, and how to add screens of your own.

> For research only. Nothing here is investment advice. Prices can be delayed or wrong, and the program places no trades.

## Contents

1. [What you have](#1-what-you-have)
2. [The command line](#2-the-command-line)
3. [The ten screens](#3-the-ten-screens)
4. [Workflows](#4-workflows)
5. [Alerts](#5-alerts)
6. [Settings](#6-settings)
7. [The JSON API](#7-the-json-api)
8. [Scripting in Python](#8-scripting-in-python)
9. [How it works inside](#9-how-it-works-inside)
10. [Add your own screen](#10-add-your-own-screen)
11. [Privacy and safety](#11-privacy-and-safety)
12. [Troubleshooting](#12-troubleshooting)
13. [Limits](#13-limits)
14. [Ideas for what to build next](#14-ideas-for-what-to-build-next)

## 1. What you have

Ten screens in two side-by-side panels, driven from one command line:

| Question | Screen |
|---|---|
| What are world markets doing? | `WEI` |
| Which sectors are moving? | `IMAP` |
| How are my symbols doing? | `W` |
| What has the price done? | `GP` |
| Is the business healthy? | `FA` |
| What is in the news? | `TOP` |
| What was filed, and are insiders trading? | `CF` |
| Do my holdings move together? | `CORR` |
| What do US interest rates look like? | `GC` |
| Can it tell me when a price is reached? | `ALRT` |

Everything on screen also comes from a local JSON API, so anything you can see, you can script.

No account or API key is needed for eight of the screens. `CF` needs a name and email address for the SEC. `ALRT` works in the browser as it is, and needs an ntfy topic to reach your phone.

## 2. The command line

Press `/` to jump to the command line, type, and press Enter. The result opens in the highlighted panel. Click a panel, or move to it with `Tab`, to highlight it.

| You type | What happens |
|---|---|
| `AAPL GP` | Apple's price chart |
| `GP AAPL` | The same. Order does not matter. |
| `aapl gp` | The same. Neither does case. |
| `MSFT` | Keeps the current screen if it is about one symbol, such as `FA`. Otherwise opens the chart. |
| `FA` | Ratios for the symbol the panel already holds |
| `W AAPL, MSFT NVDA` | A watchlist. Spaces and commas both work. |
| `W` | The panel's last list |
| `W GP` | The chart of Wayfair, whose ticker is `W`. When two words are screen names, the last one is the screen. |

Typing only a symbol is the quickest way through several companies: open `AAPL FA`, then type `MSFT`, then `NVDA`, and stay on ratios throughout.

**Panels remember.** Each panel keeps its screen, symbol, list, chart range and country in your browser, so they are still there after a reload. A different browser starts fresh. `W` and `CORR` share one list within a panel, so you can switch from prices to correlation without retyping it.

**Clicks open in the other panel.** Click an index in `WEI`, a row in `W`, a company in `IMAP` or a holding in `CF`, and its chart opens beside the list you clicked.

### Symbols

Symbols follow Yahoo Finance.

| Market | Form | Example |
|---|---|---|
| United States | plain | `AAPL` |
| US share classes | hyphen | `BRK-B` |
| Germany (Xetra) | `.DE` | `SAP.DE` |
| India, NSE | `.NS` | `RELIANCE.NS` |
| India, BSE | `.BO` | `RELIANCE.BO` |
| United Kingdom | `.L` | `HSBA.L` |
| France | `.PA` | `MC.PA` |
| Netherlands | `.AS` | `ASML.AS` |
| Switzerland | `.SW` | `NESN.SW` |
| Japan | `.T` | `7203.T` |
| Canada | `.TO` | `SHOP.TO` |
| Australia | `.AX` | `BHP.AX` |
| Index | `^` | `^GSPC` |
| Crypto | pair | `BTC-USD` |
| Currency | `=X` | `EURUSD=X` |
| Futures | `=F` | `GC=F` |

A symbol can be up to 15 characters long.

## 3. The ten screens

### `WEI`: world indices

Sixteen indices, grouped into the Americas, Europe and Asia-Pacific, with the move over one day, one week, the year to date and one year.

- **Check the date column.** Markets close at different times and have different holidays, so "1 day" can mean different days in different rows.
- **Compare the columns.** A bad day in a strong year is a different story from a bad day in a weak one.
- Moves are in each index's own currency.

### `IMAP`: sectors

Sector tiles for ten countries: the United States, Germany, the United Kingdom, France, the Netherlands, Switzerland, India, Japan, Canada and Australia. Colour gets stronger up to a 2% move. Choose a tile to list up to 100 of its companies, largest size group first.

- **It is a sample.** Each move is a simple average of up to eight companies from the largest size groups. It is not weighted by size and will differ from an official sector index.
- Use it to find names you did not already know, then click through to their charts.

### `W`: watchlist

Up to 30 symbols, refreshed every 30 seconds while the browser tab is visible. It starts sorted by the day's move. The table runs on Perspective, so you can sort it by other columns.

- **"From high %"** is the distance below the 52-week high. Sorting by it shows which names are near their highs and which have fallen furthest.
- Mix asset types freely: `W AAPL SAP.DE BTC-USD GC=F EURUSD=X`.
- Symbols without data are named at the bottom of the panel.

### `GP`: price chart

Candles with volume. Hollow candles closed above their open, filled ones below. Move the pointer over the chart to read a single bar.

| Range | Each candle covers |
|---|---|
| 1M, 6M, 1Y | One day |
| 5Y | One week |
| Max | One month |

Prices are adjusted for splits and dividends. That makes long-term returns comparable, but older prices will not match what was quoted at the time. `W` shows unadjusted prices, so its 52-week high can differ from the chart's.

### `FA`: ratios

About 120 ratios over up to five or so years, in five groups. The exact number depends on what the company reports.

| Group | Answers | Start with |
|---|---|---|
| Valuation | Is it expensive? | Price-to-Earnings, Earnings Yield, Price-to-Free-Cash-Flow |
| Profitability | Does it earn well? | Gross Margin, Operating Margin, Return on Invested Capital |
| Liquidity | Can it pay its bills this year? | Current Ratio, Quick Ratio |
| Solvency | Can it carry its debt? | Net-Debt to EBITDA, Debt-to-Equity |
| Efficiency | Does it use its assets well? | Cash Conversion Cycle, Asset Turnover |

- **Read across, not only down.** Several years of direction usually say more than one figure.
- **Compare like with like.** Open two competitors side by side. A bank and a software company have little in common here.
- **Income Quality Ratio** compares cash generated with profit reported. Profit that keeps outrunning cash deserves a closer look.
- Funds, indices, currencies and crypto have no financial statements, so they have no ratios. Banks lack some groups.

### `TOP`: headlines

Up to 20 recent headlines from Yahoo Finance, linked to the articles.

With the optional sentiment package, FinBERT marks each one positive, neutral or negative. It runs on your own computer:

```bash
pip install -e ".[sentiment]"
```

It reads only the headline and misjudges some. Treat the counts as a way to sort your reading, not as a signal.

### `CF`: SEC filings

Three views of one company. Needs [`SEC_IDENTITY`](#6-settings).

1. **Latest reports.** Up to 20 of the main forms:

   | Form | What it is |
   |---|---|
   | 10-K | Annual report |
   | 10-Q | Quarterly report |
   | 8-K | Notice of a significant event |
   | DEF 14A | Proxy statement, including executive pay |
   | 20-F, 6-K | Annual and interim reports from foreign companies |

2. **Insider transactions,** from the 12 latest Form 4 filings. Purchases on the market are green, sales are red, and everything else, such as share awards and tax withholding, is grey.
3. **Largest holdings,** for investment managers that file a 13F. Try `BRK-B CF` for Berkshire Hathaway.

- **Insiders sell for many reasons,** including tax and scheduled plans. Purchases with their own money are usually the more interesting ones.
- **13F reports are old news.** They can be filed up to 45 days after the quarter ends. They leave out short positions, and this screen leaves out options too.
- Only companies that file with the SEC appear.

### `CORR`: correlation

How closely the daily returns of 2 to 15 symbols have moved together, over 3 months, 1 year or 3 years.

| Value | Meaning |
|---|---|
| 0.80 to 1.00 | Close to the same bet. The screen points these pairs out. |
| 0.30 to 0.80 | Related |
| −0.30 to 0.30 | Little relationship |
| Below −0.30 | Tend to move in opposite directions |

- **Ten holdings can be two bets.** If most pairs are above 0.80, you are less diversified than the number of names suggests.
- **Compare 3M with 3Y.** A pair whose correlation has jumped is behaving differently from before.
- **Correlations often rise in a sell-off,** which is when diversification matters most.
- Only days on which every symbol traded are counted. Markets in different time zones close hours apart, which makes them look less related than they are.

### `GC`: US yield curve

Treasury yields from one month to 30 years: now, a month ago and a year ago. Below it, about two years of the gap between the 10-year and 2-year yields.

- **Upward slope:** longer loans pay more. This is the usual shape.
- **Inverted, below zero:** short rates are above long ones. Inversions have come before many US recessions, but with long and uneven delays.
- **Compare the three lines.** Movement at the short end mostly reflects expectations for central bank policy. The long end reflects growth and inflation expectations more.

### `ALRT`: price alerts

See [Alerts](#5-alerts).

## 4. Workflows

### Five-minute morning check

1. Left panel: `WEI`. Note which regions moved.
2. Click the index that stands out to see its chart on the right.
3. Left panel: `IMAP`. Was the move broad, or one sector?
4. Left panel: `W`. Sort by the day's move and look at the extremes.
5. For anything unusual: symbol, then `TOP`.

### First look at a company

1. `NVDA GP` at 5Y: what has the market thought of it?
2. `NVDA FA`, Profitability: are margins and returns rising or falling?
3. `NVDA FA`, Solvency: could debt become a problem?
4. `NVDA FA`, Valuation: what are you paying for all that?
5. `NVDA CF`: read the latest 10-K and check insider activity.
6. `NVDA TOP`: what is happening right now?
7. Put a competitor in the other panel and repeat steps 2 to 4.

### Diversification check

1. `CORR` with everything you hold, up to 15 symbols.
2. Look at the pairs it names at 0.80 or more.
3. Switch between 3M, 1Y and 3Y. Are the same pairs always close?
4. Add a candidate, for example `GLD` or `TLT`, and see how it relates to the rest.

### Follow a big investor

1. `BRK-B CF` for the largest holdings and their weights.
2. Click one to chart it in the other panel.
3. Type its symbol with `FA` to see what they might have seen in it.
4. Keep the delay in mind: they may have sold since.

### Find something new

1. `IMAP`, and pick a country you rarely look at.
2. Open a sector and go through the companies.
3. Click names to chart them on the right.
4. Put the interesting ones in a `W` list and watch them for a while.

## 5. Alerts

Open `ALRT`, or `AAPL ALRT` to fill in the symbol. Choose "rises to" or "falls to", enter a price, and add it.

**To get alerts on your phone:**

1. Install the [ntfy](https://ntfy.sh) app.
2. Make up a long random topic name. `python3 -c "import secrets; print('qm-' + secrets.token_urlsafe(16))"` prints one.
3. Put `NTFY_TOPIC=your-topic` in `.env` and restart.
4. Follow the same topic in the app.
5. Press "Send a test" in `ALRT`.

**How they behave:**

- Each alert fires **once**, then stays in the list as hit. Add a new one to watch that level again.
- If the price is **already past** the level when you add the alert, it fires at the next check.
- If the phone message fails, it is **retried** at every check until it goes through, with the price that set it off.
- Alerts are saved in `data/alerts.json` and **survive a restart**. The limit is 100.
- They are checked **about once a minute**, against prices that may be delayed. A quick spike between checks can be missed.
- They only work **while the program is running** and the computer is awake.

> **Start the program from the project folder.** The `data` folder is created wherever you start it, so starting from somewhere else gives you an empty alert list. Set `QM_DATA_DIR` to a full path to avoid this.

Do not rely on these alerts in place of a stop order at your broker.

## 6. Settings

All are optional. Create a file called `.env` in the project folder, and restart after changing it.

```bash
SEC_IDENTITY="Your Name you@example.com"
FRED_API_KEY=your_key
NTFY_TOPIC=a-long-random-name
```

| Setting | Default | What it does |
|---|---|---|
| `SEC_IDENTITY` | none | Turns on `CF`. The SEC asks automated users to identify themselves. |
| `FRED_API_KEY` | none | Reads `GC` from FRED instead of the Federal Reserve through OpenBB. |
| `NTFY_TOPIC` | none | Sends alerts to your phone. |
| `NTFY_SERVER` | `https://ntfy.sh` | Your own ntfy server, if you run one. |
| `QM_DATA_DIR` | `data` | Where alerts are saved. |
| `QM_ALERT_INTERVAL` | `60` | Seconds between alert checks. The minimum is 15. |

To use another port: `quant-monster --port 9000`.

**Never commit `.env`.** It holds your keys and your email address.

## 7. The JSON API

While the program runs, every screen's data is available at `http://127.0.0.1:8321/api/`. An interactive reference is at [127.0.0.1:8321/docs](http://127.0.0.1:8321/docs).

| Route | Parameters | Kept for |
|---|---|---|
| `GET /api/status` | | not cached |
| `GET /api/indices` | | 5 minutes |
| `GET /api/history` | `symbol`, `period`: `1mo`, `6mo`, `1y`, `5y`, `max` | 5 minutes |
| `GET /api/quotes` | `symbols`, up to 30 | 25 seconds |
| `GET /api/sectors` | `country` | 15 minutes |
| `GET /api/companies` | `country`, `sector` | 24 hours |
| `GET /api/ratios` | `symbol` | 12 hours |
| `GET /api/curve` | | 1 hour |
| `GET /api/news` | `symbol` | 10 minutes |
| `GET /api/filings` | `symbol` | 30 minutes |
| `GET /api/correlation` | `symbols`, 2 to 15, and `days`, 30 to 1500 | 30 minutes |
| `GET /api/alerts` | | not cached |
| `POST /api/alerts` | JSON: `symbol`, `direction`, `level` | |
| `DELETE /api/alerts/{id}` | | |
| `POST /api/alerts/test` | | |

Data routes answer in the same form:

```json
{
  "data": [],
  "source": "Yahoo Finance (yfinance)",
  "as_of": "2026-12-25T21:29:12+00:00",
  "stale": false
}
```

**Check `stale` in your scripts.** When a source fails, the server returns the last good answer it has with `stale` set to `true`.

Errors look like `{"error": "..."}`. Status 400 means the request was wrong, and 502 means a data source could not answer. A missing or malformed parameter gives FastAPI's standard 422.

### Examples

Prices:

```bash
curl -s "http://127.0.0.1:8321/api/quotes?symbols=AAPL,MSFT"
```

A symbol with special characters, encoded safely:

```bash
curl -sG "http://127.0.0.1:8321/api/history" --data-urlencode "symbol=^GSPC" --data-urlencode "period=1mo"
```

Add an alert:

```bash
curl -s -X POST "http://127.0.0.1:8321/api/alerts" \
  -H "Content-Type: application/json" \
  -d '{"symbol": "AAPL", "direction": "below", "level": 300}'
```

### A morning brief in the terminal

Save as `brief.py` and run it with `python brief.py` while quant_monster is running. It uses only the standard library.

```python
import json
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = "http://127.0.0.1:8321/api/"
WATCH = ["AAPL", "MSFT", "NVDA", "BTC-USD"]


def get(path, **params):
    with urlopen(f"{BASE}{path}?{urlencode(params)}", timeout=120) as r:
        answer = json.load(r)
    if answer["stale"]:
        print(f"(old data for {path}, from {answer['as_of']})")
    return answer["data"]


def show(value):
    return "      –" if value is None else f"{value:+6.2f}%"


print("Indices")
for i in sorted(get("indices"), key=lambda i: i["day"] or 0, reverse=True):
    print(f"  {i['name']:<16}{show(i['day'])}  year to date {show(i['ytd'])}")

print("\nWatchlist")
for q in get("quotes", symbols=",".join(WATCH)):
    print(f"  {q['symbol']:<16}{show(q['change_pct'])}  from 52-week high {show(q['from_high_pct'])}")

spread = get("curve")["spread"][-1]
print(f"\n10-year minus 2-year yield: {spread['value']:+.2f} points on {spread['time']}")
```

## 8. Scripting in Python

You can also use the data functions directly, without the server. Run this with the virtual environment active:

```python
from qm import sources as src

for q in src.quotes(["AAPL", "MSFT", "SAP.DE"]):
    print(q["symbol"], q["price"], q["change_pct"])
```

| Function | Returns |
|---|---|
| `src.world_indices()` | `WEI` |
| `src.history("AAPL", "1y")` | `GP` |
| `src.quotes(["AAPL"])` | `W` |
| `src.sectors("Germany")` | `IMAP` tiles |
| `src.companies("Germany", "Financials")` | `IMAP` companies |
| `src.ratios("AAPL")` | `FA` |
| `src.news("AAPL")` | `TOP` |
| `src.filings("AAPL")` | `CF`. Set `SEC_IDENTITY` in the environment first: only the server reads `.env`. |
| `src.correlation(["AAPL", "GLD"], 365)` | `CORR` |
| `src.curve()` | `GC` |

**These calls skip the cache.** Every one goes to the source, so avoid tight loops or you may be rate-limited. For anything that repeats, use the API.

### Example: worst fall from a high

```python
import pandas as pd

from qm import sources as src

for name in ["AAPL", "MSFT", "GLD"]:
    rows = pd.DataFrame(src.history(name, "5y")).set_index("time")
    fall = (rows["close"] / rows["close"].cummax() - 1) * 100
    print(f"{name:<6} worst fall {fall.min():6.1f}% in the week of {fall.idxmin()}, now {fall.iloc[-1]:6.1f}%")
```

## 9. How it works inside

```
Browser                    Your computer                          Internet
┌──────────────┐   JSON   ┌───────────┐  ┌──────────┐  ┌────────────┐
│ app.js       │ ───────▶ │ server.py │─▶│ cache.py │─▶│ sources.py │──▶ Yahoo, SEC,
│ commands.js  │ ◀─────── │ (FastAPI) │  └──────────┘  └────────────┘    Fed or FRED
└──────────────┘          │           │  ┌───────────┐       │
                          │           │─▶│ alerts.py │───────┴─────────▶ ntfy
                          └───────────┘  └───────────┘
```

| File | Role |
|---|---|
| [qm/\_\_main\_\_.py](qm/__main__.py) | Starts the program |
| [qm/server.py](qm/server.py) | Routes, cache times and the alert loop |
| [qm/sources.py](qm/sources.py) | One function per screen |
| [qm/cache.py](qm/cache.py) | In-memory cache |
| [qm/alerts.py](qm/alerts.py) | Alerts and phone messages |
| [qm/static/commands.js](qm/static/commands.js) | Screen names and the command parser |
| [qm/static/app.js](qm/static/app.js) | Panels and how each screen is drawn |

Design choices worth knowing before you change anything:

- **One request per question.** If several requests want the same thing at once, only the first goes out and the rest wait for its answer.
- **Old data beats no data.** If a refresh fails, the last good answer is shown and marked as old. The cache lives in memory, so a restart empties it.
- **Yahoo calls take turns.** The library that fetches them keeps shared state, so a lock keeps downloads from overlapping. This is why several screens opened at once load one after another.
- **Bad input is not retried.** `BadInput` means the request is wrong. `SourceError` means the source failed. Only the second falls back to old data.
- **Late answers are ignored.** If you change screens while one is loading, the old result does not overwrite the new one.
- **No build step.** Edit a file in `qm/static/` and reload the page. Python changes need a restart.

## 10. Add your own screen

A screen takes four small additions. This example adds `DRAW`, which charts how far a symbol has been below its highest close so far.

**1. Get the data.** Add to `qm/sources.py`:

```python
# DRAW: distance below the highest close so far
def drawdown(s):
    rows = _frames([s], period="5y", auto_adjust=True).get(s)
    if rows is None:
        raise SourceError(f"No price history for {s}")
    fall = (rows["Close"] / rows["Close"].cummax() - 1) * 100
    return {"worst": num(fall.min(), 2), "worst_date": fall.idxmin().date().isoformat(),
            "line": [{"time": t.date().isoformat(), "value": num(v, 2)} for t, v in fall.items()]}
```

**2. Give it a route.** Add to `qm/server.py`, **above** the `app.mount` line at the end. Anything below that line is never reached.

```python
@app.get("/api/drawdown")
def drawdown(symbol: str):
    s = src.symbol(symbol)
    return cache.get(("drawdown", s), 5 * MIN, "Yahoo Finance (yfinance)", lambda: src.drawdown(s))
```

**3. Name the command.** Add to `FUNCTIONS` in `qm/static/commands.js`:

```js
  DRAW: { name: 'Drawdown', symbol: true },
```

Use `symbol: true` for one symbol, `list: true` for several, or neither. The button at the top appears by itself. Avoid names that are also tickers you use.

**4. Draw it.** Add to `SCREENS` in `qm/static/app.js`:

```js
  async DRAW(p, live) {
    const [LWC, r] = await Promise.all([import(CHARTS), api('drawdown', { symbol: p.state.symbol })]);
    if (!live()) return;
    const box = el('div', { class: 'small-chart' });
    p.body.replaceChildren(el('h3', {}, `Worst fall: ${signed(r.data.worst)} on ${r.data.worst_date}`), box);
    const chart = LWC.createChart(box, chartLook());
    p.cleanup = () => chart.remove();
    const s = chart.addSeries(LWC.LineSeries, { color: color('down'), lineWidth: 2, priceLineVisible: false });
    s.setData(r.data.line);
    chart.timeScale().fitContent();
    p.source(r);
  },
```

Restart, reload the page, and type `AAPL DRAW`.

**Rules that keep a screen reliable:**

- Put `if (!live()) return;` after every `await`, so a slow answer cannot draw over a newer screen.
- Set `p.cleanup` if you create a chart or a timer.
- Pass numbers through `num()`. JSON has no NaN.
- Build elements with `el()`, not `innerHTML`, so text from outside cannot run as code.
- Call `p.source(r)`, so the panel shows where the data came from and whether it is old.
- If you call Yahoo without `_frames`, hold the `_yahoo` lock.

### Test it

```bash
pip install -e ".[dev]"
pytest                                # offline and quick
node --test tests/commands.test.mjs   # the command parser
SEC_IDENTITY="Your Name you@example.com" pytest -m live   # calls the real sources
```

For a calculation, replace `_frames` with made-up prices, as the `yahoo` fixture in [tests/test_app.py](tests/test_app.py) does, and check the result against a figure you worked out by hand.

## 11. Privacy and safety

There is no login and no account, and the program itself contains no tracking. Your alerts stay in a file on your computer, and your panel settings stay in your browser. Some things do leave it:

| Goes to | What |
|---|---|
| Yahoo Finance | The symbols you look up |
| SEC | The companies you look up in `CF`, with the name and email address in `SEC_IDENTITY` |
| Federal Reserve or FRED | Requests for Treasury rates, with your key if you use FRED |
| ntfy | The symbol, level and price of each alert that fires |
| jsDelivr | Requests for the chart and table libraries |
| GitHub and Hugging Face | Requests for the company database, and for FinBERT if you install it |

- **Your ntfy topic works like a password.** On ntfy.sh, anyone who knows the name can read your alerts and send messages to it.
- **Do not put the program on the internet.** Anyone who could reach it could use it and change your alerts. It listens only on your own computer and refuses other host names on purpose.

## 12. Troubleshooting

| Problem | Try |
|---|---|
| The first start is slow | Normal. OpenBB sets itself up once. |
| "Address already in use" | It is already running, or another program has the port. Use `--port 9000`. |
| Screens are slow to load | Yahoo calls run one at a time. Let one finish before opening the next. |
| "No quotes for…" or "No price history for…" | Check the symbol on Yahoo Finance, including its ending, such as `.NS`. |
| "source not answering, showing the last good data" | The source is down or limiting you. Wait a few minutes. |
| Every Yahoo screen fails | Yahoo may have changed something. Try `pip install -U "yfinance[repair]<2"`. |
| `CF` asks for `SEC_IDENTITY` | Add it to `.env` in the project folder, then restart. |
| A setting has no effect | Restart. `.env` is read only at the start. |
| "The table engine did not load", or charts fail | The browser could not reach `cdn.jsdelivr.net`. Check your connection and any content blocker. |
| Alerts disappeared | You probably started from another folder. See [Alerts](#5-alerts). |
| No tone in `TOP` | Install the sentiment package, then restart. |

## 13. Limits

- **Not real time.** Prices can be delayed, wrong or missing. Check with your broker before acting.
- **Built on an unofficial source.** Most prices come from Yahoo Finance through a library that can break without notice. Yahoo intends the data for personal use.
- **No intraday charts.** The smallest candle is one day.
- **No trading, portfolio tracking or backtesting.**
- **Company lists have gaps.** `IMAP` depends on a community database, which can be out of date.
- **Licences differ.** `openbb-yfinance`, used for `WEI`, is AGPL-3.0, which has conditions if you share this program or offer it as a service.

## 14. Ideas for what to build next

None of these exist yet. They are roughly in order of effort.

| Idea | What is already there |
|---|---|
| Moving averages on `GP` | The closing prices are already in the browser |
| Several symbols on one chart, starting from 100 | `history` for each symbol |
| CSV download for any table | The JSON behind every screen |
| Percentage alerts, such as "down 5% today" | `change_pct` in the quotes and the alert loop |
| Portfolio with profit and loss | Live quotes, and alerts as a model for saving to a file |
| Side-by-side ratios for several companies | `ratios` for each company |
| Stock screener | Company lists and ratios, though it would need to store results because each lookup is slow |
| Simple backtesting | Daily history, though costs, survivorship and look-ahead bias need real care |

Start with [Add your own screen](#10-add-your-own-screen): most of these follow the same four steps.
