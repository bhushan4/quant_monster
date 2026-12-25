// Run with: node --test tests/
import assert from 'node:assert/strict';
import test from 'node:test';
import { parseCommand } from '../qm/static/commands.js';

test('commands', () => {
  const cases = {
    'aapl gp': { fn: 'GP', symbols: ['AAPL'] },
    'GP AAPL': { fn: 'GP', symbols: ['AAPL'] },
    msft: { fn: null, symbols: ['MSFT'] },
    wei: { fn: 'WEI', symbols: [] },
    'corr aapl, msft nvda': { fn: 'CORR', symbols: ['AAPL', 'MSFT', 'NVDA'] },
    'w gp': { fn: 'GP', symbols: ['W'] },   // Wayfair's ticker is W
    constructor: { fn: null, symbols: ['CONSTRUCTOR'] },
  };
  for (const [text, want] of Object.entries(cases)) assert.deepEqual(parseCommand(text), want, text);
  assert.equal(parseCommand('  '), null);
});
