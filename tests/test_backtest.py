"""回测进场成交、成本、仓位和离场记账。"""
from datetime import date, timedelta

import main
from tests.helpers import synth_bars


def _dates(n):
    start = date(2026, 1, 2)
    out = []
    d = start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _run(bars, entry, ex, cost=0.5, every_signal=True):
    dates = _dates(len(bars))
    ctx_series = main.exit_series(bars, ex, __import__("engine").Ctx(bars))
    return main.backtest_stock(bars, dates, entry, ex, cost, ctx_series, every_signal=every_signal), dates


def test_entry_close_fills_on_signal_close_and_skips_exit_that_day():
    bars = synth_bars(40)
    entry = [0] * len(bars)
    entry[26] = 1
    # 关掉趋势离场，只留很宽的到期，确认进场价 = 信号日收盘
    ex = main.clean_exit({
        "sar": False, "ema_cross": None, "swing_low": 0, "max_hold": 3, "stop_pct": 0, "take_pct": 0,
        "entry_close": True, "max_risk": 0,
    })
    out, dates = _run(bars, entry, ex, cost=0.5)
    assert out["trades"], "expected a filled trade"
    t = out["trades"][0]
    assert t["sig"] == dates[26]
    assert t["entry_date"] == dates[26]
    assert t["entry"] == bars[26]["close"]
    assert t["days"] >= 1
    assert t["net"] == main._r(t["ret"] - 0.5)


def test_next_open_fill_uses_following_open():
    bars = synth_bars(40)
    entry = [0] * len(bars)
    entry[26] = 1
    ex = main.clean_exit({
        "sar": False, "ema_cross": None, "swing_low": 0, "max_hold": 3, "stop_pct": 0, "take_pct": 0,
        "entry_close": False, "max_risk": 0,
    })
    out, dates = _run(bars, entry, ex)
    t = out["trades"][0]
    assert t["sig"] == dates[26]
    assert t["entry_date"] == dates[27]
    assert t["entry"] == bars[27]["open"]


def test_stop_pct_exits_and_cost_is_deducted():
    bars = synth_bars(45)
    # 进场后连续下跌，触发 5% 止损
    for i in range(27, 45):
        px = round(bars[26]["close"] * (0.99 ** (i - 26)), 3)
        bars[i] = {"open": px, "high": px + 0.005, "low": px - 0.005, "close": px, "volume": 1_200_000}
    entry = [0] * len(bars)
    entry[26] = 1
    ex = main.clean_exit({
        "sar": False, "ema_cross": None, "swing_low": 0, "max_hold": 30, "stop_pct": 5, "take_pct": 0,
        "entry_close": True, "max_risk": 0,
    })
    out, _ = _run(bars, entry, ex, cost=0.5)
    t = out["trades"][0]
    assert t["reason"] == "stop"
    assert t["ret"] < 0
    assert abs(t["net"] - (t["ret"] - 0.5)) < 1e-9


def test_max_risk_skips_wide_stop_entries():
    bars = synth_bars(40)
    entry = [0] * len(bars)
    entry[26] = 1
    ex = main.clean_exit({
        "sar": False, "ema_cross": None, "swing_low": 2, "max_hold": 10, "stop_pct": 0, "take_pct": 0,
        "entry_close": True, "max_risk": 0.01, "swing_mode": "t2",
    })
    out, _ = _run(bars, entry, ex)
    # 风险上限极严时，这笔要么被跳过，要么风险确实不超过上限
    if out["trades"]:
        assert out["trades"][0]["risk"] is None or out["trades"][0]["risk"] <= 0.01 + 1e-9
    else:
        assert out["trades"] == []


def test_portfolio_slots_and_no_double_buy():
    trades = [
        {"code": "AAA", "entry_date": "2026-03-02", "exit_date": "2026-03-10", "reason": "time", "rvol": 2.0, "fresh": 1},
        {"code": "BBB", "entry_date": "2026-03-02", "exit_date": "2026-03-11", "reason": "time", "rvol": 1.5, "fresh": 1},
        {"code": "CCC", "entry_date": "2026-03-02", "exit_date": "2026-03-12", "reason": "time", "rvol": 1.1, "fresh": 1},
        {"code": "AAA", "entry_date": "2026-03-03", "exit_date": "2026-03-13", "reason": "time", "rvol": 3.0, "fresh": 1},
    ]
    taken, skipped = main.portfolio_trades(trades, slots=2)
    assert [t["code"] for t in taken] == ["AAA", "BBB"]
    assert skipped == 1
    # 同一支还拿着时不重复买
    assert sum(1 for t in taken if t["code"] == "AAA") == 1


def test_trade_stats_counts_wins_and_exits():
    trades = [
        {"reason": "take", "net": 4.0, "ret": 4.5, "days": 3, "entry_date": "2026-03-02", "exit_date": "2026-03-05",
         "sig": "2026-03-02", "code": "AAA", "risk": 2.0, "mfe": 5.0, "mae": -1.0},
        {"reason": "stop", "net": -2.0, "ret": -1.5, "days": 2, "entry_date": "2026-03-03", "exit_date": "2026-03-06",
         "sig": "2026-03-03", "code": "BBB", "risk": 2.0, "mfe": 0.5, "mae": -2.0},
        {"reason": "open", "net": 1.0, "ret": 1.0, "days": 1, "entry_date": "2026-03-06", "exit_date": "2026-03-07",
         "sig": "2026-03-06", "code": "CCC", "risk": None, "mfe": 1.0, "mae": 0.0},
    ]
    stats = main.trade_stats(trades, cap_slots=2)
    assert stats["n"] == 3
    assert stats["closed"] == 2
    assert stats["open"] == 1
    assert stats["win_rate"] == 50.0
    assert stats["exits"]["take"] == 1
    assert stats["exits"]["stop"] == 1
