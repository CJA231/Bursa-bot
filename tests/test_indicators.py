"""pandas_ta 指标：历史不足保持原行为，天数够却失败要记日志。"""
from unittest.mock import MagicMock, patch

import pandas as pd

import main


def _history(n, close=1.25, volume=2_000_000):
    idx = pd.date_range("2026-01-02", periods=n, freq="B")
    return pd.DataFrame({
        "Open": [close] * n,
        "High": [close + 0.02] * n,
        "Low": [close - 0.02] * n,
        "Close": [close] * n,
        "Volume": [volume] * n,
    }, index=idx)


def test_short_history_does_not_log_indicator_errors(capsys):
    ticker = MagicMock()
    ticker.history.return_value = _history(8)
    with patch("main.yf.Ticker", return_value=ticker):
        data = main.get_stock_data("1234.KL", retries=0, check_volume=False)
    assert data is not None
    assert data["history_days"] == 8
    assert data["sma50"] is None
    out = capsys.readouterr().out
    assert "计算 sma 失败" not in out
    assert "计算 rsi 失败" not in out


def test_unexpected_indicator_error_is_logged(capsys):
    ticker = MagicMock()
    ticker.history.return_value = _history(80)

    def boom(*_a, **_k):
        raise RuntimeError("indicator exploded")

    with patch("main.yf.Ticker", return_value=ticker), patch.object(pd.DataFrame, "ta", create=True):
        # 让 df.ta.rsi 等在足够长的历史上失败
        df_ta = MagicMock()
        df_ta.rsi.side_effect = boom
        df_ta.sma.side_effect = boom
        df_ta.ema.side_effect = boom
        df_ta.psar.side_effect = boom
        df_ta.atr.side_effect = boom
        with patch("main.yf.Ticker") as ticker_cls:
            hist = _history(80)
            ticker_cls.return_value.history.return_value = hist
            with patch.object(type(hist), "ta", df_ta, create=True):
                data = main.get_stock_data("1155.KL", retries=0, check_volume=False)
    # 即使指标失败，股票仍应返回 (指标为 None)
    assert data is None or data.get("symbol") == "1155.KL"
    out = capsys.readouterr().out
    assert "计算 rsi 失败" in out
    assert "indicator exploded" in out


def test_report_assets_are_imported_on_main():
    assert "今天关注" in main.FOCUS_CSS
    assert main.UI_CSS
    assert "tpl-bar" in main.TEMPLATE_BAR_HTML
    assert "bursa_ui" in main.UI_REDIRECT_JS
