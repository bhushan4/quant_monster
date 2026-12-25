import { FUNCTIONS, parseCommand } from './commands.js';

const CDN = 'https://cdn.jsdelivr.net/npm/';
const CHARTS = `${CDN}lightweight-charts@5.4.0/dist/lightweight-charts.standalone.production.mjs`;
const PSP = '5.13.1';
const css = getComputedStyle(document.documentElement);
const color = (name) => css.getPropertyValue(`--${name}`).trim();

// ---- helpers
function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') node.className = v;
    else if (k === 'style') node.style.cssText = v;
    else if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? '' : v);
  }
  node.append(...kids.flat().filter((k) => k != null).map((k) => (k instanceof Node ? k : String(k))));
  return node;
}
const fmt = (v, d = 2) => (v == null ? '–' : v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
const short = (v) => (v == null ? '–' : v.toLocaleString('en-US', { notation: 'compact', maximumFractionDigits: 1 }));
const signed = (v, unit = '%') => (v == null ? '–' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${fmt(Math.abs(v))}${unit}`);
const move = (v) => el('td', { class: `n ${v > 0 ? 'up' : v < 0 ? 'down' : ''}` }, signed(v));
const ext = (url, text) => el('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, text);
function table(heads, rows) {
  return el('div', { class: 'scroll' }, el('table', {},
    el('thead', {}, el('tr', {}, heads.map((h) => el('th', { class: h.startsWith('#') ? 'n' : null }, h.replace('#', ''))))),
    el('tbody', {}, rows)));
}
async function api(path, params, options) {
  const query = params ? `?${new URLSearchParams(params)}` : '';
  const r = await fetch(`/api/${path}${query}`, options);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.error || `The server answered ${r.status}`);
  return body;
}
const store = {
  get(key, fallback) { try { return JSON.parse(localStorage.getItem(`qm.${key}`)) ?? fallback; } catch { return fallback; } },
  set(key, value) { try { localStorage.setItem(`qm.${key}`, JSON.stringify(value)); } catch { /* private mode */ } },
};
const mix = (a, b, t) => `color-mix(in oklab, ${a} ${Math.round((1 - t) * 100)}%, ${b})`;

// ---- a panel holds one screen
class Panel {
  constructor(id, start) {
    this.id = id;
    this.state = { list: ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'AMZN', 'SAP'], symbol: 'AAPL', period: '1y', days: 365,
      country: 'United States', group: 'valuation', ...start, ...store.get(`panel${id}`, {}) };
    this.title = el('h2');
    this.tools = el('div', { style: 'display:flex;flex-wrap:wrap;gap:6px 10px' });
    this.bar = el('div', { class: 'bar' }, this.title, this.tools);
    this.body = el('div', { class: 'body' });
    this.foot = el('div', { class: 'foot' });
    this.root = el('section', { class: 'panel', tabindex: 0, 'aria-label': `Panel ${id + 1}` }, this.bar, this.body, this.foot);
    this.root.addEventListener('pointerdown', () => activate(this));
    this.root.addEventListener('focusin', () => activate(this));
  }

  set(change) {
    Object.assign(this.state, change);
    store.set(`panel${this.id}`, this.state);
    this.open();
  }

  async open() {
    const run = (this.run = {});   // an older load that finishes late must not draw over this one
    this.cleanup?.();
    this.cleanup = null;
    const { fn, symbol } = this.state;
    const f = FUNCTIONS[fn];
    this.title.textContent = f.symbol && fn !== 'ALRT' ? `${symbol} · ${f.name}` : f.name;
    this.tools.replaceChildren();
    this.foot.replaceChildren();
    this.body.className = 'body';
    this.body.replaceChildren(el('p', { class: 'msg', role: 'status' }, SLOW[fn] || 'Loading…'));
    if (active === this) paintNav();
    try {
      await SCREENS[fn](this, () => this.run === run);
    } catch (e) {
      if (this.run !== run) return;
      this.body.className = 'body';
      this.body.replaceChildren(el('p', { class: 'msg bad', role: 'alert' }, e.message),
        el('button', { class: 'act', onclick: () => this.open() }, 'Try again'));
    }
  }

  source(r) {
    const time = new Date(r.as_of).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    this.foot.replaceChildren(`${r.source}, loaded ${time}`,
      ...(r.stale ? [el('span', { class: 'stale' }, ' · source not answering, showing the last good data')] : []));
  }

  pick(options, current, choose) {
    return el('div', { class: 'pick' }, options.map(([value, label]) =>
      el('button', { 'aria-pressed': String(value === current), onclick: () => choose(value) }, label)));
  }

  // Open a chart in the other panel, so the list you clicked stays in view.
  goto(symbol) { panels[1 - this.id].set({ symbol, fn: 'GP' }); }
  listBox() {
    const input = el('input', { class: 'field', value: this.state.list.join(' '), 'aria-label': 'Symbols', size: 26, spellcheck: 'false' });
    return el('form', { onsubmit: (e) => {
      e.preventDefault();
      const list = parseSymbols(input.value);
      if (list.length) this.set({ list });
    } }, input);
  }
}
const parseSymbols = (t) => [...new Set(t.toUpperCase().split(/[\s,]+/).filter(Boolean))];
const SLOW = {
  FA: 'Loading statements and working out the ratios…',
  TOP: 'Loading. The first run with sentiment downloads FinBERT, about 440 MB.',
  CF: 'Reading filings from the SEC…',
  IMAP: 'Loading companies and prices…',
};

// ---- screens
const SCREENS = {
  async WEI(p, live) {
    const r = await api('indices');
    if (!live()) return;
    const rows = [];
    for (const region of [...new Set(r.data.map((d) => d.region))]) {
      rows.push(el('tr', { class: 'group' }, el('th', { colspan: 7 }, region)));
      for (const d of r.data.filter((x) => x.region === region)) {
        rows.push(el('tr', {}, el('td', {}, el('button', { class: 'link', onclick: () => p.goto(d.symbol) }, d.name)),
          el('td', { class: 'n' }, fmt(d.last)), move(d.day), move(d.week), move(d.ytd), move(d.year),
          el('td', { class: 'n dim' }, d.date.slice(5))));
      }
    }
    p.body.replaceChildren(table(['Index', '#Last', '#1 day', '#1 week', '#YTD', '#1 year', '#Date'], rows));
    p.source(r);
  },

  async GP(p, live) {
    const { symbol, period } = p.state;
    p.tools.append(p.pick([['1mo', '1M'], ['6mo', '6M'], ['1y', '1Y'], ['5y', '5Y'], ['max', 'Max']], period, (v) => p.set({ period: v })));
    const [LWC, r] = await Promise.all([import(CHARTS), api('history', { symbol, period })]);
    if (!live()) return;
    const box = el('div', { class: 'fill' });
    const tip = el('div', { class: 'tip', style: 'left:12px;top:10px' });
    p.body.className = 'body flush';
    p.body.replaceChildren(box, tip);
    const chart = LWC.createChart(box, chartLook());
    p.cleanup = () => chart.remove();
    const candles = chart.addSeries(LWC.CandlestickSeries, {
      upColor: color('surface'), borderUpColor: color('up'), wickUpColor: color('up'),   // hollow = up, so colour is not the only cue
      downColor: color('down'), borderDownColor: color('down'), wickDownColor: color('down'),
    });
    candles.setData(r.data);
    const volume = chart.addSeries(LWC.HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: '', color: color('axis'), lastValueVisible: false, priceLineVisible: false });
    volume.priceScale().applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });
    candles.priceScale().applyOptions({ scaleMargins: { top: 0.12, bottom: 0.2 } });
    volume.setData(r.data.map((d) => ({ time: d.time, value: d.volume })));
    chart.timeScale().fitContent();
    const byDay = new Map(r.data.map((d, i) => [d.time, i]));
    const show = (i) => {
      const d = r.data[i], prev = r.data[i - 1];
      const ch = prev ? (d.close / prev.close - 1) * 100 : null;
      tip.replaceChildren(`${d.time}  O ${fmt(d.open)}  H ${fmt(d.high)}  L ${fmt(d.low)}  C ${fmt(d.close)}  `,
        el('span', { class: ch > 0 ? 'up' : ch < 0 ? 'down' : '' }, signed(ch)), `  Vol ${short(d.volume)}`);
    };
    show(r.data.length - 1);
    chart.subscribeCrosshairMove((e) => show(byDay.get(e.time) ?? r.data.length - 1));
    p.source(r);
    p.foot.append(' · adjusted for splits and dividends');
  },

  async W(p, live) {
    const { list } = p.state;
    p.tools.append(p.listBox());
    const [r, psp] = await Promise.all([api('quotes', { symbols: list }), perspective()]);
    if (!live()) return;
    const viewer = el('perspective-viewer', { theme: 'Pro Dark' });
    p.body.className = 'body flush';
    p.body.replaceChildren(viewer);
    const COLS = { symbol: ['Symbol', 'string'], price: ['Price', 'float'], change: ['Change', 'float'], change_pct: ['Day %', 'float'],
      volume: ['Volume', 'float'], from_high_pct: ['From high %', 'float'], high_52w: ['52w high', 'float'], low_52w: ['52w low', 'float'], date: ['Date', 'date'] };
    const label = (rows) => rows.map((row) => Object.fromEntries(Object.entries(COLS).map(([k, [name]]) => [name, row[k]])));
    const name = `watch_${p.id}_${Date.now()}`;
    const data = await psp.table(Object.fromEntries(Object.values(COLS)), { index: 'Symbol', name });
    await data.update(label(r.data));
    await viewer.load(psp);
    const bySign = { fg_mode: 'color', fg_color: `linear-gradient(to right, ${color('down')} 0%, ${color('up')} 100%)` };
    const plain = { fg_mode: 'disabled' };
    await viewer.restore({ table: name, plugin: 'Datagrid', theme: 'Pro Dark', settings: false, title: 'Watchlist',
      columns: Object.values(COLS).map(([n]) => n), sort: [['Day %', 'desc']],
      columns_config: { Change: bySign, 'Day %': bySign, 'From high %': bySign,
        Price: plain, Volume: { ...plain, number_format: { maximumFractionDigits: 0, minimumFractionDigits: 0 } }, '52w high': plain, '52w low': plain } });
    viewer.addEventListener('perspective-click', (e) => { const s = e.detail?.row?.Symbol; if (s) p.goto(s); });
    const missing = list.filter((s) => !r.data.some((d) => d.symbol === s));
    const paint = (answer) => {
      p.source(answer);
      p.foot.append(' · refreshes every 30 seconds');
      if (missing.length) p.foot.append(` · no data for ${missing.join(', ')}`);
    };
    paint(r);
    const timer = setInterval(async () => {
      if (document.hidden) return;
      try {
        const next = await api('quotes', { symbols: list });
        if (!live()) return;
        await data.update(label(next.data));
        paint(next);
      } catch (e) { if (live()) p.foot.textContent = `Refresh failed: ${e.message}`; }
    }, 30000);
    p.cleanup = () => { clearInterval(timer); viewer.delete().then(() => data.delete()).catch(() => {}); };
  },

  async IMAP(p, live) {
    const { country } = p.state;
    const { countries } = await status;
    if (!live()) return;
    p.tools.append(el('select', { class: 'field', 'aria-label': 'Country', onchange: (e) => p.set({ country: e.target.value }) },
      countries.map((c) => el('option', { selected: c === country }, c))));
    const r = await api('sectors', { country });
    if (!live()) return;
    const detail = el('div');
    const tiles = r.data.map((d) => {
      const t = Math.min(Math.abs(d.day ?? 0) / 2, 1);   // full colour at 2%
      const fill = mix('#383838', d.day >= 0 ? '#187a26' : '#b33435', t);
      const b = el('button', { class: 'tile', style: `background:${fill}`, 'aria-pressed': 'false', title: `Average of ${d.sampled} companies` },
        el('span', {}, d.sector), el('span', {}, el('b', {}, signed(d.day)), el('br'), el('small', {}, `${d.companies.toLocaleString('en-US')} companies`)));
      b.addEventListener('click', async () => {
        tiles.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
        detail.replaceChildren(el('p', { class: 'msg' }, 'Loading…'));
        try {
          const c = (await api('companies', { country, sector: d.sector })).data;
          if (!live() || b.getAttribute('aria-pressed') !== 'true') return;
          detail.replaceChildren(el('h3', {}, c.total > c.rows.length ? `${d.sector}: the first ${c.rows.length} of ${c.total}` : d.sector),
            table(['Symbol', 'Company', 'Industry', 'Exchange', 'Size'], c.rows.map((x) => el('tr', {},
              el('td', {}, el('button', { class: 'link', onclick: () => p.goto(x.symbol) }, x.symbol)),
              el('td', {}, x.name), el('td', { class: 'dim' }, x.industry), el('td', { class: 'dim' }, x.exchange), el('td', { class: 'dim' }, x.market_cap)))));
        } catch (e) { detail.replaceChildren(el('p', { class: 'msg bad' }, e.message)); }
      });
      return b;
    });
    p.body.replaceChildren(el('p', { class: 'note' }, 'One-day move: a simple average of up to eight of the largest companies in each sector, not an official sector index. Choose a sector to list its companies.'),
      el('div', { class: 'tiles' }, tiles), detail);
    p.source(r);
  },

  async FA(p, live) {
    const { symbol } = p.state;
    const r = await api('ratios', { symbol });
    if (!live()) return;
    const groups = Object.keys(r.data);
    const group = groups.includes(p.state.group) ? p.state.group : groups[0];
    p.tools.append(p.pick(groups.map((g) => [g, g[0].toUpperCase() + g.slice(1)]), group, (v) => p.set({ group: v })));
    const g = r.data[group];
    const show = (row, v) => (v == null ? '–' : row.percent ? `${fmt(v * 100, 1)}%` : Math.abs(v) >= 1e5 ? short(v) : fmt(v));
    p.body.replaceChildren(table(['Ratio', ...g.periods.map((x) => `#${x}`)], g.rows.map((row) =>
      el('tr', {}, el('td', {}, row.name), row.values.map((v) => el('td', { class: 'n' }, show(row, v)))))));
    p.source(r);
  },

  async GC(p, live) {
    const [LWC, r] = await Promise.all([import(CHARTS), api('curve')]);
    if (!live()) return;
    const { tenors, lines, spread } = r.data;
    const now = spread.at(-1);
    const box = el('div', { class: 'small-chart' });
    p.body.replaceChildren(el('h3', {}, 'US Treasury yields, %'), curvePlot(tenors, lines),
      el('h3', {}, `10-year minus 2-year: ${signed(now.value, ' points')} on ${now.time}`),
      el('p', { class: 'note' }, now.value < 0 ? 'Below zero: the curve is inverted between 2 and 10 years.' : 'Above zero: 10-year money pays more than 2-year money.'),
      box, el('h3', {}, 'Table'),
      table(['Date', ...tenors.map((t) => `#${t}`)], lines.map((l) => el('tr', {}, el('td', { style: 'white-space:nowrap' }, l.date), l.values.map((v) => el('td', { class: 'n' }, fmt(v)))))));
    const chart = LWC.createChart(box, chartLook());
    p.cleanup = () => chart.remove();
    const s = chart.addSeries(LWC.LineSeries, { color: color('s1'), lineWidth: 2, priceLineVisible: false });
    s.setData(spread);
    s.createPriceLine({ price: 0, color: color('ink-2'), lineWidth: 1, lineStyle: 0, axisLabelVisible: false });
    chart.timeScale().fitContent();
    p.source(r);
  },

  async TOP(p, live) {
    const r = await api('news', { symbol: p.state.symbol });
    if (!live()) return;
    const mark = { positive: ['▲ Positive', 'up'], negative: ['▼ Negative', 'down'], neutral: ['● Neutral', 'dim'] };
    const scored = r.data.items.filter((i) => i.sentiment);
    const count = (l) => scored.filter((i) => i.sentiment.label === l).length;
    p.body.replaceChildren(
      ...(r.data.note ? [el('p', { class: 'note' }, r.data.note)] : []),
      ...(scored.length ? [el('p', { class: 'note' }, `${count('positive')} positive, ${count('neutral')} neutral, ${count('negative')} negative. FinBERT reads the headline only, and can get it wrong.`)] : []),
      table([...(scored.length ? ['Tone'] : []), 'Headline', '#Published'], r.data.items.map((i) => {
        const [label, cls] = mark[i.sentiment?.label] || [];
        return el('tr', {}, scored.length ? el('td', { class: cls, style: 'white-space:nowrap' }, label ?? '–') : null,
          el('td', {}, ext(i.url, i.title), el('div', { class: 'dim' }, i.publisher ?? '')),
          el('td', { class: 'n dim' }, i.time ? new Date(i.time).toLocaleString([], { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '–'));
      })));
    p.source(r);
  },

  async CF(p, live) {
    const r = await api('filings', { symbol: p.state.symbol });
    if (!live()) return;
    const { name, filings, insiders, holdings } = r.data;
    p.title.textContent = `${name} · SEC filings`;
    const parts = [];
    if (holdings) parts.push(el('h3', {}, `Largest holdings, 13F filed ${holdings.filed}`),
      table(['Company', '#Weight', '#Value', '#Shares'], holdings.rows.map((h) => el('tr', {},
        el('td', {}, h.ticker ? el('button', { class: 'link', onclick: () => p.goto(h.ticker) }, h.issuer) : h.issuer),
        el('td', { class: 'n' }, `${fmt(h.weight, 1)}%`), el('td', { class: 'n' }, `$${short(h.value)}`), el('td', { class: 'n' }, short(h.shares))))));
    parts.push(el('h3', {}, 'Insider transactions, from the 12 latest Form 4 filings'),
      insiders.length ? table(['Date', 'Insider', 'Transaction', '#Shares', '#Price', '#Value'], insiders.map((t) => el('tr', {},
        el('td', { style: 'white-space:nowrap' }, ext(t.url, t.date ?? 'Filing')), el('td', {}, t.insider, el('div', { class: 'dim' }, t.position ?? '')),
        el('td', { class: t.code === 'P' ? 'up' : t.code === 'S' ? 'down' : 'dim' }, t.what), el('td', { class: 'n' }, fmt(t.shares, 0)),
        el('td', { class: 'n' }, t.price ? fmt(t.price) : '–'), el('td', { class: 'n' }, t.value ? `$${short(t.value)}` : '–'))))
        : el('p', { class: 'msg' }, 'None found.'),
      el('h3', {}, 'Latest reports'),
      filings.length ? table(['Form', 'Filed'], filings.map((f) => el('tr', {}, el('td', {}, ext(f.url, f.form)), el('td', {}, f.date)))) : el('p', { class: 'msg' }, 'None found.'));
    p.body.replaceChildren(...parts);
    p.source(r);
  },

  async CORR(p, live) {
    const { list, days } = p.state;
    p.tools.append(p.listBox(), p.pick([[90, '3M'], [365, '1Y'], [1095, '3Y']], days, (v) => p.set({ days: v })));
    const r = await api('correlation', { symbols: list, days });
    if (!live()) return;
    const { symbols, matrix, pairs, observations, from, to, missing } = r.data;
    const fill = (v) => mix('#383838', v >= 0 ? '#2370cd' : '#b33435', Math.min(Math.abs(v), 1));
    const same = pairs.filter((x) => x.value >= 0.8);
    p.body.replaceChildren(
      el('p', { class: 'note' }, same.length
        ? `Close to the same bet (0.80 or more): ${same.map((x) => `${x.a} and ${x.b} (${fmt(x.value)})`).join(', ')}.`
        : `No pair reaches 0.80. The closest is ${pairs[0].a} and ${pairs[0].b} at ${fmt(pairs[0].value)}.`),
      el('div', { class: 'scroll' }, el('table', { class: 'heat' }, el('thead', {}, el('tr', {}, el('th'), symbols.map((s) => el('th', {}, s)))),
        el('tbody', {}, matrix.map((row, i) => el('tr', {}, el('th', {}, symbols[i]),
          row.map((v, j) => el('td', { style: `--c:${fill(v)};background:var(--c)`, title: `${symbols[i]} and ${symbols[j]}: ${fmt(v)}` }, fmt(v)))))))),
      el('p', { class: 'note', style: 'margin-top:12px' }, `Daily returns on ${observations} shared trading days, ${from} to ${to}. Blue moves together, red moves apart. Past correlation can change quickly in a sell-off.`),
      ...(missing.length ? [el('p', { class: 'note' }, `No data for ${missing.join(', ')}.`)] : []));
    p.source(r);
  },

  async ALRT(p, live) {
    const [r, st] = await Promise.all([api('alerts'), status]);
    if (!live()) return;
    const error = el('p', { class: 'msg bad', role: 'alert' });
    const send = async (path, options) => {
      try { await api(path, null, options); p.open(); } catch (e) { error.textContent = e.message; }
    };
    const sym = el('input', { class: 'field', value: p.state.symbol, 'aria-label': 'Symbol', required: true });
    const dir = el('select', { class: 'field', 'aria-label': 'Direction' }, el('option', { value: 'above' }, 'rises to'), el('option', { value: 'below' }, 'falls to'));
    const level = el('input', { class: 'field', type: 'number', step: 'any', min: '0', placeholder: 'Price', 'aria-label': 'Price', required: true });
    const phone = { sent: 'Sent to phone', pending: 'Phone message will retry', off: 'Phone alerts are off' };
    p.body.replaceChildren(
      el('p', { class: 'note' }, st.phone ? 'Alerts go to your phone through ntfy, once each, while this server is running.'
        : 'Phone messages are off. Set NTFY_TOPIC in .env, restart, and follow that topic in the ntfy app. Alerts still show here.'),
      el('form', { class: 'alert-form', onsubmit: (e) => {
        e.preventDefault();
        send('alerts', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ symbol: sym.value, direction: dir.value, level: Number(level.value) }) });
      } }, sym, dir, level, el('button', { class: 'act' }, 'Add alert'),
      st.phone ? el('button', { class: 'act', type: 'button', onclick: async (e) => {
        try { await api('alerts/test', null, { method: 'POST' }); e.target.textContent = 'Test sent'; } catch (x) { error.textContent = x.message; }
      } }, 'Send a test') : null),
      error,
      r.data.length ? table(['Alert', 'Status', ''], r.data.map((a) => el('tr', {},
        el('td', {}, `${a.symbol} ${a.direction === 'above' ? 'rises to' : 'falls to'} ${fmt(a.level)}`),
        el('td', {}, a.status === 'waiting' ? el('span', { class: 'dim' }, 'Waiting')
          : [`Hit ${fmt(a.price)} at ${new Date(a.fired).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}`, el('div', { class: 'dim' }, phone[a.phone])]),
        el('td', { class: 'n' }, el('button', { class: 'link', 'aria-label': `Delete ${a.symbol} alert`, onclick: () => send(`alerts/${a.id}`, { method: 'DELETE' }) }, 'Delete')))))
        : el('p', { class: 'msg' }, 'No alerts yet.'));
    p.foot.textContent = 'Checked about once a minute against Yahoo Finance prices, which can be delayed';
    const timer = setInterval(async () => {
      if (document.hidden) return;
      const next = await api('alerts').catch(() => null);
      if (live() && next && JSON.stringify(next.data) !== JSON.stringify(r.data) && !level.value) p.open();
    }, 20000);
    p.cleanup = () => clearInterval(timer);
  },
};

// ---- drawing
function chartLook() {
  return {
    autoSize: true,
    layout: { background: { color: color('surface') }, textColor: color('ink-2'), fontFamily: 'system-ui, sans-serif' },
    grid: { vertLines: { visible: false }, horzLines: { color: color('line') } },
    rightPriceScale: { borderVisible: false }, timeScale: { borderColor: color('axis') },
  };
}

function curvePlot(tenors, lines) {
  const W = 640, H = 230, L = 34, R = 12, T = 10, B = 24;
  const svgEl = (tag, attrs, text) => {
    const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text != null) n.textContent = text;
    return n;
  };
  const all = lines.flatMap((l) => l.values).filter((v) => v != null);
  const lo = Math.floor(Math.min(...all) * 2) / 2, hi = Math.ceil(Math.max(...all) * 2) / 2;
  const x = (i) => L + (i * (W - L - R)) / (tenors.length - 1);
  const y = (v) => T + ((hi - v) * (H - T - B)) / (hi - lo || 1);
  const hues = [color('s1'), color('s2'), color('s3')];
  const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Yield by maturity. The same numbers are in the table below.' });
  for (let v = lo; v <= hi + 1e-9; v += 0.5) {
    svg.append(svgEl('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: color('line') }), svgEl('text', { x: L - 6, y: y(v) + 4, 'text-anchor': 'end' }, v.toFixed(1)));
  }
  tenors.forEach((t, i) => svg.append(svgEl('text', { x: x(i), y: H - 6, 'text-anchor': 'middle' }, t)));
  const cross = svgEl('line', { y1: T, y2: H - B, stroke: color('axis'), visibility: 'hidden' });
  svg.append(cross);
  [...lines].reverse().forEach((l) => {
    const pts = l.values.map((v, i) => (v == null ? null : `${x(i)},${y(v)}`)).filter(Boolean).join(' ');
    svg.append(svgEl('polyline', { points: pts, fill: 'none', stroke: hues[lines.indexOf(l)], 'stroke-width': 2, 'stroke-linejoin': 'round' }));
  });
  const tip = el('div', { class: 'tip', hidden: true });
  const plot = el('div', { class: 'plot' }, svg, tip);
  plot.addEventListener('pointermove', (e) => {
    const box = svg.getBoundingClientRect();
    const i = Math.max(0, Math.min(tenors.length - 1, Math.round((((e.clientX - box.left) / box.width) * W - L) / ((W - L - R) / (tenors.length - 1)))));
    cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('visibility', 'visible');
    tip.hidden = false;
    tip.replaceChildren(el('b', {}, tenors[i]), ...lines.map((l) => el('div', {}, `${l.label}: ${fmt(l.values[i])}%`)));
    const px = (x(i) / W) * box.width;
    tip.style.left = `${px > box.width / 2 ? px - tip.offsetWidth - 10 : px + 10}px`;
    tip.style.top = '10px';
  });
  plot.addEventListener('pointerleave', () => { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); });
  return el('div', {}, el('div', { class: 'legend' }, lines.map((l, i) => el('span', {}, el('i', { style: `background:${hues[i]}` }), `${l.label} (${l.date})`))), plot);
}

let engine;
function perspective() {
  engine ??= (async () => {
    const at = (pkg, file) => `${CDN}@perspective-dev/${pkg}@${PSP}/dist/${file}`;
    document.head.append(el('link', { rel: 'stylesheet', crossorigin: 'anonymous', href: at('viewer', 'css/pro-dark.css') }));
    const [client] = await Promise.all([import(at('client', 'cdn/perspective.js')), import(at('viewer', 'cdn/perspective-viewer.js'))]);
    await import(at('viewer-datagrid', 'cdn/perspective-viewer-datagrid.js'));
    await customElements.whenDefined('perspective-viewer');
    return (client.default ?? client).worker();
  })().catch((e) => { engine = null; throw new Error(`The table engine did not load: ${e.message}`); });
  return engine;
}

// ---- wiring
const status = api('status');
status.catch(() => {});
let active;
const panels = [new Panel(0, { fn: 'WEI' }), new Panel(1, { fn: 'GP' })];
const line = document.getElementById('line');
const nav = document.getElementById('functions');
nav.append(...Object.entries(FUNCTIONS).map(([code, f]) => el('button', { title: f.name, 'data-fn': code, onclick: () => active.set({ fn: code }) }, code)));
function paintNav() { for (const b of nav.children) b.setAttribute('aria-pressed', String(b.dataset.fn === active.state.fn)); }
function activate(p) {
  if (active === p) return;
  active = p;
  panels.forEach((x) => x.root.classList.toggle('active', x === p));
  paintNav();
}
document.getElementById('command').addEventListener('submit', (e) => {
  e.preventDefault();
  const c = parseCommand(line.value);
  if (!c) return;
  const fn = c.fn ?? (FUNCTIONS[active.state.fn].symbol ? active.state.fn : 'GP');
  const change = { fn };
  if (c.symbols.length) {
    if (FUNCTIONS[fn].list) change.list = parseSymbols(c.symbols.join(' '));
    else change.symbol = c.symbols[0];
  }
  active.set(change);
  line.value = '';
});
document.addEventListener('keydown', (e) => {
  if (e.key === '/' && !e.target.closest('input, select, textarea')) { e.preventDefault(); line.focus(); }
});
document.getElementById('desk').append(...panels.map((p) => p.root));
activate(panels[0]);
panels.forEach((p) => p.open());
