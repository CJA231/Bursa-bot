"""ntfy 推送：检查 HTTP 状态，正文带上新信号 / 离场 / 风险提醒。"""
from unittest.mock import Mock, patch

import notify
import main


class FakeResp:
    def __init__(self, status, text=""):
        self.status_code = status
        self.text = text


def test_post_ntfy_logs_rejected_status():
    with patch("notify.requests.post", return_value=FakeResp(403, "forbidden")) as post:
        ok = notify.post_ntfy("topic", "title", "hello")
    assert ok is False
    post.assert_called_once()


def test_post_ntfy_success():
    with patch("notify.requests.post", return_value=FakeResp(200, "ok")):
        assert notify.post_ntfy("topic", "title", "hello") is True


def test_format_daily_message_includes_highlights():
    msg = notify.format_daily_message(
        2,
        new_signals=["1155 MAYBANK", "5183 PCHEM"],
        exits=["0296 HEGROUP (emab)"],
        risks=["7113 TOPGLOV 距止损 1.2%"],
    )
    assert "发现 2 个信号" in msg
    assert "新信号: 1155 MAYBANK、5183 PCHEM" in msg
    assert "离场: 0296 HEGROUP (emab)" in msg
    assert "风险: 7113 TOPGLOV 距止损 1.2%" in msg


def test_send_notification_skips_without_topic(monkeypatch, capsys):
    monkeypatch.setattr(main, "NTFY_TOPIC", None)
    assert main.send_notification(1) is False
    assert "未设置 NTFY_TOPIC" in capsys.readouterr().out


def test_send_notification_reports_http_rejection(monkeypatch, capsys):
    monkeypatch.setattr(main, "NTFY_TOPIC", "demo-topic")
    with patch("notify.requests.post", return_value=FakeResp(400, "bad topic")):
        ok = main.send_notification(
            1,
            stocks=[{"symbol": "1155.KL", "name": "Maybank", "matched": True}],
            backtest={"follow": [{"code": "0296", "name": "HEGROUP", "status": "out", "reason": "emab"}]},
        )
    assert ok is False
    out = capsys.readouterr().out
    assert "HTTP 400" in out
    assert "bad topic" in out


def test_notification_highlights_from_report_payload():
    stocks = [
        {"symbol": "1155.KL", "name": "Malayan Banking", "matched": True},
        {"symbol": "0001.KL", "name": "Skip", "matched": False},
    ]
    backtest = {"follow": [
        {"code": "0296", "name": "HEGROUP", "status": "out", "reason": "combo"},
        {"code": "7113", "name": "TOPGLOV", "status": "near", "dist": 1.5, "hits": ["SAR"]},
        {"code": "5183", "name": "PCHEM", "status": "hold"},
    ]}
    new, exits, risks = main.notification_highlights(stocks, backtest)
    assert any(x.startswith("1155") for x in new)
    assert any("0296" in x and "combo" in x for x in exits)
    assert any("7113" in x for x in risks)
