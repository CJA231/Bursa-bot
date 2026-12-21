"""后台策略信号规则、T3 形态、条件清洗。"""
import pandas as pd

import engine
import main


def _bars_from_closes(closes, volume=1_500_000):
    bars = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c
        bars.append({
            "open": round(o, 3),
            "high": round(max(o, c) + 0.01, 3),
            "low": round(min(o, c) - 0.01, 3),
            "close": round(c, 3),
            "volume": volume,
        })
    return bars


def test_strategy_json_rules_compile():
    st = main.STRATEGY["strategies"][0]
    assert st["compiled"]
    assert all(err is None for _, _, err in st["compiled"])
    assert main.STRATEGY["exit"]["ema_break"]["n"] == 20
    assert main.STRATEGY["exit"]["combo"]["need"] == 2


def test_rules_truth_all_match_requires_every_rule():
    bars = _bars_from_closes([1.0 + i * 0.01 for i in range(60)])
    compiled = engine.compile_rules([
        engine.clean_rule({"formula": "close > 0"}),
        engine.clean_rule({"formula": "close < 0"}),
    ])
    truth = engine.rules_truth(bars, compiled, "all")
    assert truth[-1] is False
    any_truth = engine.rules_truth(bars, compiled, "any")
    assert any_truth[-1] is True


def test_detect_t3_pattern_hits_classic_breakout():
    # 前 20 天量平稳，T1 放量创新高，随后回调不破 T1 高点，今天收盘突破
    n = 30
    close = [1.00] * n
    high = [1.02] * n
    low = [0.98] * n
    vol = [100_000] * n
    t1 = n - 4  # offset 3
    high[t1] = 1.20
    close[t1] = 1.15
    vol[t1] = 400_000
    for i in range(t1 + 1, n - 1):
        high[i] = 1.10
        close[i] = 1.05
        vol[i] = 120_000
    close[-1] = 1.25
    high[-1] = 1.26
    df = pd.DataFrame({"Open": close, "High": high, "Low": low, "Close": close, "Volume": vol})
    assert main.detect_t3_pattern(df) is True
    bars = [{"open": c, "high": h, "low": l, "close": c, "volume": v} for c, h, l, v in zip(close, high, low, vol)]
    series = engine.series_t3([b["high"] for b in bars], [b["close"] for b in bars], [b["volume"] for b in bars])
    assert series[-1] == 1


def test_detect_t3_pattern_rejects_early_break():
    n = 30
    close = [1.00] * n
    high = [1.02] * n
    low = [0.98] * n
    vol = [100_000] * n
    t1 = n - 4
    high[t1] = 1.20
    vol[t1] = 400_000
    high[t1 + 1] = 1.21  # 回调期间已经突破 T1 高点
    close[-1] = 1.25
    high[-1] = 1.26
    df = pd.DataFrame({"Open": close, "High": high, "Low": low, "Close": close, "Volume": vol})
    assert main.detect_t3_pattern(df) is False


def test_check_strategy_uses_precomputed_hit():
    assert main.check_strategy({"strategy_hit": False}) == (False, None)
    ok, reason = main.check_strategy({"strategy_hit": True, "strategy_hits": ["SAR 转多"]})
    assert ok is True
    assert "SAR 转多" in reason


def test_clean_exit_and_combo_from_strategy_file():
    ex = main.clean_exit(main.STRATEGY["exit"])
    assert ex["entry_close"] is True
    assert ex["take_pct"] == 15
    assert ex["combo"]["st"] is True
    assert ex["hold_st"]["m"] == 1.4
    assert main.clean_combo({"support": False, "ema": 0, "sar": False}) is None
