'use strict';
// 在 Node 里载入 docs/report.js 的公式引擎。页面脚本依赖少量 DOM / window API，这里给最小桩。
const fs = require('fs');
const path = require('path');
const vm = require('vm');

function el() {
  return {
    textContent: '',
    innerHTML: '',
    dataset: {},
    style: { getPropertyValue() { return ''; }, setProperty() {} },
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    addEventListener() {},
    appendChild() {},
    setAttribute() {},
    querySelector() { return null; },
    querySelectorAll() { return []; },
    closest() { return null; },
  };
}

function loadEngine() {
  const document = {
    getElementById() { return null; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    createElement() { return el(); },
    addEventListener() {},
    body: Object.assign(el(), { dataset: { market: 'MY', sessionStart: '540', priceDp: '3', searchHint: '' } }),
    documentElement: el(),
  };
  const sandbox = {
    console,
    document,
    localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
    location: { hash: '', search: '', href: 'http://localhost/', replace() {} },
    history: { state: null, replaceState() {}, pushState() {} },
    navigator: { userAgent: 'node' },
    getComputedStyle() { return { getPropertyValue() { return ''; }, fontFamily: 'monospace' }; },
    URLSearchParams,
    setTimeout,
    clearTimeout,
    fetch: async () => ({ ok: false, json: async () => ({}) }),
    LightweightCharts: {},
  };
  sandbox.window = sandbox;
  sandbox.self = sandbox;
  sandbox.global = sandbox;
  sandbox.addEventListener = function () {};
  vm.createContext(sandbox);
  const src = fs.readFileSync(path.join(__dirname, '..', '..', 'docs', 'report.js'), 'utf8');
  vm.runInContext(src, sandbox);
  const engine = sandbox.BursaBotEngine || (sandbox.window && sandbox.window.BursaBotEngine);
  if (!engine) throw new Error('BursaBotEngine was not exported from docs/report.js');
  return engine;
}

module.exports = { loadEngine };

if (require.main === module) {
  const engine = loadEngine();
  const input = JSON.parse(fs.readFileSync(0, 'utf8'));
  const ctx = engine.makeCtx(input.bars);
  const out = {};
  for (const formula of input.formulas) {
    try {
      out[formula] = { ok: true, value: engine.evalFormula(formula, ctx) };
    } catch (e) {
      out[formula] = { ok: false, error: String(e && e.message || e) };
    }
  }
  process.stdout.write(JSON.stringify(out));
}
