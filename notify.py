"""ntfy.sh 推送：检查 HTTP 状态，失败时把原因写进日志，而不是当成成功。"""
import requests

NTFY_URL = "https://ntfy.sh/"


def post_ntfy(topic, title, message, click=None, tags=None, priority=None, timeout=10):
    """送出一条 ntfy 通知。topic 为空返回 False；HTTP 4xx/5xx 或网络错误也返回 False 并打印原因。"""
    if not topic:
        return False
    payload = {"topic": topic, "title": title, "message": message}
    if click:
        payload["click"] = click
    if tags:
        payload["tags"] = list(tags)
    if priority is not None:
        payload["priority"] = priority
    try:
        resp = requests.post(NTFY_URL, json=payload, timeout=timeout)
    except Exception as e:
        print(f"推送通知失败: {e}")
        return False
    if resp.status_code >= 400:
        body = (resp.text or "").strip().replace("\n", " ")[:200]
        print(f"推送通知被拒绝: HTTP {resp.status_code}" + (f" {body}" if body else ""))
        return False
    return True


def _clip(items, n=8):
    items = [str(x) for x in items if x]
    if not items:
        return ""
    if len(items) <= n:
        return "、".join(items)
    return "、".join(items[:n]) + f" 等 {len(items)} 支"


def format_daily_message(hits, new_signals=None, exits=None, risks=None):
    """每日报告推送正文：先写信号数量，再附上新信号 / 离场 / 风险提醒。"""
    lines = [f"发现 {hits} 个信号，点击查看完整报告" if hits else "今日扫描完成，暂无符合条件的股票"]
    if new_signals:
        lines.append("新信号: " + _clip(new_signals))
    if exits:
        lines.append("离场: " + _clip(exits))
    if risks:
        lines.append("风险: " + _clip(risks))
    return "\n".join(lines)
