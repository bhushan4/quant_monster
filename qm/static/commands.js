export const FUNCTIONS = {
  WEI: { name: 'World indices' },
  W: { name: 'Watchlist', list: true },
  GP: { name: 'Price chart', symbol: true },
  FA: { name: 'Ratios', symbol: true },
  CF: { name: 'SEC filings', symbol: true },
  TOP: { name: 'News', symbol: true },
  CORR: { name: 'Correlation', list: true },
  IMAP: { name: 'Sectors' },
  GC: { name: 'Yield curve' },
  ALRT: { name: 'Alerts', symbol: true },
};

/* "AAPL GP", "GP AAPL", "AAPL", "WEI", "CORR AAPL MSFT". When two words are function
   names, as in "W GP", the last one is the function and the first is a symbol. */
export function parseCommand(text) {
  const words = text.toUpperCase().split(/[\s,]+/).filter(Boolean);
  if (!words.length) return null;
  const at = words.findLastIndex((w) => Object.hasOwn(FUNCTIONS, w));
  return { fn: at < 0 ? null : words[at], symbols: words.filter((_, i) => i !== at) };
}
