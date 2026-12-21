"""Python engine.py 与 docs/report.js 公式引擎逐根对照，避免两边悄悄漂移。"""
import json
import os

import engine
from tests.helpers import js_eval, synth_bars, values_close

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

FORMULAS = [
    "close",
    "open",
    "high",
    "low",
    "volume",
    "sma(close,5)",
    "sma(close,20)",
    "ema(close,5)",
    "ema(close,20)",
    "ema(close,50)",
    "stdev(close,10)",
    "highest(high,10)",
    "lowest(low,10)",
    "sum(volume,5)",
    "rsi(close,14)",
    "atr(14)",
    "obv()",
    "abs(close-open)",
    "ref(close,1)",
    "max(close,open)",
    "min(low,close)",
    "round(close,3)",
    "round(ema(close,20),3)",
    "psar()",
    "psar(0.02,0.2)",
    "supertrend()",
    "supertrend(3,1.4)",
    "t3()",
    "crossup(ema(close,5),ema(close,20))",
    "crossdown(psar(),close)",
    "within(crossup(close,psar()),3)",
    "close > ema(close,20)",
    "ema(close,5) > ema(close,20)",
    "volume >= 1000000",
    "supertrend(3,1.4) < close",
    "close > ema(close,50) or ema(close,5) > ema(close,50)",
    "volume/ref(sma(volume,20),1)",
    "(close/ref(close,1)-1)*100",
    "not (close > open)",
    "close > open and volume > sma(volume,10)",
]


def _strategy_formulas():
    with open(os.path.join(ROOT, "strategy.json"), encoding="utf-8") as f:
        st = json.load(f)
    rules = [engine.clean_rule(r) for r in st.get("rules") or []]
    compiled = engine.compile_rules([r for r in rules if r])
    return [f for _, f, err in compiled if not err]


def test_formula_engine_matches_report_js():
    bars = synth_bars()
    formulas = FORMULAS + _strategy_formulas()
    js = js_eval(bars, formulas)
    ctx = engine.Ctx(bars)
    mismatches = []
    for formula in formulas:
        py = engine.eval_formula(formula, ctx)
        item = js[formula]
        assert item["ok"], f"JS failed on {formula}: {item.get('error')}"
        if not values_close(py, item["value"]):
            mismatches.append(formula)
    assert not mismatches, "Python/JS formula drift: " + ", ".join(mismatches)


def test_rule_formula_matches_report_js():
    bars = synth_bars(60)
    with open(os.path.join(ROOT, "strategy.json"), encoding="utf-8") as f:
        st = json.load(f)
    rules = [engine.clean_rule(r) for r in st["rules"]]
    py_formulas = [engine.rule_formula(r) for r in rules]
    js = js_eval(bars, py_formulas)
    ctx = engine.Ctx(bars)
    for formula in py_formulas:
        assert js[formula]["ok"]
        assert values_close(engine.eval_formula(formula, ctx), js[formula]["value"])


def test_invalid_formula_errors_on_both_sides():
    bars = synth_bars(30)
    bad = ["close >", "unknown(close)", "sma(close)", "nosuch"]
    js = js_eval(bars, bad)
    ctx = engine.Ctx(bars)
    for formula in bad:
        raised = False
        try:
            engine.eval_formula(formula, ctx)
        except engine.FormulaError:
            raised = True
        assert raised, formula
        assert js[formula]["ok"] is False
