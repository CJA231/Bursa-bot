import company  # data/company.json：版权署名
import time
PROCESS_START = time.perf_counter()  # 用来算"导入库"花了多久 (pandas_ta 会带进 numba，导入本身就要几秒)

import os
import re
import json
import html
import math
import calendar
import hashlib
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import requests
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from exports import export_downloads
import engine
from notify import format_daily_message, post_ntfy
from report_assets import (
    FOCUS_CSS, UI_CSS, TABLE_CSS, CARD_CSS, MARKET_CSS, TOOLS_CSS,
    TEMPLATE_BAR_HTML, DOWNLOADS_CSS, DASH_CSS, STRATEGY_CSS, UI_REDIRECT_JS,
)

IMPORT_SECS = time.perf_counter() - PROCESS_START

# === 0. 市场设置 ===
# 马股 (MY) 和美股 (US) 共用同一套程序，两边不一样的地方全部写在这里。
# 用环境变量 MARKET 切换：MARKET=MY (默认，cron-job.org 的旧任务不传就是马股) / MARKET=US。
# 两个市场的报告放在不同目录，互不影响：马股 docs/ → https://cja231.github.io/Bursa-bot/，
# 美股 docs/us/ → https://cja231.github.io/Bursa-bot/us/；页面脚本 docs/report.js 两边共用 (市场差异看 <body> 的 data-*)。
MARKETS = {
    "MY": {
        "name": "马股",
        "title": "马股自动分析报告",
        "universe": "Bursa 全部上市股票 (Main + ACE)",
        "universe_short": "Main + ACE",
        "docs_dir": "docs",
        "url": "https://cja231.github.io/Bursa-bot/",
        "tz": "Asia/Kuala_Lumpur",
        "tz_label": "MYT",
        "currency": "MYR",
        "currency_symbol": "RM",
        "price_dp": 3,                # Bursa 最小跳动 0.005，价格显示 3 位小数
        "session_start": 9 * 60,      # 开市时间 (当地时间，距午夜几分钟)：日内K线从这里开始对齐合成 15 分、1 小时…
        "session_end": 17 * 60,       # 收市 (含收盘竞价)：这之前跑的报告标"盘中"，最新一根日线还没收完
        "lot_size": 100,              # 一手 = 100 股 (计算器、"一手金额"用)
        # 大盘指数 (Yahoo 代码, 显示名称)：页面顶部"今日市场"
        "indices": [("^KLSE", "富时综合指数 KLCI")],
        # 回测扣的来回交易成本 (%)：佣金 0.1% + 结算费 0.03% + 印花税 0.1%，买卖各一次 ≈ 0.46%，取 0.5%
        "round_trip_cost_pct": 0.5,
        "watchlist": os.path.join("data", "watchlist.json"),
        # 在 data/watchlist.json 还没生成之前使用 (马股代码记得加 .KL)
        "default_watchlist": [
            {"symbol": "1155.KL", "name": "Maybank 马银行"},
            {"symbol": "1023.KL", "name": "Public Bank 大众银行"},
            {"symbol": "5183.KL", "name": "Petronas Chemicals 国油化学"},
            {"symbol": "5296.KL", "name": "MR DIY"},
            {"symbol": "0083.KL", "name": "Press Metal 齐力工业"},
            {"symbol": "5168.KL", "name": "Hartalega 哈达维格"},
        ],
        # 流动性门槛 (按价格分级)：日成交量低于门槛的股票直接忽略，不进报告、也不参与信号判断
        # 低价股要求更高的成交量，过滤掉交投清淡、容易被少量资金拉动的仙股
        "volume_tiers": [
            (0.10, 5_000_000),   # 价格 < 0.10          → 成交量至少 5M
            (0.20, 3_000_000),   # 0.10 ≤ 价格 < 0.20   → 至少 3M
            (0.50, 1_000_000),   # 0.20 ≤ 价格 ≤ 0.50   → 至少 1M (0.50 本身也算在这一档)
        ],
        "min_volume": 500_000,        # 其余价格 (> 0.50) 的门槛
        "min_turnover": None,         # 马股按成交量 (股数) 分级，不看成交额
        # 「其余股票」股票池：成交量 ≥ 1M 的全部放进来 (10/09 用户要求，自己用筛选按钮挑)。
        # 上面的分级门槛照旧只管后台信号 / 回测：低于分级门槛、但 ≥ 1M 的股票只进股票池，不出信号、不进回测账本
        "pool_min_volume": 1_000_000,
        "screener": {"region": "my"},
        "trading_ref": "1155.KL",     # 马银行，流动性最好，用它判断今天有没有开市
        "news": {"hl": "en-MY", "gl": "MY", "ceid": "MY:en", "fallback": "Bursa"},
        "analyst": "马来西亚股市",
        "file_prefix": "bursa-report",
        "search_hint": "例如 CYPARK / 5184",
        "detail_per_run": 30,         # 一天跑 10 次，每次补 30 支个股资料就够
        "news_per_run": 40,
        "ann_per_run": 40,            # 公司公告 (Bursa 官网)：每次补几支
    },
    "US": {
        "name": "美股",
        "title": "美股自动分析报告",
        "universe": "市值 ≥ 100 亿美元的美股 (纽交所 / 纳斯达克)",
        "universe_short": "市值 ≥ $10B",
        "docs_dir": os.path.join("docs", "us"),
        "url": "https://cja231.github.io/Bursa-bot/us/",
        "tz": "America/New_York",     # 夏令时自动处理 (日内K线时间也按当天的 UTC 偏移换算，见 local_epoch)
        "tz_label": "美东时间",
        "currency": "USD",
        "currency_symbol": "US$",
        "price_dp": 2,
        "session_start": 9 * 60 + 30,
        "session_end": 16 * 60,
        "lot_size": 1,
        "indices": [("^GSPC", "标普 500"), ("^IXIC", "纳斯达克综合"), ("^VIX", "VIX 波动率")],
        # 美股佣金一般是每笔固定几美元，按常见单笔金额折算，来回约 0.1%
        "round_trip_cost_pct": 0.1,
        # 没有清单文件：扫描范围直接用下面 screener 的结果 (每次运行都按最新市值重新找)；
        # screener 出错时才退回这几支大型股，报告至少还能生成
        "watchlist": None,
        "default_watchlist": [
            {"symbol": "AAPL", "name": "Apple"},
            {"symbol": "MSFT", "name": "Microsoft"},
            {"symbol": "NVDA", "name": "NVIDIA"},
            {"symbol": "AMZN", "name": "Amazon"},
            {"symbol": "GOOGL", "name": "Alphabet"},
            {"symbol": "META", "name": "Meta Platforms"},
        ],
        # 美股股价从几美元到几十万美元都有，用股数分级不合理，改看成交额 (价格 × 股数)：
        # 门槛股数 = 最低成交额 ÷ 价格 (见 min_volume_for)
        "volume_tiers": [],
        "min_volume": 1_000_000,      # 只有价格异常 (≤ 0) 时才用得到
        "min_turnover": 20_000_000,   # 日成交额至少 2000 万美元
        "pool_min_volume": None,      # 美股股票池 = 达到成交额门槛的全部
        # 只要纽交所 / 纳斯达克挂牌的普通股 (不要场外 OTC)，市值 ≥ 100 亿美元 (约 700 支)
        "screener": {"region": "us", "exchanges": ["NYQ", "NMS", "NGM", "NCM", "ASE"], "min_market_cap": 10_000_000_000},
        "trading_ref": "SPY",
        "news": {"hl": "en-US", "gl": "US", "ceid": "US:en", "fallback": "stock"},
        "analyst": "美国股市",
        "file_prefix": "us-report",
        "search_hint": "例如 AAPL / NVDA",
        # 一天只跑一次、股票又多 (700–850 支)，每次多补一些。个股资料一支要十来个 Yahoo 请求：
        # 9/24 头两次美股 run 各补 120 支，只写入 62 / 51 支，其余被 Yahoo 限流 (Too Many Requests)，
        # 所以改成 50 (没拿到的下次运行排在前面再试)；新闻走 Google News，两次都是 120 支全部成功
        "detail_per_run": 50,
        "news_per_run": 120,
        "ann_per_run": 80,            # 公司公告 (SEC EDGAR)：SEC 限每秒 10 个请求，一次 80 支约 15 秒
    },
}
MARKET_ID = (os.environ.get("MARKET") or "MY").strip().upper()
if MARKET_ID not in MARKETS:
    raise SystemExit(f"环境变量 MARKET={MARKET_ID!r} 不认识，只能是 {' / '.join(MARKETS)}")
MKT = MARKETS[MARKET_ID]

LOCAL_TZ = ZoneInfo(MKT["tz"])       # 交易所当地时间 (马股 MYT，美股美东时间)
DOCS_ROOT = "docs"                   # GitHub Pages 的根目录：report.js、vendor/ 放在这里，两个市场共用
DOCS_DIR = MKT["docs_dir"]           # 这个市场的报告、下载文件、K线/财报/新闻都放在这下面
# 页面引用 report.js、vendor/ 的相对路径前缀：马股页面在根目录 ("")，美股页面在 us/ 下面 ("../")
ASSET_PREFIX = "" if os.path.normpath(DOCS_DIR) == os.path.normpath(DOCS_ROOT) else \
    os.path.relpath(DOCS_ROOT, DOCS_DIR).replace(os.sep, "/") + "/"
PRICE_DP = MKT["price_dp"]
PRICE_PATTERN = "{:." + str(PRICE_DP) + "f}"
CURRENCY_SYMBOL = MKT["currency_symbol"]


def fmt_price(v):
    """价格按市场的位数显示 (马股 3 位、美股 2 位)"""
    return PRICE_PATTERN.format(v)


# === 1. 配置区域 ===
DEFAULT_WATCHLIST = MKT["default_watchlist"]
WATCHLIST_PATH = MKT["watchlist"]


def load_watchlist():
    # 马股优先用 scripts/fetch_watchlist.py 生成的全市场清单，
    # 还没跑过那个脚本时 (或文件为空) 就退回默认的 6 支股票，确保 bot 不会因此坏掉。
    # 美股没有清单文件，返回空清单：扫描范围直接用 screener 的结果 (见 build_scan_list)
    if not WATCHLIST_PATH:
        return []
    try:
        with open(WATCHLIST_PATH, encoding="utf-8") as f:
            watchlist = json.load(f)
        if watchlist:
            return watchlist
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return DEFAULT_WATCHLIST


WATCHLIST = load_watchlist()

REPORT_PATH = os.path.join(DOCS_DIR, "index.html")
REPORT_URL = MKT["url"]
CHART_HISTORY_DAYS = 90  # 图表显示最近约 90 个交易日
# 流动性门槛 (见 MARKETS 里的说明)：马股按价格分级的成交量，美股按成交额
VOLUME_TIERS = MKT["volume_tiers"]
MIN_DAILY_VOLUME = MKT["min_volume"]
MIN_TURNOVER = MKT["min_turnover"]
POOL_MIN_VOLUME = MKT.get("pool_min_volume")


def min_volume_for(price):
    """日成交量 (股数) 门槛。美股 = 最低成交额 ÷ 价格；马股按价格分级"""
    if MIN_TURNOVER:
        return math.ceil(MIN_TURNOVER / price) if price > 0 else MIN_DAILY_VOLUME
    for upper, min_vol in VOLUME_TIERS:
        if price < upper or (upper == 0.50 and price == 0.50):
            return min_vol
    return MIN_DAILY_VOLUME


def report_volume_for(price):
    """进报告的成交量门槛 = 信号门槛和股票池门槛 (1M) 里较低的那个：
    够股票池、但没到信号分级门槛的股票也要下载历史 (get_stock_data 里标成 pool_only)"""
    need = min_volume_for(price)
    return min(need, POOL_MIN_VOLUME) if POOL_MIN_VOLUME else need


def volume_rule_text(threshold):
    """日志里"⏭️ …被忽略"那一行的说明。美股每支股票的门槛股数都不一样 (按价格算)，只写成交额"""
    if MIN_TURNOVER:
        return f"成交额低于 {CURRENCY_SYMBOL}{MIN_TURNOVER / 1e6:,.0f}M"
    return f"成交量低于 {threshold:,}"

# 并发抓取股票数据的线程数：yfinance 请求是网络 I/O，并发能大幅缩短整体运行时间
# (实测: 串行 188 秒 → 16 线程 49.5 秒，run #207 在 16 线程下 0 支抓取失败)。
# 数字太大容易被 Yahoo Finance 限流：日志里"数据不足/抓取失败"如果明显变多，就把这里调回 16。
FETCH_WORKERS = 24

DEEPSEEK_KEY = os.environ.get("DEEPSEEK_KEY")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC")  # 可选：手机推送通知 (ntfy.sh)，不设置则跳过推送
FORCE_RUN = os.environ.get("FORCE_RUN", "").lower() == "true"  # 手动测试用：跳过交易日检查

if not DEEPSEEK_KEY:
    raise SystemExit(
        "缺少环境变量: DEEPSEEK_KEY。"
        " 请在 GitHub 仓库 Settings → Secrets and variables → Actions 中添加对应的 Secret。"
    )

# === 2. 初始化 DeepSeek 客户端 ===
# 关键修改点：base_url 必须是 deepseek 的地址
client = OpenAI(
    api_key=DEEPSEEK_KEY,               # 从 GitHub Secrets 读取密码
    base_url="https://api.deepseek.com" # 👈 这里指定连接 DeepSeek
)
# 模型名称统一在这里改 (环境变量 DEEPSEEK_MODEL 可以覆盖)。2026-11 实测：deepseek-chat (旧名称) 由 DeepSeek V4.1 Flash 回答 (非思考模式，
# 直接输出 JSON)；新名称 deepseek-flash 默认开「思考」模式，要加 thinking: disabled 才会直接输出，不然 JSON 可能被截断
AI_MODEL = os.environ.get("DEEPSEEK_MODEL") or "deepseek-chat"
AI_FALLBACKS = ("deepseek-flash", "deepseek-v4-flash")   # 旧名称失效时依序改用 (另外会从 DeepSeek 的错误信息读出它现在支持的名称)
AI_LEGACY = ("deepseek-chat",)                            # 旧名称本身就是非思考模式，不用加参数
AI_NO_THINK = {"thinking": {"type": "disabled"}}
_AI = {"model": AI_MODEL}


def _ai_model_error(e):
    """DeepSeek 回「模型名称不对 / 已停用」(400 / 404 且讯息提到 model)"""
    msg = str(e).lower()
    return getattr(e, "status_code", None) in (400, 404) and "model" in msg and ("support" in msg or "not exist" in msg or "invalid" in msg or "deprecat" in msg or "not found" in msg)


def _ai_supported(e):
    """错误信息里 DeepSeek 列出的可用名称 (例如 'The supported API model names are deepseek-flash, deepseek-v4-pro, but you passed …')，flash 排前面 (便宜、快)"""
    hit = re.search(r"model names are\s+(.+?)(?:,?\s+but\b|\.|$)", str(e), re.I)
    names = [x.strip(" '\"") for x in re.split(r",|\band\b", hit.group(1))] if hit else []
    names = [x for x in names if re.fullmatch(r"[\w.\-]+", x)]
    return sorted(names, key=lambda x: (0 if "flash" in x else 1))


def ai_chat(**kw):
    """所有 DeepSeek 调用都走这里。模型名称失效时自动换成新名称 (同一次运行之后都用新的)，新名称一律关掉思考模式"""
    kw.pop("model", None)
    extra = dict(kw.pop("extra_body", None) or {})
    tried, todo = [], [_AI["model"], *AI_FALLBACKS]
    while True:
        model = next((x for x in todo if x not in tried), None)
        if model is None:
            raise RuntimeError(f"DeepSeek 模型都不能用 (试过 {', '.join(tried)})")
        body = extra if model in AI_LEGACY else {**AI_NO_THINK, **extra}
        try:
            r = client.chat.completions.create(model=model, extra_body=body or None, **kw)
        except Exception as e:  # noqa: BLE001
            if not _ai_model_error(e):
                raise
            tried.append(model)
            todo += [x for x in _ai_supported(e) if x not in todo]
            print(f"⚠️ DeepSeek 模型 {model} 不能用 ({str(e)[:120]})，改试下一个")
            continue
        if model != _AI["model"]:
            print(f"⚠️ DeepSeek 模型自动改用 {model} (原本 {_AI['model']})；之后请把 main.py 的 AI_MODEL 改成新名称")
            _AI["model"] = model
        return r

# === T3 形态 ===
# 过去 2~5 天前某天放量(成交量 > 前20日均量)创出当天最高价 High1，
# 之后到今天为止每天最高价都低于 High1 (纯回调，没有提前破位)，
# 且今天收盘价突破 High1 → 判定命中
def detect_t3_pattern(df):
    if len(df) < 26:
        return False

    vol_avg20 = df["Volume"].rolling(20).mean().shift(1)
    today_close = df["Close"].iloc[-1]
    last_idx = len(df) - 1

    for offset in range(2, 6):  # T1 = 今天往前 2~5 天
        t1_idx = last_idx - offset
        if t1_idx < 20:
            continue

        t1_volume = df["Volume"].iloc[t1_idx]
        t1_vol_avg = vol_avg20.iloc[t1_idx]
        if pd.isna(t1_vol_avg) or t1_volume <= t1_vol_avg:
            continue

        high1 = df["High"].iloc[t1_idx]
        pullback_highs = df["High"].iloc[t1_idx + 1 : last_idx]
        if (pullback_highs >= high1).any():
            continue  # 中途已经提前破位，不算纯回调

        if today_close > high1:
            return True

    return False

# === 后台策略 (strategy.json) ===
# 后台信号的选股条件 + 回测的离场规则写在仓库根目录的 strategy.json，写法跟网页「选股条件」一模一样
# (网页「回测」里调好后按「设为后台信号」就会复制出这份内容)。条件用 engine.py 算 (docs/report.js 公式引擎的 Python 版)。
# 文件没有 / 写错 → 用下面的默认策略 (就是以前写死的 EMA20 多头 + SAR 多头 + T3 形态突破)，日志会写原因。
# 可以放多套策略 ("strategies": [{name, match, min, rules, markets}, …])：任何一套命中就是信号，卡片按策略分类；
# match = all 全部满足 / any 任一满足 / atleast 至少满足 min 条；markets = 只在哪个市场用 (例如 ["MY"])，不写 = 都用。
# 离场规则、成本、每笔金额、仓位数 (slots) 是全部策略共用的 (同一个账户)。
STRATEGY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategy.json")
REPO_SLUG = "CJA231/Bursa-bot"   # 网页上「设为后台信号」打开 GitHub 编辑 strategy.json 用
DEFAULT_STRATEGY = {
    "name": "后台默认策略",
    "match": "all",
    "rules": [
        {"a": {"k": "close"}, "op": ">", "b": {"k": "ema", "n": 20}},
        {"a": {"k": "close"}, "op": ">", "b": {"k": "sar"}},
        {"a": {"k": "t3"}, "op": "is"},
    ],
    # 离场规则 (回测用，每天收盘检查，哪一个先发生就按那天收盘价结算)：
    #   止损：固定 % (stop_pct)、浮动 HL (swing_low = 左右各几根确认的波段低点，出现更高的低点就往上移)、回调红K 的低点 (red_candle)
    #   止盈：固定 % (take_pct)、历史高点 (prior_high)、近期阻力 (resistance)
    #   趋势 / 时间：SAR 转空、EMA 快线下穿慢线、最多持有几天 (0 / false = 不用那一条)
    "exit": {"sar": True, "ema_cross": [5, 20], "swing_low": 2, "max_hold": 30, "stop_pct": 0, "take_pct": 0,
             "red_candle": False, "prior_high": False, "resistance": False, "swing_alert": False,
             "entry_close": False, "max_risk": 0},
    "slots": 3,
}
EXIT_DEFAULT = DEFAULT_STRATEGY["exit"]
POSITION_DEFAULT = 20000  # 回测换算成金额：每笔投入 RM20,000 (strategy.json 的 position_rm 可以改)
SLOTS_DEFAULT = 3         # 回测账户最多同时持有几笔 (满了新信号跳过，等止盈 / 止损空出来才补)；0 = 不限 (每个信号都买)
RED_LOOKBACK = 10     # 回调红K：信号日前 10 根K线里最近的一根红K (收盘 < 开盘)，跌破它的最低价离场
RES_K = 2             # 近期阻力：波段高点 = 比左边 2 根都高、不低于右边 2 根 (跟浮动 HL 一样要等右边走完才确认)
RES_LOOKBACK = 60     # 近期阻力只看信号日前 60 根K线 (约 3 个月) 里的波段高点
HL_K_DEFAULT = 2      # 入场风险 = 计入价到最近一次回调低点 (HL)；浮动 HL 没开时用左右 2 根确认的波段低点
MIN_PRICE_DEFAULT = 0.10  # 后台信号 / 回测不要 RM0.10 以下的股票 (strategy.json 的 min_price 可以改，0 = 不限)
RVOL_LEN = 20         # 满仓时同一天先买相对量 (当天量 ÷ 前 20 天平均) 最高的


def _int_in(v, lo, hi, default):
    try:
        n = int(round(float(v)))
    except (TypeError, ValueError, OverflowError):  # OverflowError = inf
        return default
    return max(lo, min(hi, n))


def _float_in(v, lo, hi, default):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if x != x else max(lo, min(hi, x))


def clean_combo(c):
    """趋势健康检查 (网页 cleanCombo 同一套)：每天收盘按顺序看 Supertrend / SAR / 支撑 (最近更高低点，只往上移) /
    放量抛售 / EMA 快慢线 / 收盘 < EMA，坏掉的同时有 need 个就离场。None = 不用"""
    if not isinstance(c, dict):
        return None
    ema = _int_in(c.get("ema", 20), 0, 250, 20) if c.get("ema") not in (None, False, 0, "0") else 0
    parts = {"support": bool(c.get("support", True)), "ema": ema, "sar": bool(c.get("sar", True)),
             "ema_days": _int_in(c.get("ema_days", 1), 1, 10, 1),  # 连续几天收盘 < EMA 才算跌破 (2 = 隔天收回来就不算)
             # 趋势健康检查 (按顺序)：① 收盘 < Supertrend(st_n, st_m) ② SAR 空头 ③ 跌破支撑 (最近更高低点)
             # ④ 放量抛售 = 收跌、成交量 ≥ vol × 前 20 天平均 ⑤ EMA 快线 < 慢线 (EMA5 < EMA20)
             "st": bool(c.get("st", False)), "st_n": _int_in(c.get("st_n", 3), 1, 200, 3), "st_m": _float_in(c.get("st_m", 1.4), 0.1, 20, 1.4),
             "vol": _float_in(c.get("vol", 0), 0, 20, 0),
             "emax": bool(c.get("emax", False)), "emax_f": _int_in(c.get("emax_f", 5), 1, 249, 5), "emax_s": _int_in(c.get("emax_s", 20), 2, 250, 20)}
    on = sum(1 for k in ("support", "ema", "sar", "st", "vol", "emax") if parts[k])
    if not on:
        return None
    parts["need"] = _int_in(c.get("need", 2), 1, on, min(2, on))
    return parts


def clean_exit(ex):
    """离场规则清洗一遍 (网页 cleanExit 同一套规则)：false / 0 = 不用这一条"""
    ex = ex if isinstance(ex, dict) else {}
    ema = ex.get("ema_cross", EXIT_DEFAULT["ema_cross"])
    if isinstance(ema, (list, tuple)) and len(ema) == 2:
        fast, slow = _int_in(ema[0], 1, 250, 5), _int_in(ema[1], 2, 250, 20)
        ema = [fast, slow] if fast < slow else None
    else:
        ema = None
    swing = ex.get("swing_low", EXIT_DEFAULT["swing_low"])
    swing = _int_in(swing, 1, 10, 2) if swing not in (None, False, 0, "0") else 0
    return {
        "sar": bool(ex.get("sar", EXIT_DEFAULT["sar"])),
        "ema_cross": ema,
        "swing_low": swing,
        "max_hold": _int_in(ex.get("max_hold", EXIT_DEFAULT["max_hold"]), 0, 250, 30),
        "stop_pct": _float_in(ex.get("stop_pct", 0), 0, 90, 0),
        "take_pct": _float_in(ex.get("take_pct", 0), 0, 1000, 0),
        # True = 涨到 take_pct 不马上卖，改成锁利润：之后趋势健康检查坏掉任何 1 个 (没开检查 = 跌破支撑) 就止盈
        "take_trail": bool(ex.get("take_trail", False)),
        "red_candle": bool(ex.get("red_candle", False)),
        "prior_high": bool(ex.get("prior_high", False)),
        "resistance": bool(ex.get("resistance", False)),
        "entry_close": bool(ex.get("entry_close", False)),  # True = 信号日收盘价进场 (False = 隔天开盘价)
        "max_risk": _float_in(ex.get("max_risk", 0), 0, 90, 0),  # 入场风险 (进场价到最近回调低点) 超过这个 % 就不进；0 = 不限
        # 暴涨日 (信号日比前一天涨 ≥ surge_pct %) 风险上限放宽到 max_risk_surge %；0 = 不放宽
        "max_risk_surge": _float_in(ex.get("max_risk_surge", 0), 0, 90, 0),
        "surge_pct": _float_in(ex.get("surge_pct", 10), 0.5, 100, 10),
        # 回调低点怎么确认：rebound = 回调日 (连续收跌之后第一根收涨当天确认，取回调里最低的收盘价)；
        # t2 = 收盘价比左右各 swing_low 根都低，右边那几根走完才确认 (T+2)
        "swing_mode": "rebound" if ex.get("swing_mode") == "rebound" else "t2",
        "swing_alert": bool(ex.get("swing_alert", False)),  # True = 跌破浮动 HL 只发 alert (记在交易上)，不离场；离场交给 SAR / EMA 死叉
        "combo": clean_combo(ex.get("combo")),
        # Supertrend(n, m) 在收盘价下面 (多头) 就继续持有，趋势类离场先不算 (网页 hold_st 同一套)；None = 不用
        # 跌破 EMA 确认离场：连续 days 天收盘 < EMA(n) 就在第 days 天收盘全部离场 (第一天只提醒，隔天收回去就继续拿)
        "ema_break": {"n": _int_in(ex["ema_break"].get("n", 20), 2, 250, 20), "days": _int_in(ex["ema_break"].get("days", 2), 1, 10, 2)}
                     if isinstance(ex.get("ema_break"), dict) else None,
        "hold_st": {"n": _int_in(ex["hold_st"].get("n", 3), 1, 200, 3), "m": _float_in(ex["hold_st"].get("m", 1.4), 0.1, 20, 1.4)}
                   if isinstance(ex.get("hold_st"), dict) else None,
    }


def clean_min_range(v):
    """{"days": 40, "rm": 0.05} → 同样格式；写错 / 没写 = None (网页 cleanMinRange 同一套)"""
    if not isinstance(v, dict):
        return None
    rm = _float_in(v.get("rm", 0), 0, 1e6, 0)
    return {"days": _int_in(v.get("days", 40), 2, 250, 40), "rm": rm} if rm > 0 else None


def narrow_days(close, mr):
    """每一根：最近 days 根 (含当天) 收盘价的最高 - 最低 ≤ rm → True (横盘太窄，不算信号)"""
    if not mr:
        return [False] * len(close)
    d, out = mr["days"], []
    for i in range(len(close)):
        w = close[max(0, i - d + 1):i + 1]
        out.append(max(w) - min(w) <= mr["rm"] + 1e-9)
    return out


def clean_strategy(st, fallback_name):
    """一套策略清洗一遍 → {name, match, min, spec, rules, compiled}；没有能用的条件返回 None"""
    if not isinstance(st, dict):
        return None
    rules = [r for r in (engine.clean_rule(x) for x in (st.get("rules") or [])) if r]
    compiled = engine.compile_rules(rules)
    if not any(err is None for _, _, err in compiled):
        return None
    match = st.get("match") if st.get("match") in ("any", "atleast") else "all"
    spec = engine.match_spec(match, st.get("min"))
    return {"name": str(st.get("name") or fallback_name)[:40], "match": match,
            "min": int(spec[8:]) if spec.startswith("atleast:") else 1, "spec": spec, "rules": rules, "compiled": compiled}


def load_strategy():
    """读 strategy.json → (策略, 说明)。出问题退回默认策略，不会让整个运行失败。
    旧写法 (最外层直接写 rules) = 一套策略；新写法 strategies = 多套"""
    raw, note = None, None
    try:
        with open(STRATEGY_FILE, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        note = "没有 strategy.json，用默认策略"
    except (OSError, ValueError) as e:
        note = f"strategy.json 读不了 ({e})，用默认策略"
    if raw is not None and not isinstance(raw, dict):
        note, raw = "strategy.json 格式不对 (最外层要是 { … })，用默认策略", None
    strat = raw if isinstance(raw, dict) else DEFAULT_STRATEGY
    listed = strat.get("strategies") if isinstance(strat.get("strategies"), list) else [strat]
    strategies, skipped, file_strategies = [], [], []
    for k, st in enumerate(listed):
        if isinstance(st, dict):
            fs = {"name": str(st.get("name") or f"策略 {k + 1}")[:40], "match": st.get("match") if st.get("match") in ("any", "atleast") else "all",
                  "rules": [r for r in (engine.clean_rule(x) for x in (st.get("rules") or [])) if r]}
            if fs["match"] == "atleast":
                fs["min"] = int(engine.match_spec("atleast", st.get("min"))[8:])
            if isinstance(st.get("markets"), list):
                fs["markets"] = [m for m in st["markets"] if m in MARKETS]
            file_strategies.append(fs)
        if isinstance(st, dict) and isinstance(st.get("markets"), list) and MARKET_ID not in st["markets"]:
            skipped.append(str(st.get("name") or f"策略 {k + 1}"))
            continue
        c = clean_strategy(st, f"策略 {k + 1}" if len(listed) > 1 else "后台策略")
        if c:
            strategies.append(c)
    if not strategies:
        if raw is not None:
            note = "strategy.json 里没有可以用的条件，用默认策略"
        strat = DEFAULT_STRATEGY
        strategies = [clean_strategy(DEFAULT_STRATEGY, "后台默认策略")]
        file_strategies = [{"name": "后台默认策略", "match": "all", "rules": strategies[0]["rules"]}]
    bad = [f"{s['name']}：{engine.rule_label(r)} ({err})" for s in strategies for r, _, err in s["compiled"] if err]
    if bad:
        note = (note + "；" if note else "") + "这些条件写错了、不参与筛选：" + "；".join(bad)
    if skipped:
        note = (note + "；" if note else "") + f"这个市场 ({MARKET_ID}) 不用：" + "、".join(skipped)
    cost = strat.get("cost_pct")
    cost = cost.get(MARKET_ID) if isinstance(cost, dict) else cost
    return {
        "name": " + ".join(s["name"] for s in strategies)[:80],
        "strategies": strategies,
        "file_strategies": file_strategies,
        "exit": clean_exit(strat.get("exit")),
        "cost": _float_in(cost, 0, 10, MKT["round_trip_cost_pct"]) if cost is not None else MKT["round_trip_cost_pct"],
        "position": _float_in(strat.get("position_rm", POSITION_DEFAULT), 100, 1e8, POSITION_DEFAULT),
        "slots": _int_in(strat.get("slots", SLOTS_DEFAULT), 0, 50, SLOTS_DEFAULT),
        # 模拟账户从哪天开始 (YYYY-MM-DD)；不写 = 账本建好那天 (= 从今天开始，之后出现的信号才买)
        "paper_start": strat["paper_start"] if isinstance(strat.get("paper_start"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", strat["paper_start"]) else None,
        "custom": raw is not None and strat is not DEFAULT_STRATEGY,
        # 后台信号 / 回测都不要这个价格以下的股票 (信号日收盘价)；0 = 不限
        "min_price": _float_in(strat.get("min_price", MIN_PRICE_DEFAULT), 0, 1e6, MIN_PRICE_DEFAULT),
        # 横盘太久的不要：最近 days 根收盘价的最高 - 最低 ≤ rm (当地货币) 就不算信号；不写 = 不限
        "min_range": clean_min_range(strat.get("min_range")),
        # 市值上限 (当地货币)：超过的股票不出后台信号、不进回测；可以按市场写 {"MY": 3000000000}，0 / 不写 = 不限
        "max_mcap": _float_in((strat.get("max_mcap") or {}).get(MARKET_ID, 0) if isinstance(strat.get("max_mcap"), dict)
                              else strat.get("max_mcap", 0), 0, 1e15, 0),
    }, note


STRATEGY, STRATEGY_NOTE = load_strategy()
for _s in STRATEGY["strategies"]:
    _s["labels"] = [engine.rule_label(r) for r, _, err in _s["compiled"] if not err]


def strategy_meta():
    """页面 #report-meta 里的后台策略 (网页内置模板、自定义回测、设为后台信号用)"""
    return {"name": STRATEGY["name"], "exit": STRATEGY["exit"], "cost": STRATEGY["cost"], "position": STRATEGY["position"],
            "sig": strategy_signature(), "paper_start": STRATEGY.get("paper_start"), "min_price": STRATEGY["min_price"], "max_mcap": STRATEGY["max_mcap"], "min_range": STRATEGY["min_range"],
            "slots": STRATEGY["slots"],
            "strategies": [{"name": s["name"], "match": s["match"], "min": s["min"], "rules": s["rules"]} for s in STRATEGY["strategies"]],
            "file_strategies": STRATEGY["file_strategies"]}


def exit_labels(ex):
    """离场规则的中文 + 英文说明 (页面上、日志里都用)"""
    out = []
    if ex["stop_pct"]:
        out.append(f"止损 -{ex['stop_pct']:g}% (Stop Loss)")
    if ex["swing_low"]:
        how = "回调后第一根收涨确认" if ex["swing_mode"] == "rebound" else f"左右 {ex['swing_low']} 根确认"
        out.append(f"收盘跌破最近回调低点 (收盘价，{how}，只往上移) (Trailing Stop)" + ("：只提醒不离场 (Alert only)" if ex["swing_alert"] else ""))
    if ex["combo"]:
        cb = ex["combo"]
        names = [x for x, on in ((f"收盘跌破 Supertrend({cb['st_n']},{cb['st_m']:g})", cb["st"]), ("SAR 转空", cb["sar"]),
                                 ("收盘跌破支撑 (最近更高低点)", cb["support"]), (f"放量抛售 (收跌、量 ≥ {cb['vol']:g} 倍均量)", cb["vol"]),
                                 (f"EMA{cb['emax_f']} < EMA{cb['emax_s']}", cb["emax"]),
                                 (f"收盘 < EMA{cb['ema']}" + (f" 连续 {cb['ema_days']} 天" if cb["ema_days"] > 1 else ""), cb["ema"])) if on]
        out.append(f"趋势健康检查：{' / '.join(names)}，坏掉 {cb['need']} 个就离场 (Trend Health Exit)")
    if ex["ema_break"]:
        out.append(f"收盘连续 {ex['ema_break']['days']} 天 < EMA{ex['ema_break']['n']} 全部离场 (第一天只提醒，隔天收回就继续拿) (EMA Break)")
    if ex["hold_st"]:
        out.append(f"Supertrend({ex['hold_st']['n']},{ex['hold_st']['m']:g}) 在价格下面就继续持有 (Supertrend Hold)")
    if ex["red_candle"]:
        out.append("跌破回调红K低点 (Pullback Red Candle)")
    if ex["max_risk"]:
        out.append(f"入场风险 > {ex['max_risk']:g}% 不进" + (f" (当天涨 ≥ {ex['surge_pct']:g}% 放宽到 {ex['max_risk_surge']:g}%)" if ex["max_risk_surge"] else "") + " (Max Entry Risk)")
    if ex["take_pct"] and ex["take_trail"]:
        out.append(f"涨到 +{ex['take_pct']:g}% 开始锁利润：之后趋势坏掉任何 1 个就止盈 (Trailing Take Profit)")
    elif ex["take_pct"]:
        out.append(f"止盈 +{ex['take_pct']:g}% (Take Profit)")
    if ex["prior_high"]:
        out.append("涨到历史高点 (Prior High)")
    if ex["resistance"]:
        out.append("涨到近期阻力 (Resistance)")
    if ex["sar"]:
        out.append("SAR 转空 (SAR Flip)")
    if ex["ema_cross"]:
        out.append(f"EMA{ex['ema_cross'][0]} 下穿 EMA{ex['ema_cross'][1]} (EMA Cross-down)")
    out.append(f"最多持有 {ex['max_hold']} 天 (Time Stop)" if ex["max_hold"] else "不限持有天数")
    return out


def match_text(st):
    return "任一满足" if st["match"] == "any" else f"至少满足 {st['min']} 条" if st["match"] == "atleast" else "全部满足"


def strategy_note_text():
    return "；".join(f"「{s['name']}」：{'、'.join(s['labels'])} ({match_text(s)})" for s in STRATEGY["strategies"])


def rule_tags(ctx, st):
    """信号卡片上的上榜理由 (st = 命中的那一套策略)：每条条件一个标签；"价格 比 价格"的条件顺便写高出多少 (占现价 %)，例如「当前价格 > EMA(20) +2.8%」"""
    tags = []
    for r, _, err in st["compiled"]:
        if err:
            continue
        label, extra = engine.rule_label(r), ""
        if "formula" not in r and not engine.is_bool_operand(r["a"]) and r["op"] in (">", "<", ">=", "<=") \
                and r["b"]["k"] != "num" and engine.OPERANDS[r["a"]["k"]][0] == "price" == engine.OPERANDS[r["b"]["k"]][0]:
            try:
                va = engine.eval_formula(engine.operand_formula(r["a"]), ctx)[-1]
                vb = engine.eval_formula(engine.operand_formula(r["b"]), ctx)[-1]
                if va and vb is not None:
                    extra = f" {pct_text((va - vb) / va * 100, 1)}"
            except (engine.FormulaError, TypeError, ZeroDivisionError, IndexError):
                pass
        tags.append(label + extra)
    return tags


# === 回测：后台策略过去 6 个月每一次信号之后的表现 ===
# 用每次运行本来就下载的 6 个月日线 (不多发请求)，价格跟 table.json 一样先取到 3 位小数 → 跟网页「回测」同一份数据、同一套算法
# (report.js runBacktest，改的话两边一起改)：
#   第 i 天收盘时条件成立 → 信号；隔天 (i+1) 开盘价计入；之后每天收盘检查离场规则 (strategy.json 的 exit)，
#   哪一个先发生就按那天收盘价结算；同一支股票一笔还没结算时的新信号不重复算。收益扣来回交易成本。
# 另外按固定天数 (5 / 10 / 20 天) 看信号之后的涨跌，跟"同期任意一天买进"的平均比 (看信号有没有比随便买好)。
# 统计按月份分：上一个完整月份 = 基准，本月到今天另外算 (例如 10/15 看：9/1~9/30 + 10/1~10/15)。
# ⚠️ 只统计今天进报告的股票 (成交量达标)，有幸存者偏差；历史统计不代表未来。
BT_HORIZONS = (5, 10, 20)
BT_START = 25             # 前 25 根K线当暖身 (指标还没算出来)，从第 26 根开始找信号
BT_RECENT_BARS = 20       # "最近信号"列出最近 20 个交易日里出现过的信号
BT_RECENT_SHOW = 10       # 先显示 10 条，其余按「显示全部」(CSS .bt-recent:not(.all) 藏起来)
BT_DIST_EDGES = (-10, -5, 0, 5, 10)  # 收益分布: < -10%、-10~-5、-5~0、0~5、5~10、> 10%
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"
EXIT_REASON_LABELS = {  # (中文, 英文)；网页 report.js EXIT_REASONS 同一份
    "stop": ("止损", "Stop Loss"), "swing": ("跌破回调低点", "Trailing Stop"), "red": ("回调红K", "Pullback Red Candle"),
    "sar": ("SAR 转空", "SAR Flip"), "combo": ("趋势转坏", "Trend Health Exit"), "emab": ("跌破 EMA 确认", "EMA Break"), "ema": ("EMA 死叉", "EMA Cross-down"), "take": ("止盈", "Take Profit"),
    "high": ("历史高点", "Prior High"), "res": ("近期阻力", "Resistance"), "time": ("满期", "Time Stop"), "open": ("持有中", "Open"),
}


def df_to_bars(df):
    """跟 compact_bars 一样的取法 (去掉空行、价格取到 3 位小数)，网页 table.json 解出来的就是这一份"""
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    bars = [{"open": round(float(o) * 1000) / 1000, "high": round(float(h) * 1000) / 1000,
             "low": round(float(lo) * 1000) / 1000, "close": round(float(c) * 1000) / 1000,
             "volume": int(v) if pd.notna(v) else 0}
            for o, h, lo, c, v in zip(df["Open"], df["High"], df["Low"], df["Close"], df["Volume"])]
    return bars, [d.strftime("%Y-%m-%d") for d in df.index]


def trail_levels(close, mode, k):
    """每一根收盘时已经确认的「最近一次回调低点」(用收盘价，网页 trailLevels 同一套)：
    rebound (回调日)：收盘比前一根低 = 回调中，回调里最低的收盘价就是回调低点；之后第一根收盘比前一根高的那天确认。
    t2：收盘价比左边 k 根都低、不高于右边 k 根的那一根，右边 k 根走完才确认。
    入场风险 = 进场价到这条线；持有中每确认一次更高的回调低点，止损就往上移 (浮动止盈)"""
    n = len(close)
    out = [None] * n
    level = None
    if mode == "rebound":
        low = None
        for i in range(1, n):
            if close[i] < close[i - 1]:
                low = close[i] if low is None else min(low, close[i])
            elif close[i] > close[i - 1] and low is not None:
                level, low = low, None
            out[i] = level
        return out
    piv = pivot_lows(close, k)
    for i in range(n):
        if i - k >= 0 and piv[i - k]:
            level = close[i - k]
        out[i] = level
    return out


def pivot_lows(low, k):
    """波段低点: 比左边 k 根都低、不高于右边 k 根的那一根 (要等右边 k 根走完才确认)"""
    n = len(low)
    out = [False] * n
    for p in range(k, n - k):
        if all(low[p] < low[q] for q in range(p - k, p)) and all(low[p] <= low[q] for q in range(p + 1, p + k + 1)):
            out[p] = True
    return out


def pivot_highs(high, k):
    """波段高点: 比左边 k 根都高、不低于右边 k 根的那一根 (pivot_lows 反过来)"""
    n = len(high)
    out = [False] * n
    for p in range(k, n - k):
        if all(high[p] > high[q] for q in range(p - k, p)) and all(high[p] >= high[q] for q in range(p + 1, p + k + 1)):
            out[p] = True
    return out


def exit_series(bars, ex, ctx):
    """回测要用的序列 (SAR、两条 EMA、波段低点 / 高点)"""
    c = [b["close"] for b in bars]
    return {
        "sar": engine.series_psar(ctx.series["high"], ctx.series["low"], ctx.series["close"]),
        "ema_f": engine.series_ema(c, ex["ema_cross"][0]) if ex["ema_cross"] else None,
        "ema_s": engine.series_ema(c, ex["ema_cross"][1]) if ex["ema_cross"] else None,
        "ema_combo": engine.series_ema(c, ex["combo"]["ema"]) if ex["combo"] and ex["combo"]["ema"] else None,
        "combo_st": engine.series_supertrend(ctx.series["high"], ctx.series["low"], ctx.series["close"], ex["combo"]["st_m"], ex["combo"]["st_n"])
                    if ex["combo"] and ex["combo"]["st"] else None,
        "combo_ef": engine.series_ema(c, ex["combo"]["emax_f"]) if ex["combo"] and ex["combo"]["emax"] else None,
        "combo_es": engine.series_ema(c, ex["combo"]["emax_s"]) if ex["combo"] and ex["combo"]["emax"] else None,
        "ema_break": engine.series_ema(c, ex["ema_break"]["n"]) if ex["ema_break"] else None,
        "st_hold": engine.series_supertrend(ctx.series["high"], ctx.series["low"], ctx.series["close"], ex["hold_st"]["m"], ex["hold_st"]["n"])
                   if ex["hold_st"] else None,
        "trail": trail_levels(c, ex["swing_mode"], ex["swing_low"] or HL_K_DEFAULT),  # 回调低点 (收盘价)：入场风险 + 浮动止损
        "phi": pivot_highs([b["high"] for b in bars], RES_K) if ex["resistance"] else None,
    }


def red_candle_low(o, c, lo, i):
    """回调红K：第 i 天 (信号日) 之前 RED_LOOKBACK 根里最近的一根红K (收盘 < 开盘) 的最低价，没有返回 None"""
    for r in range(i - 1, max(i - RED_LOOKBACK, 0) - 1, -1):
        if c[r] < o[r]:
            return lo[r]
    return None


def exit_targets(h, phi, i, entry_px, ex):
    """止盈目标 (都要在计入价上面才算数)：历史高点 = 信号日之前的最高价 (回测数据最多约 6 个月)；
    近期阻力 = 信号日前 RES_LOOKBACK 根里已经确认的波段高点，在计入价上面、离现在最近的那一个"""
    high_t = res_t = None
    if ex["prior_high"] and i > 0:
        m = max(h[:i])
        high_t = m if m > entry_px else None
    if ex["resistance"] and phi:
        for p in range(i - RES_K, max(i - RES_LOOKBACK, 0) - 1, -1):
            if phi[p] and h[p] > entry_px:
                res_t = h[p]
                break
    return high_t, res_t


def latest_pivot(piv, k, upto):
    """到第 upto 根为止已经确认 (p + k <= upto) 的最近一个波段低点位置，没有返回 None"""
    for p in range(min(upto - k, len(piv) - 1), -1, -1):
        if piv[p]:
            return p
    return None


def _r(v, d=2):
    """四舍五入跟网页 (JS toFixed) 一样：按二进制的精确值，正好一半往绝对值大的那边 (Python round 是银行家舍入，会差 0.1)；-0 变 0"""
    return None if v is None else engine.js_round(v, d) + 0.0


def rel_volume_at(v, i):
    """第 i 天的相对量 = 当天成交量 ÷ 前 RVOL_LEN 天平均 (满仓时排先后用；天数不够 / 平均是 0 → 0)"""
    if i < RVOL_LEN:
        return 0.0
    avg = sum(v[i - RVOL_LEN:i]) / RVOL_LEN
    return v[i] / avg if avg > 0 else 0.0


def backtest_stock(bars, dates, entry, ex, cost, series, every_signal=False, rmask=None):
    """一支股票的模拟交易 + 同期基准。返回 {"trades": [...], "base": {天数: [收益总和, 次数, 上涨次数]}}
    entry[i] = 第 i 天哪几套策略命中 (位元，0 = 没有)。every_signal = True：每个信号日都算一笔 (账户模式，
    后面 portfolio_trades 再按仓位数挑)；False：这支股票一笔没结算前的新信号不算 (不限仓位)。
    rmask[i] = 第 i 天哪几条条件成立 (位元，只有一套策略时才有)，记在每笔的 rm 上"""
    n = len(bars)
    out = {"trades": [], "base": {h: [0.0, 0, 0] for h in BT_HORIZONS}, "from": dates[BT_START] if n > BT_START else None}
    if n < BT_START + 2:
        return out
    o = [b["open"] for b in bars]
    h = [b["high"] for b in bars]
    lo = [b["low"] for b in bars]
    c = [b["close"] for b in bars]
    v = [b["volume"] for b in bars]
    sar, ema_f, ema_s, trail, phi = series["sar"], series["ema_f"], series["ema_s"], series["trail"], series.get("phi")
    combo, ema_c, st_hold = ex["combo"], series.get("ema_combo"), series.get("st_hold")
    cst, cef, ces = series.get("combo_st"), series.get("combo_ef"), series.get("combo_es")
    ema_b, eb = series.get("ema_break"), ex["ema_break"]

    def below(ema, j, days):
        """收盘 < EMA 连续 days 天 (含第 j 天)"""
        return all(q >= 0 and ema[q] is not None and c[q] < ema[q] for q in range(j - days + 1, j + 1))
    def bull(i):
        return sar[i] is not None and engine.js_round(c[i], 3) > engine.js_round(sar[i], 3)

    cl = ex["entry_close"]
    for i in range(BT_START, n - 1):
        entry_px = c[i] if cl else o[i + 1]
        if not entry_px or entry_px <= 0:
            continue
        for hz in BT_HORIZONS:
            j = i + hz
            if j < n:
                r = (c[j] / entry_px - 1) * 100
                b = out["base"][hz]
                b[0] += r
                b[1] += 1
                b[2] += r > 0

    i = BT_START
    while i < (n if cl else n - 1):  # 隔天开盘进场：最后一天的信号还没有"隔天开盘"，不算进回测；收盘价进场：今天的信号也算
        if not entry[i] or not (c[i] if cl else o[i + 1]) or (c[i] if cl else o[i + 1]) <= 0:
            i += 1
            continue
        e = i if cl else i + 1
        entry_px = c[e] if cl else o[e]
        swing = trail[i]  # 信号日收盘时最近一次回调低点 (收盘价)
        if swing is not None and swing >= entry_px:  # 已经在进场价上面 = 不能当止损
            swing = None
        red = red_candle_low(o, c, lo, i) if ex["red_candle"] else None
        high_t, res_t = exit_targets(h, phi, i, entry_px, ex)
        # 入场风险：计入价到最近一次回调低点 (HL)；没有 HL (或在计入价上面) 才看其他离场线里最近的一条
        stops = [x for x in (red, sar[i] if ex["sar"] and sar[i] is not None else None,
                             entry_px * (1 - ex["stop_pct"] / 100) if ex["stop_pct"] else None) if x is not None and x < entry_px]
        risk_line = swing if swing is not None and swing < entry_px else max(stops) if stops else None
        risk = (entry_px - risk_line) / entry_px * 100 if risk_line is not None else None
        cap = ex["max_risk"]
        if cap and ex["max_risk_surge"] and i > 0 and c[i - 1] and (c[i] / c[i - 1] - 1) * 100 >= ex["surge_pct"]:
            cap = max(cap, ex["max_risk_surge"])  # 一天暴涨：回调低点离得远，风险上限放宽
        if cap and risk is not None and risk > cap:  # 风险太大：这个信号不进
            i += 1
            continue
        hi, low_ = (entry_px, entry_px) if cl else (h[e], lo[e])
        j, reason, alert, exit_hits = e, "open", None, None
        armed = False  # 已经涨到 take_pct (锁利润模式)
        while j < n:
            if cl and j == e:  # 收盘价进场：进场那天不检查离场，从隔天起
                if e == n - 1:
                    break
                j += 1
            hi, low_ = max(hi, h[j]), min(low_, lo[j])
            if trail[j] is not None and (swing is None or trail[j] > swing) and trail[j] < c[j]:
                swing = trail[j]  # 新确认的回调低点更高 → 止损往上移 (浮动止盈)，只升不降
            hits = []
            if combo:  # 趋势健康检查 (按顺序)，坏掉的同时有 need 个就离场
                if combo["st"] and cst[j] is not None and c[j] < cst[j]:
                    hits.append("Supertrend")
                if combo["sar"] and sar[j] is not None and not bull(j):
                    hits.append("SAR")
                if combo["support"] and swing is not None and c[j] < swing:
                    hits.append("支撑")
                if combo["vol"] and j >= 20 and c[j] < c[j - 1]:
                    avg = sum(v[j - 20:j]) / 20
                    if avg > 0 and v[j] >= combo["vol"] * avg:
                        hits.append("放量抛售")
                if combo["emax"] and cef[j] is not None and ces[j] is not None and cef[j] < ces[j]:
                    hits.append(f"EMA{combo['emax_f']}<{combo['emax_s']}")
                if combo["ema"] and below(ema_c, j, combo["ema_days"]):
                    hits.append(f"EMA{combo['ema']}")
            # Supertrend 护航：还在收盘价下面 (多头) 就继续拿，趋势类离场 (组合 / 回调低点 / 红K / SAR / EMA 死叉) 先不算
            guard = st_hold is not None and st_hold[j] is not None and st_hold[j] < c[j]
            if ex["stop_pct"] and c[j] <= entry_px * (1 - ex["stop_pct"] / 100):
                reason = "stop"
            elif eb and below(ema_b, j, eb["days"]):  # 跌破 EMA 连续 days 天：全部离场 (不受 Supertrend 护航影响)
                reason = "emab"
            elif armed and (hits if combo else swing is not None and c[j] < swing):  # 锁利润：趋势坏掉任何 1 个就止盈
                reason, exit_hits = "take", hits or None
            elif not guard and combo and len(hits) >= combo["need"]:
                reason, exit_hits = "combo", hits
            elif not guard and ex["swing_low"] and swing is not None and c[j] < swing and not ex["swing_alert"]:
                reason = "swing"
            elif not guard and red is not None and c[j] < red:
                reason = "red"
            elif not guard and ex["sar"] and bull(j - 1) and not bull(j):
                reason = "sar"
            elif (not guard and ex["ema_cross"] and j >= 1 and None not in (ema_f[j], ema_s[j], ema_f[j - 1], ema_s[j - 1])
                  and ema_f[j] < ema_s[j] and ema_f[j - 1] >= ema_s[j - 1]):
                reason = "ema"
            elif ex["take_pct"] and not ex["take_trail"] and c[j] >= entry_px * (1 + ex["take_pct"] / 100):
                reason = "take"
            elif high_t is not None and c[j] >= high_t:
                reason = "high"
            elif res_t is not None and c[j] >= res_t:
                reason = "res"
            elif ex["max_hold"] and j - e + (0 if cl else 1) >= ex["max_hold"]:
                reason = "time"
            if eb and reason == "open" and alert is None and ema_b[j] is not None and c[j] < ema_b[j]:
                alert = {"date": dates[j], "price": c[j], "ema": _r(ema_b[j], 4), "hits": [f"EMA{eb['n']} 第 1 天"]}  # 先提醒，隔天收回就继续拿
            if combo and hits and reason == "open" and alert is None:  # 还不够离场，先提醒
                alert = {"date": dates[j], "price": c[j], "hl": swing, "hits": hits}
            if ex["swing_alert"] and ex["swing_low"] and swing is not None and c[j] < swing and alert is None:
                alert = {"date": dates[j], "price": c[j], "hl": swing}  # 跌破最近回调低点：提醒，等 SAR / EMA 确认才离场
            if ex["take_trail"] and ex["take_pct"] and c[j] >= entry_px * (1 + ex["take_pct"] / 100):
                armed = True  # 今天收盘到了目标：明天起趋势坏掉任何 1 个就止盈
            if reason != "open" or j == n - 1:
                break
            j += 1
        horizons = {}
        for hz in BT_HORIZONS:
            q = e + hz - (0 if cl else 1)
            horizons[hz] = _r((c[q] / entry_px - 1) * 100) if q < n else None
        ret = (c[j] / entry_px - 1) * 100
        out["trades"].append({
            "sig": dates[i], "sig_ago": n - 1 - i, "entry_date": dates[e], "entry": entry_px, "exit": c[j], "exit_date": dates[j],
            "days": j - e + (0 if cl else 1), "reason": reason, "ret": _r(ret), "net": _r(ret - cost),
            "mfe": _r((hi / entry_px - 1) * 100), "mae": _r((low_ / entry_px - 1) * 100),
            "risk": _r(risk) if risk else None, "stop": _r(swing, 4) if swing is not None else None, "alert": alert, "hits": exit_hits, "h": horizons, "strats": entry[i], "rm": rmask[i] if rmask else None, "rvol": _r(rel_volume_at(v, i), 4),
            "fresh": 1 if i == 0 or not entry[i - 1] else 0,  # 新出现的信号 (前一天还没有)；满仓跳过只数这种
        })
        i = i + 1 if every_signal else j + 1
    return out


def portfolio_trades(trades, slots, prior=()):
    """账户模式 (网页 portfolioTrades 同一套)：最多同时持有 slots 笔。按进场日排，同一天相对量高的先、再按代码；
    同一支股票还拿着就不重复买；满了就跳过 (等止盈 / 止损结算后，隔天起才有空位)。返回 (买进的, 满仓跳过几个)"""
    held, taken, skipped = list(prior), [], 0  # prior = 账本里已经买进的 (占着仓位)，只挑 trades 里新的
    for t in sorted(trades, key=lambda t: (t["entry_date"], -t["rvol"], t.get("code", ""))):
        held = [x for x in held if x["reason"] == "open" or x["exit_date"] >= t["entry_date"]]
        if any(x.get("code") == t.get("code") for x in held):
            continue
        if len(held) >= slots:
            skipped += t.get("fresh", 1)  # 条件连续几天成立只算一次
            continue
        held.append(t)
        taken.append(t)
    return taken, skipped


def _median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def max_slots(trades):
    """同时最多持有几笔 (进场日到离场日都算占着一笔，持有中的算到最后一天)"""
    events = sorted([(t["entry_date"], 0) for t in trades] + [(t["exit_date"], 1) for t in trades])  # 同一天先进后出
    cur = top = 0
    for _, kind in events:
        cur += 1 if kind == 0 else -1
        top = max(top, cur)
    return top


def trade_stats(trades, cap_slots=0):
    """一组交易的统计 (网页 tradeStats 同一套)：已结算的算胜率等，持有中的另外给浮动平均。
    金额：每笔同样本金 (1 笔 = 100 点，乘上每笔金额 / 100 就是 RM)；本金 = 同时最多持有几笔 × 每笔金额，
    最大回撤 % = 本金加上已结算的盈亏，从最高点往下掉最多的百分比 (跟每笔金额多少无关)"""
    closed = [t for t in trades if t["reason"] != "open"]
    opened = [t for t in trades if t["reason"] == "open"]
    nets = [t["net"] for t in closed]
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x <= 0]
    streak = max_streak = 0
    equity = peak = mdd = 0.0
    day_net = {}
    for t in sorted(closed, key=lambda t: (t["exit_date"], t["sig"], t.get("code", ""))):  # 同一天结算的按代码排 (网页同一个顺序)
        streak = streak + 1 if t["net"] <= 0 else 0
        max_streak = max(max_streak, streak)
        day_net[t["exit_date"]] = day_net.get(t["exit_date"], 0.0) + t["net"]
    # 最大回撤看每天收盘后的累计 (同一天结算的几笔一起算)，跟网页「图表」里的累计收益曲线同一条
    peak_open = max_slots(trades)
    slots = cap_slots or peak_open  # 本金按几笔算：账户模式 = 仓位数，不限仓位 = 实际最多同时持有几笔
    base = 100.0 * slots
    mdd_pct = 0.0
    for d in day_net:  # 按上面排好的顺序加进去的，日期已经由小到大
        equity += day_net[d]
        peak = max(peak, equity)
        mdd = min(mdd, equity - peak)
        if base + peak > 0:
            mdd_pct = min(mdd_pct, (equity - peak) / (base + peak) * 100)
    mean = sum(nets) / len(nets) if nets else None
    sd = (sum((x - mean) ** 2 for x in nets) / (len(nets) - 1)) ** 0.5 if len(nets) > 1 else None
    risks = [t["risk"] for t in closed if t["risk"]]
    rs = [t["net"] / t["risk"] for t in closed if t["risk"]]
    exits = {}
    for t in closed:
        exits[t["reason"]] = exits.get(t["reason"], 0) + 1
    return {
        "n": len(trades), "closed": len(closed), "open": len(opened),
        "open_avg": _r(sum(t["ret"] for t in opened) / len(opened)) if opened else None,
        "win_rate": _r(len(wins) / len(nets) * 100, 1) if nets else None,
        "avg": _r(mean), "median": _r(_median(nets)),
        "avg_win": _r(sum(wins) / len(wins)) if wins else None,
        "avg_loss": _r(sum(losses) / len(losses)) if losses else None,
        "payoff": _r((sum(wins) / len(wins)) / abs(sum(losses) / len(losses))) if wins and losses and sum(losses) else None,
        "pf": _r(sum(wins) / abs(sum(losses))) if wins and losses and sum(losses) else None,
        "avg_days": _r(sum(t["days"] for t in closed) / len(closed), 1) if closed else None,
        "best": _r(max(nets)) if nets else None, "worst": _r(min(nets)) if nets else None,
        "max_streak": max_streak, "mdd": _r(mdd) if nets else None,
        "mdd_pct": _r(mdd_pct) if nets else None, "slots": slots, "peak_open": peak_open, "total": _r(sum(nets)) if nets else None,
        "sqn": _r(math.sqrt(min(len(nets), 100)) * mean / sd) if sd else None,
        "mfe_median": _r(_median([t["mfe"] for t in closed])) if closed else None,
        "mae_median": _r(_median([t["mae"] for t in closed])) if closed else None,
        "risk_median": _r(_median(risks)) if risks else None,
        "avg_r": _r(sum(rs) / len(rs)) if rs else None,
        "exits": exits,
    }


def month_windows(last_day):
    """上一个完整月份 + 本月到今天 + 两段合计 (例如 10/15 → 9/1~9/30、10/1~10/15、9/1~10/15)"""
    y, m, _ = (int(x) for x in last_day.split("-"))
    py, pm = (y, m - 1) if m > 1 else (y - 1, 12)
    prev_start = f"{py:04d}-{pm:02d}-01"
    prev_end = f"{py:04d}-{pm:02d}-{calendar.monthrange(py, pm)[1]:02d}"
    cur_start = f"{y:04d}-{m:02d}-01"
    # "9 月" 中间是不换行空格：手机上表头挤的时候整个 "9 月" 一起换到下一行
    return [("prev", f"上个月 {pm}\u00a0月", prev_start, prev_end), ("cur", f"本月至今 {m}\u00a0月", cur_start, last_day),
            ("both", "合计", prev_start, last_day)]


def numpy_busday(a, b):
    import numpy as np
    return np.busday_count(a, b)


LEDGER_PATH = os.path.join(DOCS_DIR, "backtest_ledger.json")
# 账本里有三本账 (网页 ledgerBacktest 读同一份)：
#   trades = 账户 (最多同时 slots 笔)，从手上最早的日线开始回测；
#   every  = 策略整体 (每个信号都买，同一支还拿着不重复买) —— 看信号本身好不好，不受仓位影响；
#   paper  = 模拟账户：从 start 那天起才开始买 (默认账本建好那天 = 今天)，之前的信号一概不算；「持有中」= 这个账户真的买进、还没卖的
LEDGER_VERSION = 2


def strategy_signature():
    """账本对应的策略指纹：进场条件、离场规则、成本、仓位数任何一样改了，账本就重新从头建 (只改每笔金额不算)"""
    body = json.dumps({"s": [(s["match"], s["min"], s["rules"]) for s in STRATEGY["strategies"]], "e": STRATEGY["exit"],
                       "c": STRATEGY["cost"], "n": STRATEGY["slots"], "p": STRATEGY["min_price"], "mc": STRATEGY["max_mcap"], "r": STRATEGY["min_range"]}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]


def load_ledger():
    try:
        with open(LEDGER_PATH, encoding="utf-8") as f:
            led = json.load(f)
        if led.get("v") == LEDGER_VERSION and led.get("sig") == strategy_signature() and isinstance(led.get("trades"), list):
            for t in led["trades"] + led["every"] + led["paper"]["trades"]:
                t["h"] = {int(k): x for k, x in (t.get("h") or {}).items()}
            led["base"] = {int(k): v for k, v in led["base"].items()}
            return led
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def advance_book(book, raw, cap, since, admit=None):
    """一本账往前走一天：持有中的按今天的日线重算 (结算了就定下来)，再按仓位数加进 since 之后才出现的信号。
    admit = 可以收进来的信号 (默认 raw)：盘中跑的时候不收今天的 (收盘前可能消失)。
    返回 (新的账, 这次新出现的信号, 满仓跳过几个)"""
    by_key = {(t["code"], t["sig"]): t for t in raw}
    book = [by_key.get((t["code"], t["sig"]), t) if t["reason"] == "open" else t for t in book]
    seen = {(t["code"], t["sig"]) for t in book}
    new = [t for t in (raw if admit is None else admit) if (t["code"], t["sig"]) not in seen and t["sig"] > since]
    taken, skipped = portfolio_trades(new, cap, prior=book)
    return book + taken, new, skipped


def held_symbols_missing(led, raw):
    """账本里还拿着、但今天没进报告 (例如成交量掉到门槛以下) 的股票代码 → 另外抓日线继续追踪"""
    have = {t["code"] for t in raw}
    out = {}
    for t in led["trades"] + led["every"] + led["paper"]["trades"]:
        if t["reason"] == "open" and t["code"] not in have:
            out[t["code"]] = t.get("sym") or (t["code"] + ".KL" if MARKET_ID == "MY" else t["code"])
    return out


def summarize_backtest(stocks):
    """回测统计。数字来自「账本」(docs/backtest_ledger.json)，不是每天拿当天报告里的股票重算：
    第一次 (或策略改了) 用手上的日线建账本；之后只会 ① 让持有中的交易继续走 / 结算 ② 加进账本建好之后新出现的信号 (按仓位数挑)。
    已经结算的交易、以及后来才进报告的股票的旧信号，都不会再改动 → 统计数字只在有新交易 / 持有的交易结算时才变。"""
    raw, base = [], {h: [0.0, 0, 0] for h in BT_HORIZONS}
    first_day = last_day = None
    for st in stocks:
        data = st.get("data")
        bt = data and data.get("backtest")
        if not bt:
            continue
        if bt.get("from"):
            first_day = min(first_day or bt["from"], bt["from"])
        for hz, (tot, cnt, win) in bt["base"].items():
            base[hz][0] += tot
            base[hz][1] += cnt
            base[hz][2] += win
        for t in bt["trades"]:
            raw.append(dict(t, code=st["symbol"].split(".")[0], name=st["name"], sym=st["symbol"]))
        if data.get("last_date"):
            last_day = max(last_day or data["last_date"], data["last_date"])
    if not last_day:
        return None
    slots = STRATEGY["slots"]
    cap = slots or 10 ** 6
    led = load_ledger()
    if led is not None:  # 还拿着、今天却没进报告的股票：另外抓日线 (不看成交量门槛)，持仓才不会停在某一天
        for code, sym in held_symbols_missing(led, raw).items():
            try:
                data = get_stock_data(sym, check_volume=False)
                for t in (data or {}).get("backtest", {}).get("trades", []):
                    raw.append(dict(t, code=code, name=next((x["name"] for x in led["trades"] + led["every"] + led["paper"]["trades"]
                                                             if x["code"] == code), code), sym=sym))
            except Exception as e:  # 抓不到就先停在上一次的状态
                print(f"⚠️ 持仓 {sym} 补抓失败 ({type(e).__name__}: {e})")
    start = STRATEGY["paper_start"]
    # 新信号只收「已经收盘」的日子：盘中跑的时候今天这根日线还没收完，今天的信号收盘前可能消失，等收盘后那一次再收。
    # (11/10 修：以前 since = 最新日线日期，每天第一次盘中跑完就把 since 推到今天，收盘才出现的信号永远进不了账本，
    # 9/30 以后账本一直没加新信号) admitted = 已经收过信号的最后一个收盘日
    now = datetime.now(LOCAL_TZ)
    today = now.strftime("%Y-%m-%d")
    live = market_state(now) == "live"
    admit = [t for t in raw if not (live and t["sig"] >= today)]
    if led is None:  # 建账本：手上所有日线里的信号一次收进来
        taken, skipped = portfolio_trades(raw, cap)
        start = start or last_day
        led = {"v": LEDGER_VERSION, "sig": strategy_signature(), "from": first_day, "base": base, "trades": taken,
               "signals": sum(t.get("fresh", 1) for t in raw), "skipped": skipped,
               "every": portfolio_trades(admit, 10 ** 6)[0],
               "paper": {"start": start, "trades": portfolio_trades([t for t in admit if t["sig"] >= start], cap)[0]}}
        since = None
    else:
        # 旧账本没有 admitted：从账本里最后一个信号日之后补收 (把 9/30 以后漏掉的信号补回来)
        since = led.get("admitted") or max((t["sig"] for t in led["every"]), default=led["last"])
        led["trades"], new, skipped = advance_book(led["trades"], raw, cap, since, admit)  # 只收账本建好以后才出现的信号
        led["signals"] += sum(t.get("fresh", 1) for t in new)
        led["skipped"] += skipped
        led["every"] = advance_book(led["every"], raw, 10 ** 6, since, admit)[0]
        paper = led["paper"]
        if start and start != paper["start"]:  # strategy.json 改了开始日：用手上的日线从那天重算
            paper.update(start=start, trades=portfolio_trades([t for t in admit if t["sig"] >= start], cap)[0])
        else:
            paper["trades"] = advance_book(paper["trades"], [t for t in raw if t["sig"] >= paper["start"]], cap, since,
                                           [t for t in admit if t["sig"] >= paper["start"]])[0]
    closed_day = last_day if not (live and last_day >= today) else None
    led["admitted"] = max(filter(None, [closed_day, since, led.get("admitted")]), default=last_day)
    led["last"] = max(last_day, led.get("last") or last_day)
    last_day = led["last"]
    for t in led["trades"] + led["every"] + led["paper"]["trades"]:  # 距今几个交易日 (周末以外的休市日不扣，够用)
        t["sig_ago"] = int(numpy_busday(t["sig"], last_day))
    try:
        os.makedirs(os.path.dirname(LEDGER_PATH) or ".", exist_ok=True)
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(led, f, ensure_ascii=False, separators=(",", ":"))
    except OSError as e:
        print(f"⚠️ 回测账本写不了 ({e})")
    trades, base, first_day = led["trades"], led["base"], led["from"]
    n_stocks = len({t["code"] for t in trades})
    n_signals, skipped = led["signals"], led["skipped"]
    horizons = []
    for hz in BT_HORIZONS:
        rs = [t["h"][hz] for t in trades if t["h"].get(hz) is not None]
        tot, cnt, win = base[hz]
        horizons.append({
            "h": hz, "n": len(rs), "avg": _r(sum(rs) / len(rs)) if rs else None, "median": _r(_median(rs)) if rs else None,
            "win": _r(sum(1 for r in rs if r > 0) / len(rs) * 100, 1) if rs else None,
            "base_avg": _r(tot / cnt) if cnt else None, "base_win": _r(win / cnt * 100, 1) if cnt else None,
        })
    dist = [0] * (len(BT_DIST_EDGES) + 1)
    for t in trades:
        if t["reason"] != "open":
            dist[sum(1 for edge in BT_DIST_EDGES if t["net"] >= edge)] += 1
    windows = [dict(key=key, label=label, start=a, end=b, **trade_stats([t for t in trades if a <= t["sig"] <= b], slots))
               for key, label, a, b in month_windows(last_day)]
    months = {}
    for t in trades:
        months.setdefault(t["sig"][:7], []).append(t)
    monthly = [dict(month=mth, **trade_stats(ts, slots)) for mth, ts in sorted(months.items())]
    return {
        "stocks": n_stocks, "from": first_day, "to": last_day, "cost": STRATEGY["cost"], "position": STRATEGY["position"],
        "slots": slots, "signals": n_signals, "skipped": skipped, "sig": led["sig"],
        "name": STRATEGY["name"], "strategies": [st["name"] for st in STRATEGY["strategies"]], "exit": STRATEGY["exit"],
        "all": trade_stats(trades, slots), "windows": windows, "monthly": monthly, "horizons": horizons, "dist": dist,
        "every": trade_stats(led["every"]),  # 策略整体：每个信号都买 (不受仓位限制)
        "paper": {"start": led["paper"]["start"], "stats": trade_stats(led["paper"]["trades"], slots),
                  "trades": sorted(led["paper"]["trades"], key=lambda t: (t["entry_date"], t["code"]), reverse=True)},
        "recent": sorted((t for t in trades if t["sig_ago"] <= BT_RECENT_BARS), key=lambda t: (t["sig_ago"], -t["ret"]))[:40],
        "follow": follow_items(raw),
    }


FOLLOW_OPEN_BARS = 20  # 还拿着的：信号在这么多根 K 线以内才列出来
FOLLOW_DONE_BARS = 3   # 已经离场的：最近这么多根 K 线以内离场才列出来
FOLLOW_NEAR_PCT = 3    # 现价离止损线不到这个 % = 接近风险线


def follow_items(raw):
    """首页「今天关注」用：以前出现过信号的股票现在怎么样 (今天新出现的信号另外列)。
    每支股票取最近一次信号：还拿着 = 持续 (离止损线近 / 已有趋势提醒 = 接近风险线)；刚离场 = 条件失效"""
    latest = {}
    for t in raw:
        if t["sig_ago"] < 1:
            continue
        if t["reason"] == "open":
            if t["sig_ago"] > FOLLOW_OPEN_BARS:
                continue
        elif t["sig_ago"] - t["days"] >= FOLLOW_DONE_BARS:
            continue
        if t["code"] not in latest or t["sig_ago"] < latest[t["code"]]["sig_ago"]:
            latest[t["code"]] = t
    out = []
    for t in latest.values():
        last, stop = t["exit"], t.get("stop")
        dist = (last - stop) / last * 100 if stop is not None and last else None
        alert_hits = (t.get("alert") or {}).get("hits")
        if t["reason"] != "open":
            status = "out"
        elif alert_hits or (dist is not None and dist <= FOLLOW_NEAR_PCT):
            status = "near"
        else:
            status = "hold"
        out.append({"code": t["code"], "name": t["name"], "status": status, "sig": t["sig"], "ago": t["sig_ago"], "entry": t["entry"], "last": last,
                    "ret": t["ret"], "days": t["days"], "stop": stop, "dist": _r(dist, 1) if dist is not None else None,
                    "reason": t["reason"], "exit_date": t["exit_date"] if t["reason"] != "open" else None,
                    "hits": t.get("hits") or alert_hits or None})
    return sorted(out, key=lambda x: (("near", "hold", "out").index(x["status"]), x["ago"], x["code"]))


# === 3. 获取数据并计算指标 ===
def get_stock_data(symbol, retries=1, check_volume=True):
    # retries=1: 并发抓取时个别请求偶尔会被 Yahoo Finance 短暂拒绝/超时，失败先重试一次再放弃，
    # 避免因为网络抖动而把本来有效的股票直接判定为"无数据"。
    for attempt in range(retries + 1):
        try:
            stock = yf.Ticker(symbol)
            # 获取过去 6 个月的数据以计算均线
            df = stock.history(period="6mo")

            if df is None or df.empty:
                print(f"没有数据: {symbol}")
                return None

            # 成交量门槛放在算指标之前：实测 1070 支里约 3/4 会因为成交量不足被丢掉，
            # 以前是先把 RSI/SMA/EMA/PSAR/T3 全算完才丢，白白占 CPU (这部分多线程也帮不上忙)
            pool_only = False  # True = 只进「其余股票」股票池 (成交量 ≥ 1M 但没到信号的分级门槛)
            if check_volume:
                # 先四舍五入到 3 位 (Bursa 最小跳动 0.005)，避免 0.0999999 这类浮点误差把 0.10 的股票分错档
                last_close = round(float(df["Close"].iloc[-1]), 3)
                last_volume = int(df["Volume"].iloc[-1])
                threshold = min_volume_for(last_close)
                pool_only = bool(POOL_MIN_VOLUME) and threshold > last_volume >= POOL_MIN_VOLUME
                if last_volume < threshold and not pool_only:
                    return {"symbol": symbol, "low_volume": True, "close": round(last_close, 3),
                            "volume": last_volume, "threshold": report_volume_for(last_close)}

            # 新上市的股票历史很短也照样处理 (9/24 用户要求：不足 90 天一样按成交量门槛筛选，以前 < 50 天直接丢掉)。
            # 天数不够算的指标留空 (None)：RSI 要 15 天、EMA20 要 20 天、50日均线要 50 天、SAR 要 2 天。
            # 这种股票照样进"其余股票"表格；信号要 EMA20 + T3 形态，至少 26 天左右才可能命中。
            history_days = len(df)
            # pandas_ta 在历史太短时可能直接报错：这是预期情况，指标留空。天数够却失败才记下来，方便查真正的异常。
            ta_min_bars = {"rsi": 15, "sma": 50, "ema": 20, "psar": 2, "atr": 15}
            for name, kwargs in (("rsi", {"length": 14}), ("sma", {"length": 50}), ("ema", {"length": 20}), ("psar", {}), ("atr", {"length": 14})):
                try:
                    getattr(df.ta, name)(append=True, **kwargs)
                except Exception as e:
                    if history_days < ta_min_bars.get(name, 2):
                        continue
                    print(f"⚠️ {symbol} 计算 {name} 失败 ({type(e).__name__}: {e})")

            # PSAR 在多头/空头趋势下分别写入不同的列，合并成单一数值方便比较
            psar_long_col = next((c for c in df.columns if c.startswith("PSARl")), None)
            psar_short_col = next((c for c in df.columns if c.startswith("PSARs")), None)
            if psar_long_col and psar_short_col:
                df["PSAR"] = df[psar_long_col].combine_first(df[psar_short_col])

            def value(col, i=-1, ndigits=3):
                """某一列第 i 行的值；列不存在、天数不够或 NaN 都返回 None"""
                if col not in df.columns or len(df) < -i:
                    return None
                v = df[col].iloc[i]
                return None if pd.isna(v) else round(float(v), ndigits)

            close = value("Close")
            prev_close = value("Close", -2, 6)
            psar_now, psar_prev = value("PSAR"), value("PSAR", -2)

            # 供 K 线图使用的历史数据 (最近 CHART_HISTORY_DAYS 个交易日)
            chart_df = df.tail(CHART_HISTORY_DAYS)
            candles = [
                {
                    "time": idx.strftime("%Y-%m-%d"),
                    "open": round(row["Open"], 3),
                    "high": round(row["High"], 3),
                    "low": round(row["Low"], 3),
                    "close": round(row["Close"], 3),
                    "volume": int(row["Volume"]),
                }
                for idx, row in chart_df.iterrows()
            ]
            ema20 = [
                {"time": idx.strftime("%Y-%m-%d"), "value": round(row["EMA_20"], 3)}
                for idx, row in chart_df.iterrows()
                if "EMA_20" in chart_df.columns and pd.notna(row["EMA_20"])
            ]
            # SAR 整条序列也传给前端 (策略判断只用得上最新一天的 sar_bullish_now，但画图需要整条历史)
            psar_series = [
                {"time": idx.strftime("%Y-%m-%d"), "value": round(row["PSAR"], 3)}
                for idx, row in chart_df.iterrows()
                if "PSAR" in chart_df.columns and pd.notna(row["PSAR"])
            ]

            # 相对成交量 = 今天成交量 / 前 20 个交易日平均成交量 (不含今天)，跟 TradingView 的 "相对成交量" 同一个意思
            # (新股不足 20 天就用现有的那几天平均；上市第一天没有前一天，就没有相对量)
            vol_avg20 = df["Volume"].iloc[-21:-1].mean()
            last_volume = int(df["Volume"].iloc[-1])
            rel_volume = round(last_volume / vol_avg20, 2) if vol_avg20 and pd.notna(vol_avg20) else None
            # 成交额 = 价格 × 股数 (表格只显示成交量；成交额放在点开的图表 + 今日市场)；前 20 天平均成交额 (不含今天)
            turnover = (df["Close"] * df["Volume"])
            turnover_avg20 = turnover.iloc[-21:-1].mean() if history_days > 1 else None
            atr_col = next((col for col in df.columns if col.startswith("ATRr_") or col.startswith("ATR_")), None)
            atr = value(atr_col, ndigits=6) if atr_col else None
            # 新股: 从第一根日线算起上市几天 (日历天)；历史够长的股票不需要
            listed_days = None
            if history_days < CHART_HISTORY_DAYS:
                listed_days = (datetime.now(LOCAL_TZ).date() - df.index[0].date()).days + 1

            # 后台策略 (strategy.json)：用跟网页 table.json 同一份取到 3 位小数的日线、同一套公式引擎，
            # 逐日算条件成不成立 → 最后一天 = 今天有没有信号；整条 = 回测
            bars, bar_dates = df_to_bars(df)
            ctx = engine.Ctx(bars)
            # 每套策略各算一次，entry[i] 用位元记第 i 天哪几套命中 (第 k 套 = 1 << k)
            truths = [engine.rules_truth(bars, st["compiled"], st["spec"], ctx) for st in STRATEGY["strategies"]]
            mp = STRATEGY["min_price"]  # 太便宜的 (收盘价 < min_price) 不算信号
            mcap = (QUOTE_META.get(symbol) or {}).get("mcap")  # 市值太大的 (> max_mcap) 也不算 (用今天的市值)
            too_big = bool(STRATEGY["max_mcap"] and mcap and mcap > STRATEGY["max_mcap"])
            narrow = narrow_days([b["close"] for b in bars], STRATEGY["min_range"])  # 近 1–2 个月横盘太窄的不算
            entry = [sum(1 << k for k, t in enumerate(truths) if t[i]) if bars[i]["close"] >= mp and not too_big and not narrow[i] else 0
                     for i in range(len(bars))]
            hit_idx = [k for k in range(len(truths)) if entry and entry[-1] & (1 << k)]
            rmask = engine.rules_masks(bars, STRATEGY["strategies"][0]["compiled"], ctx) if len(STRATEGY["strategies"]) == 1 else None
            ex = STRATEGY["exit"]
            series = exit_series(bars, ex, ctx)
            # 入场风险：现价跌到最近一次回调低点 (HL) 要跌多少；没有 HL 才看其他离场线 (SAR、回调红K、固定止损 %) 里最近的一条
            last_close = bars[-1]["close"] if bars else None
            stop_refs, hl_ref = [], None
            if last_close:
                hl = series["trail"][-1] if series["trail"] else None
                if hl is not None and hl < last_close:
                    hl_ref = (hl, "最近回调低点 (收盘价)")
                if ex["sar"] and series["sar"] and series["sar"][-1] is not None and series["sar"][-1] < last_close:
                    stop_refs.append((series["sar"][-1], "SAR"))
                if ex["red_candle"]:
                    red = red_candle_low([b["open"] for b in bars], [b["close"] for b in bars], [b["low"] for b in bars], len(bars) - 1)
                    if red is not None and red < last_close:
                        stop_refs.append((red, "回调红K"))
                if ex["stop_pct"]:
                    stop_refs.append((last_close * (1 - ex["stop_pct"] / 100), f"止损 {ex['stop_pct']:g}%"))
            stop_ref = hl_ref or (max(stop_refs) if stop_refs else None)

            return {
                "symbol": symbol,
                "close": close,
                "rsi": value("RSI_14", ndigits=2),
                "sma50": value("SMA_50"),
                "prev_close": prev_close,
                "prev_sma50": value("SMA_50", -2),
                "ema20_latest": value("EMA_20"),
                # None = 天数不够算 SAR
                "sar_bullish_now": close > psar_now if psar_now is not None else None,
                "sar_bullish_prev": prev_close > psar_prev if psar_prev is not None and prev_close is not None else None,
                "t3_pattern": detect_t3_pattern(df),
                "volume": last_volume,
                "rel_volume": rel_volume,
                "history_days": history_days,
                "listed_days": listed_days,
                "turnover": round(float(turnover.iloc[-1]), 2),
                "turnover_avg20": round(float(turnover_avg20), 2) if turnover_avg20 is not None and pd.notna(turnover_avg20) else None,
                "atr_pct": round(atr / close * 100, 2) if atr and close else None,
                "sar": psar_now,
                "pool_only": pool_only,
                "strategy_hit": bool(hit_idx) and not pool_only,
                "strategy_hits": [] if pool_only else [STRATEGY["strategies"][k]["name"] for k in hit_idx],
                "rule_tags": None if pool_only else [(STRATEGY["strategies"][k]["name"], rule_tags(ctx, STRATEGY["strategies"][k])) for k in hit_idx] or None,
                "stop_ref": (round(stop_ref[0], 4), stop_ref[1]) if stop_ref else None,
                "last_date": bar_dates[-1] if bar_dates else None,
                # 只进股票池的不进回测 (信号 / 账本的范围跟以前一样)
                "backtest": None if pool_only else backtest_stock(bars, bar_dates, entry, ex, STRATEGY["cost"], series, every_signal=True, rmask=rmask),
                "daily_bars": compact_bars(df, intraday=False),  # 点开看完整图表 + 网页上的选股条件用 (只有表格股票会写进 table.json)
                "candles": candles,
                "ema20": ema20,
                "psar": psar_series,
            }
        except Exception as e:
            if attempt < retries:
                continue
            print(f"获取失败 {symbol}: {e}")
            return None

# 信号股K线图的多周期数据: (键, yfinance interval, period, 只保留最近几个交易日)
# 网页上的 1分~月 这些周期都从这几份数据合成 (例如 10 分 = 两根 5 分，2 小时 = 两根 1 小时，周 = 日线按周合并)。
# Yahoo 没有秒级数据，所以没有 30 秒；各周期的历史长度受 Yahoo 限制 (1 分钟线最多 7 天、分钟线最多 60 天)。
# 分时尽量抓长 (9/26 用户要求分时要有过去 90 个交易日)，但 Yahoo 有上限：1 分钟线一次最多 7 天、5 / 15 分钟线只给最近 60 天，
# 60 分钟线可以到 2 年 → 1 / 2 / 4 小时用 6 个月 (约 125 个交易日)；5 / 15 分钟抓满 60 天 (约 40 个交易日)。
# 数字 = 往前几天 (用 start 抓，Yahoo 的 period 没有 "60d" 这种写法)。分时K线不放进 index.html，
# 另外写成 charts/card/<代码>.json，网页选了分时周期才下载 (write_card_charts)
CHART_SOURCES = [
    ("1m", "1m", "5d", None),     # 1 分
    ("5m", "5m", 59, None),       # 5 分、10 分
    ("15m", "15m", 59, None),     # 15 分、30 分、45 分
    ("60m", "60m", "6mo", None),  # 1 小时、2 小时、4 小时
    ("1d", "1d", "2y", None),     # 天、周 (2 年够一目均衡表的先行带 B 画满整张图)
    ("1mo", "1mo", "10y", None),  # 月
]
INTRADAY_SOURCES = ("1m", "5m", "15m", "60m")


def local_epoch(ts):
    """日内K线的时间 → "交易所当地钟点当成 UTC" 的秒级时间戳，图表按 UTC 显示时刚好就是当地时间。
    马股固定 +8 小时；美股夏令时 -4、冬令时 -5，按每一根K线自己那天的偏移算 (tz_convert 会处理夏令时)。"""
    ts = pd.Timestamp(ts)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return int(ts.timestamp()) + int(ts.tz_convert(LOCAL_TZ).utcoffset().total_seconds())


def bars_payload(df, intraday):
    """DataFrame → 网页用的列式数组 {t,o,h,l,c,v} (比一根K线一个对象省一半以上体积)。
    时间用秒级时间戳：日内K线换成当地钟点 (local_epoch)；日线以上用当天 00:00 UTC。"""
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    if intraday:
        t = [local_epoch(ts) for ts in df.index]
    else:
        t = [calendar.timegm(ts.date().timetuple()) for ts in df.index]
    return {
        "t": t,
        "o": [round(float(x), 4) for x in df["Open"]],
        "h": [round(float(x), 4) for x in df["High"]],
        "l": [round(float(x), 4) for x in df["Low"]],
        "c": [round(float(x), 4) for x in df["Close"]],
        "v": [int(x) if pd.notna(x) else 0 for x in df["Volume"]],
    }


def get_chart_history(symbol):
    """只给命中信号的股票 (有K线图的，平常 0–3 支) 用：并发抓 6 种周期的K线，任何一种抓失败就跳过那一种
    (网页上对应的周期按钮会变灰)，不影响其他东西。"""
    def fetch(source):
        key, interval, period, keep_days = source
        try:
            if isinstance(period, int):
                start = (datetime.now(LOCAL_TZ) - timedelta(days=period)).strftime("%Y-%m-%d")
                df = yf.Ticker(symbol).history(start=start, interval=interval)
            else:
                df = yf.Ticker(symbol).history(period=period, interval=interval)
            if df is None or df.empty:
                return key, None
            if keep_days:
                days = sorted(set(df.index.date))[-keep_days:]
                df = df[[d in days for d in df.index.date]]
            if key in INTRADAY_SOURCES:  # 分时另外存文件，用精简格式 (价格 ×1000 整数、时间只存间隔)，小一半
                return key, compact_bars(df, intraday=True)
            return key, bars_payload(df, intraday=False)
        except Exception as e:
            print(f"⚠️ {symbol} {interval} K线获取失败 ({type(e).__name__}: {e})")
            return key, None

    with ThreadPoolExecutor(max_workers=len(CHART_SOURCES)) as pool:
        return {key: bars for key, bars in pool.map(fetch, CHART_SOURCES) if bars}


def get_intraday(symbol):
    """当天 (或最近一个交易日) 的 5 分钟K线。返回 (收盘价序列, 精简K线)：
    收盘价给表格的迷你走势图，精简K线给"点表格看完整图表"的日内周期用。拿不到就返回 (None, None)。"""
    try:
        df = yf.Ticker(symbol).history(period="1d", interval="5m")
        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        closes = [round(float(c), 4) for c in df["Close"]]
        if len(closes) < 2:
            return None, None
        return closes, compact_bars(df, intraday=True)
    except Exception:
        return None, None


def compact_bars(df, intraday):
    """
    "其余股票"点开看完整图表 (以及网页上的自定义选股条件) 用的精简K线
    (全部表格股票放在同一个 docs/charts/table.json，用到时才下载)：
    价格 ×1000 存成整数 (Bursa 最小跳动 0.005，美股 0.01，3 位小数足够)；时间只存第一根 + 每根的间隔
    (日线以天、日内以分钟为单位)。比 bars_payload 那种完整时间戳 + 小数小一半以上。
    """
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    if df.empty:
        return None
    if intraday:
        ts, unit = [local_epoch(x) for x in df.index], 60
    else:
        ts, unit = [calendar.timegm(x.date().timetuple()) for x in df.index], 86400
    return {
        "t0": ts[0], "u": unit, "dt": [(b - a) // unit for a, b in zip(ts, ts[1:])],
        "o": [round(float(x) * 1000) for x in df["Open"]],
        "h": [round(float(x) * 1000) for x in df["High"]],
        "l": [round(float(x) * 1000) for x in df["Low"]],
        "c": [round(float(x) * 1000) for x in df["Close"]],
        "v": [int(x) if pd.notna(x) else 0 for x in df["Volume"]],
    }


CHARTS_DIR = os.path.join(DOCS_DIR, "charts")
TABLE_CHARTS_FILE = os.path.join(CHARTS_DIR, "table.json")
DOWNLOADS_DIR = os.path.join(DOCS_DIR, "downloads")


CARD_CHARTS_DIR = os.path.join(CHARTS_DIR, "card")


def write_card_charts(stocks):
    """信号股的分时K线 (1 / 5 / 15 / 60 分钟) 写成 <市场目录>/charts/card/<代码>.json，网页选了分时周期才下载
    (不放进 index.html：信号多的时候页面会大好几 MB)。返回 {代码: 文件哈希}，网址后面带上防止用到旧缓存；
    这次不是信号股的旧文件删掉"""
    os.makedirs(CARD_CHARTS_DIR, exist_ok=True)
    versions = {}
    for s in stocks:
        d = s["data"]
        if not d or not s["matched"]:
            continue
        intra = {k: v for k, v in (d.get("chart_history") or {}).items() if k in INTRADAY_SOURCES and v}
        if not intra:
            continue
        code = s["symbol"].split(".")[0]
        body = json.dumps({"v": 1, "bars": intra}, separators=(",", ":"))
        with open(os.path.join(CARD_CHARTS_DIR, f"{code}.json"), "w", encoding="utf-8") as f:
            f.write(body)
        versions[code] = {"v": hashlib.sha1(body.encode()).hexdigest()[:10], "keys": sorted(intra)}
    for name in os.listdir(CARD_CHARTS_DIR):
        if name.endswith(".json") and name[:-5] not in versions:
            os.remove(os.path.join(CARD_CHARTS_DIR, name))
    return versions


def write_table_charts(stocks):
    """把"其余股票"每一支的 6 个月日线 + 当天 5 分钟线写进 <市场目录>/charts/table.json。
    网页里点开某一行、或者模板里有选股条件时才下载这个文件 (整页不会因此变大)；
    返回文件内容的短哈希，放在网址后面防止浏览器用旧缓存。"""
    table = {}
    for s in stocks:
        d = s["data"]
        if not d or s["matched"] or not d.get("daily_bars"):
            continue
        table[s["symbol"].split(".")[0]] = {"d": d["daily_bars"], "i": s.get("intraday_bars")}
    os.makedirs(CHARTS_DIR, exist_ok=True)
    body = json.dumps({"v": 1, "stocks": table}, separators=(",", ":"))
    with open(TABLE_CHARTS_FILE, "w", encoding="utf-8") as f:
        f.write(body)
    return hashlib.sha1(body.encode()).hexdigest()[:10]


# ---- 每支股票的详细资料: 近 4 季 + 近 2 年财报、2 年日线 + 10 年月线，存在 <市场目录>/stock/<代码>.json ----
# 点开"其余股票"的一行 (或点卡片上的"完整图表 · 财报") 时才下载。财报一季才变一次，长期K线里
# 最近 6 个月以外的部分也不会再变 (最近 6 个月每次运行都写在 table.json 里，网页打开时拼在一起)，
# 所以每支一周抓一次就够。每次运行只补一小批 (DETAIL_PER_RUN 支)，不会拖慢运行：
# 马股第一天跑几次就补齐全部表格股票，之后每周轮着刷新；美股一天只跑一次，每次多补一些。
DETAIL_DIR = os.path.join(DOCS_DIR, "stock")
DETAIL_MAX_AGE_DAYS = 7    # 有财报的: 一周刷新一次
DETAIL_RETRY_DAYS = 2      # Yahoo 没给财报的: 两天后再试 (可能只是那次请求被限流，不想一错就等一周)
DETAIL_PRUNE_DAYS = 30     # 超过 30 天没更新、这次也不在报告里的 (早就跌出成交量门槛了) 删掉
DETAIL_PER_RUN = MKT["detail_per_run"]
DETAIL_WORKERS = 8
DETAIL_HISTORY = (("d", "2y", "1d"), ("m", "10y", "1mo"))  # 跟筛选器卡片一样长
FIN_QUARTERS = 8  # 网页上显示最近 4 季；更早的留着算"较去年同季" (Yahoo 一般只给 5 季左右)
FIN_YEARS = 2
# (输出键, 可能的科目名称) —— Yahoo 不同公司用的科目名称略有不同，按顺序找第一个有的
FIN_ROWS = {
    "income": [("revenue", ["Total Revenue", "Operating Revenue"]), ("gross_profit", ["Gross Profit"]),
               ("operating_income", ["Operating Income", "EBIT"]),
               ("net_income", ["Net Income", "Net Income Common Stockholders", "Net Income Continuous Operations"]),
               ("eps", ["Diluted EPS", "Basic EPS"])],
    "balance": [("total_assets", ["Total Assets"]), ("total_liabilities", ["Total Liabilities Net Minority Interest", "Total Liabilities"]),
                ("equity", ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"]),
                ("cash", ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"]),
                ("total_debt", ["Total Debt"])],
    "cashflow": [("operating_cf", ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"]),
                 ("free_cf", ["Free Cash Flow"]), ("capex", ["Capital Expenditure"])],
}


def statement_values(df, rows):
    """yfinance 财报 DataFrame (行 = 科目，列 = 报告期) → {报告期日期: {键: 数值}}"""
    out = {}
    if df is None or getattr(df, "empty", True):
        return out
    for col in df.columns:
        period = pd.Timestamp(col).strftime("%Y-%m-%d")
        values = {}
        for key, names in rows:
            for name in names:
                if name in df.index:
                    v = df.at[name, col]
                    if pd.notna(v):
                        values[key] = float(v)
                    break
        if values:
            out[period] = values
    return out


def financial_section(income, balance, cashflow, n):
    """以利润表的报告期为准，取最近 n 期 (旧 → 新)；资产负债表 / 现金流量表同一天的数字对上去，没有就留空"""
    periods = sorted(p for p, v in income.items() if "revenue" in v or "net_income" in v)[-n:]
    keys = [k for group in FIN_ROWS.values() for k, _ in group]
    merged = {p: {**income.get(p, {}), **balance.get(p, {}), **cashflow.get(p, {})} for p in periods}
    return {"periods": periods, **{k: [merged[p].get(k) for p in periods] for k in keys}}


def fetch_detail(symbol, today):
    """
    一支股票的财报 + 长期K线。上市公司一定有K线，日线都拿不到 = 这次请求失败，返回 None
    (不写文件，下次运行再试；不然会写一个空文件然后一周都不再抓)。
    财报拿不到就是 fin = None (很多小公司 Yahoo 本来就没有)。
    """
    t = yf.Ticker(symbol)
    bars = {}
    for key, period, interval in DETAIL_HISTORY:
        try:
            bars[key] = compact_bars(t.history(period=period, interval=interval), intraday=False)
        except Exception as e:
            print(f"⚠️ {symbol} {interval}×{period} K线获取失败 ({type(e).__name__}: {e})")
            bars[key] = None
    if not bars["d"]:
        return None

    def get(attr):
        try:
            return getattr(t, attr)
        except Exception:
            return None
    q = financial_section(statement_values(get("quarterly_income_stmt"), FIN_ROWS["income"]),
                          statement_values(get("quarterly_balance_sheet"), FIN_ROWS["balance"]),
                          statement_values(get("quarterly_cashflow"), FIN_ROWS["cashflow"]), FIN_QUARTERS)
    a = financial_section(statement_values(get("income_stmt"), FIN_ROWS["income"]),
                          statement_values(get("balance_sheet"), FIN_ROWS["balance"]),
                          statement_values(get("cashflow"), FIN_ROWS["cashflow"]), FIN_YEARS)
    # info: 公司全名 (搜新闻用，简称像 "JAG"、"SDG" 太容易搜到别的东西) + 财报货币 (马股大多是令吉，少数用美元报告；美股大多是美元)
    info = get("info") or {}
    fin = None
    if q["periods"] or a["periods"]:
        fin = {"quarterly": q, "annual": a, "currency": info.get("financialCurrency")}
    return {"v": 1, "symbol": symbol, "fetched_at": today, "long_name": info.get("longName"), "fin": fin, "bars": bars,
            "profile": company_profile(info)}


def company_profile(info):
    """公司简介 (Yahoo info)：官网、行业、员工数、所在城市、英文业务介绍。中文介绍 (zh) 由 add_profile_zh 另外补上"""
    site = (info.get("website") or "").strip()
    if site and not re.match(r"https?://", site, re.I):
        site = "https://" + site
    out = {"website": site or None, "sector": info.get("sector") or None, "industry": info.get("industry") or None,
           "employees": info.get("fullTimeEmployees") or None, "city": info.get("city") or None,
           "summary": (info.get("longBusinessSummary") or "").strip() or None}
    return out if any(out.values()) else None


def read_detail_date(code):
    """已有文件的 (抓取日期, 有没有财报)；没有文件 / 坏文件返回 (None, False)"""
    try:
        with open(os.path.join(DETAIL_DIR, f"{code}.json"), encoding="utf-8") as f:
            d = json.load(f)
        if "long_name" not in d or "profile" not in d:  # 旧格式没有公司全名 (搜新闻要用) / 公司简介 (11/11 加的)，当成过期重抓
            return None, False
        return datetime.strptime(d["fetched_at"], "%Y-%m-%d"), bool(d.get("fin"))
    except Exception:
        return None, False


def detail_is_fresh(code, today):
    fetched, has_fin = read_detail_date(code)
    if fetched is None:
        return False
    age = (datetime.strptime(today, "%Y-%m-%d") - fetched).days
    return age < (DETAIL_MAX_AGE_DAYS if has_fin else DETAIL_RETRY_DAYS)


def prune_details(keep, today):
    """删掉超过 DETAIL_PRUNE_DAYS 天没更新、这次也不在报告里的股票文件；读不了的坏文件也删 (下次需要时会重抓)"""
    if not os.path.isdir(DETAIL_DIR):
        return 0
    removed = 0
    now = datetime.strptime(today, "%Y-%m-%d")
    for name in os.listdir(DETAIL_DIR):
        code = name[:-len(".json")]
        if not name.endswith(".json") or code in keep:
            continue
        fetched, _ = read_detail_date(code)
        if fetched is not None and (now - fetched).days <= DETAIL_PRUNE_DAYS:
            continue
        os.remove(os.path.join(DETAIL_DIR, name))
        removed += 1
    return removed


def refresh_details(stocks, today):
    """报告里的股票 (信号在前，其余按成交量从高到低)，文件没有或过期的，这次补 DETAIL_PER_RUN 支。
    返回 (这次抓了几支, 写入几支, 其中几支有财报, 删掉几个过期文件)"""
    candidates = sorted((s for s in stocks if s["data"]), key=lambda s: (not s["matched"], -s["data"]["volume"]))
    todo = [s["symbol"] for s in candidates if not detail_is_fresh(s["symbol"].split(".")[0], today)][:DETAIL_PER_RUN]
    written = with_fin = 0
    if todo:
        os.makedirs(DETAIL_DIR, exist_ok=True)

        def safe_fetch(symbol):
            try:
                return fetch_detail(symbol, today)
            except Exception as e:
                print(f"⚠️ {symbol} 个股资料获取失败 ({type(e).__name__}: {e})")
                return None
        with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
            for symbol, detail in zip(todo, pool.map(safe_fetch, todo)):
                if detail is None:
                    continue  # 这次没拿到，下次运行再试
                keep_profile_zh(detail, symbol.split(".")[0])
                with open(os.path.join(DETAIL_DIR, f"{symbol.split('.')[0]}.json"), "w", encoding="utf-8") as f:
                    json.dump(detail, f, ensure_ascii=False, separators=(",", ":"))
                written += 1
                with_fin += detail["fin"] is not None
    pruned = prune_details({s["symbol"].split(".")[0] for s in stocks if s["data"]}, today)
    return len(todo), written, with_fin, pruned


def keep_profile_zh(detail, code):
    """重抓个股资料时，英文介绍没变就沿用旧文件里的中文介绍 (不用再问 DeepSeek)"""
    prof = detail.get("profile")
    if not prof:
        return
    try:
        with open(os.path.join(DETAIL_DIR, f"{code}.json"), encoding="utf-8") as f:
            old = (json.load(f).get("profile") or {})
    except Exception:
        return
    if old.get("zh") and old.get("summary") == prof.get("summary"):
        prof["zh"], prof["lines"] = old["zh"], old.get("lines") or []
        if "lines_en" in old:
            prof["lines_en"] = old["lines_en"]


PROFILE_ZH_PER_RUN = 15  # 每次最多帮几家公司写中文介绍 (写过就存在 stock/<代码>.json，不会重复写)
PROFILE_SYSTEM_PROMPT = """你帮投资者看懂一家上市公司是做什么的。根据给你的英文公司介绍，用简体中文写：
- intro: 2~3 句公司背景 (成立 / 总部 / 规模 / 在行业里的位置，介绍里有的才写)
- lines: 主要业务线 2~5 条，每条「业务名称：具体做什么 / 卖什么 / 客户是谁」，一句话
- lines_en: 同样的业务线，用简洁的英文写 (给英文版页面用)
只根据介绍内容，不要编造数字，不要评价好坏，不要给任何投资建议。公司名、品牌名保留英文。
只输出 JSON: {"intro": "...", "lines": ["...", "..."], "lines_en": ["...", "..."]}"""


def add_profile_zh(stocks):
    """报告里的股票 (信号在前，其余按成交量)，有英文介绍、还没有中文介绍的，这次最多补 PROFILE_ZH_PER_RUN 家。返回补了几家"""
    done = 0
    for s in sorted((s for s in stocks if s["data"]), key=lambda s: (not s["matched"], -s["data"]["volume"])):
        if done >= PROFILE_ZH_PER_RUN:
            break
        path = os.path.join(DETAIL_DIR, f"{s['symbol'].split('.')[0]}.json")
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        prof = d.get("profile") or {}
        if not prof.get("summary") or (prof.get("zh") and "lines_en" in prof):
            continue  # 中文介绍和英文业务线都有了
        try:
            r = ai_chat(
                messages=[{"role": "system", "content": PROFILE_SYSTEM_PROMPT},
                          {"role": "user", "content": f"公司: {d.get('long_name') or s['name']}\n行业: {prof.get('sector')} / {prof.get('industry')}\n介绍:\n{prof['summary'][:3000]}"}],
                temperature=0.1, max_tokens=800, response_format={"type": "json_object"})
            out = json.loads(r.choices[0].message.content or "{}")
        except Exception as e:
            print(f"⚠️ DeepSeek 公司介绍失败 {s['symbol']} ({type(e).__name__}: {e})")
            break  # 多半是限流 / 额度问题，这次先停
        intro = strip_trade_advice((out.get("intro") or "").strip())
        if not intro:
            continue
        prof["zh"] = intro
        prof["lines"] = [strip_trade_advice(str(x).strip()) for x in (out.get("lines") or []) if str(x).strip()][:6]
        prof["lines_en"] = [str(x).strip() for x in (out.get("lines_en") or []) if str(x).strip() and not EN_ADVICE_RE.search(str(x))][:6]
        d["profile"] = prof
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        done += 1
        time.sleep(1)  # DeepSeek 限频
    return done


# ---- 个股新闻: 最近的新闻标题 + 链接，存在 <市场目录>/news/<代码>.json，每支半天更新一次 ----
# 只存标题、来源、时间和原文链接 (不转载内文)。主要用 Google News RSS 按公司全名搜 (比 Yahoo 的个股新闻准，
# Yahoo 对马股小公司常常给一堆无关的大盘新闻)；Google 那边拿不到时才退回 Yahoo。
NEWS_DIR = os.path.join(DOCS_DIR, "news")
NEWS_MAX_AGE_HOURS = 12
NEWS_PER_RUN = MKT["news_per_run"]
NEWS_WORKERS = 8
NEWS_KEEP = 8
NEWS_MAX_DAYS = 90
NEWS_PRUNE_DAYS = 30
GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"
# 公司全名结尾的公司形式 (只去掉最后一个)：马股 Berhad / Bhd，美股 Inc / Corp / Co / Ltd / plc / N.V. …
COMPANY_SUFFIX_RE = re.compile(
    r"[\s,.&]*\b(berhad|bhd|inc|incorporated|corp|corporation|co|company|ltd|limited|plc|n\.?\s?v|s\.?\s?a|ag|se)\.?\s*$", re.I)


# 标题里带别的交易所代码的新闻多半是同名的外国公司 (例如马股 NEXG 搜到加拿大的 "NexGold Mining (TSXV:NEXG)")，直接丢掉
FOREIGN_TICKER_RE = re.compile(
    r"\((?:TSXV?|CSE|ASX|LSE|AIM|HKEX|HKG|SGX|NSE|BSE|JSE|NZX|TSE|OTC\w*"
    + ("|NYSE|NASDAQ|AMEX|NYSEAMERICAN" if MARKET_ID == "MY" else "|KLSE|BURSA|MYX") + r")\s*:", re.I)


def news_query(name, long_name):
    """搜索词: 有全名就用全名 (去掉 Berhad / Inc 这类结尾，新闻里两种写法都有)，没有就用简称 + Bursa (美股是 stock)"""
    if long_name:
        base = COMPANY_SUFFIX_RE.sub("", long_name).strip()
        if len(base) >= 4:
            return f'"{base}"'
    return f'"{name}" {MKT["news"]["fallback"]}'


def google_news(query):
    """Google News RSS → [{title, source, link, time}]；请求失败会抛异常 (调用的地方决定要不要重试)"""
    import xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    region = MKT["news"]
    r = requests.get(GOOGLE_NEWS_RSS, params={"q": f"{query} when:{NEWS_MAX_DAYS}d", "hl": region["hl"], "gl": region["gl"], "ceid": region["ceid"]},
                     headers={"User-Agent": "Mozilla/5.0 (bursa-bot)"}, timeout=10)
    r.raise_for_status()
    items = []
    for it in ET.fromstring(r.content).iter("item"):
        title, link = (it.findtext("title") or "").strip(), (it.findtext("link") or "").strip()
        source = (it.findtext("source") or "").strip()
        if source and title.endswith(" - " + source):  # Google 会在标题后面接 " - 来源"
            title = title[: -len(" - " + source)]
        try:
            ts = int(parsedate_to_datetime(it.findtext("pubDate")).timestamp())
        except Exception:
            ts = None
        if title and link.startswith("http"):
            items.append({"title": title, "source": source, "link": link, "time": ts})
    return items


def yahoo_news(symbol):
    """yfinance 的个股新闻 (新旧两种格式都认)"""
    items = []
    for n in yf.Ticker(symbol).news or []:
        c = n.get("content") or n
        link = ((c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url") or c.get("link") or "")
        source = (c.get("provider") or {}).get("displayName") or c.get("publisher") or "Yahoo Finance"
        ts = c.get("providerPublishTime")
        if not ts and c.get("pubDate"):
            try:
                ts = int(pd.Timestamp(c["pubDate"]).timestamp())
            except Exception:
                ts = None
        if c.get("title") and link.startswith("http"):
            items.append({"title": c["title"], "source": source, "link": link, "time": ts})
    return items


def fetch_news(symbol, name, long_name, now):
    """返回新闻文件内容；两个来源都出错 = 这次请求失败，返回 None (不写文件，下次运行再试)"""
    query = news_query(name, long_name)
    items, source, errors = [], None, 0
    for label, fn in (("Google News", lambda: google_news(query)), ("Yahoo Finance", lambda: yahoo_news(symbol))):
        try:
            items = fn()
        except Exception:
            errors += 1
            continue
        if items:
            source = label
            break
    if errors == 2:
        return None
    oldest = now.timestamp() - NEWS_MAX_DAYS * 86400
    seen, keep = set(), []
    for it in sorted(items, key=lambda x: x["time"] or 0, reverse=True):
        key = it["title"].lower()
        if key in seen or (it["time"] and it["time"] < oldest) or FOREIGN_TICKER_RE.search(it["title"]):
            continue
        seen.add(key)
        keep.append(it)
    return {"v": 1, "symbol": symbol, "fetched_at": now.isoformat(timespec="minutes"), "query": query,
            "source": source, "items": keep[:NEWS_KEEP]}


def news_age_hours(code, now):
    try:
        with open(os.path.join(NEWS_DIR, f"{code}.json"), encoding="utf-8") as f:
            fetched = datetime.fromisoformat(json.load(f)["fetched_at"])
        return (now - fetched).total_seconds() / 3600
    except Exception:
        return None


def refresh_news(stocks, now):
    """信号在前、其余按成交量从高到低，新闻超过 NEWS_MAX_AGE_HOURS 小时的这次补 NEWS_PER_RUN 支。
    返回 (抓了几支, 写入几支, 其中几支有新闻, 删掉几个过期文件)"""
    candidates = sorted((s for s in stocks if s["data"]), key=lambda s: (not s["matched"], -s["data"]["volume"]))
    todo = []
    for s in candidates:
        age = news_age_hours(s["symbol"].split(".")[0], now)
        if age is None or age >= NEWS_MAX_AGE_HOURS:
            todo.append(s)
        if len(todo) >= NEWS_PER_RUN:
            break
    written = with_items = 0
    if todo:
        os.makedirs(NEWS_DIR, exist_ok=True)

        def safe_fetch(s):
            code = s["symbol"].split(".")[0]
            try:
                with open(os.path.join(DETAIL_DIR, f"{code}.json"), encoding="utf-8") as f:
                    long_name = json.load(f).get("long_name")
            except Exception:
                long_name = None
            try:
                return fetch_news(s["symbol"], s["name"], long_name, now)
            except Exception as e:
                print(f"⚠️ {s['symbol']} 新闻获取失败 ({type(e).__name__}: {e})")
                return None
        with ThreadPoolExecutor(max_workers=NEWS_WORKERS) as pool:
            for s, news in zip(todo, pool.map(safe_fetch, todo)):
                if news is None:
                    continue
                with open(os.path.join(NEWS_DIR, f"{s['symbol'].split('.')[0]}.json"), "w", encoding="utf-8") as f:
                    json.dump(news, f, ensure_ascii=False, separators=(",", ":"))
                written += 1
                with_items += bool(news["items"])
    keep = {s["symbol"].split(".")[0] for s in stocks if s["data"]}
    pruned = 0
    if os.path.isdir(NEWS_DIR):
        for name in os.listdir(NEWS_DIR):
            code = name[:-len(".json")]
            if not name.endswith(".json") or code in keep:
                continue
            age = news_age_hours(code, now)
            if age is None or age > NEWS_PRUNE_DAYS * 24:
                os.remove(os.path.join(NEWS_DIR, name))
                pruned += 1
    return len(todo), written, with_items, pruned

# ---- 公司公告：马股 = Bursa 官网公告，美股 = SEC EDGAR 申报文件，存在 <市场目录>/ann/<代码>.json ----
# 只存日期、标题、分类和官方原文链接。每次运行补 ANN_PER_RUN 支 (信号在前，其余按成交额)，每支半天更新一次；
# 页面上的"公司公告"栏 = 报告里的股票最近 ANN_BOARD_DAYS 天的公告 (马股另外再抓一次全市场最新公告，当天的公告来得更快)。
# 抓不到 (网站挡了、格式变了) 不影响报告，页面上照样给官方公告页的链接。
ANN_DIR = os.path.join(DOCS_DIR, "ann")
ANN_MAX_AGE_HOURS = 12
ANN_PER_RUN = MKT["ann_per_run"]
ANN_WORKERS = 4
ANN_KEEP = 15
ANN_MAX_DAYS = 180
ANN_PRUNE_DAYS = 30
ANN_BOARD_DAYS = 14
ANN_BOARD_MAX = 60
BURSA_ANN_API = "https://www.bursamalaysia.com/api/v1/announcements/search"
BURSA_ANN_PAGE = "https://www.bursamalaysia.com/market_information/announcements/company_announcement"
BURSA_ANN_DETAIL = BURSA_ANN_PAGE + "/announcement_details?ann_id="
BURSA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": BURSA_ANN_PAGE,
}
# SEC 要求 User-Agent 写明是谁在抓 (没写会被挡)；想换成自己的联络方式可以在 workflow 里设环境变量 SEC_USER_AGENT
SEC_HEADERS = {"User-Agent": os.environ.get("SEC_USER_AGENT") or "Bursa-bot stock report github.com/CJA231/Bursa-bot",
               "Accept-Encoding": "gzip, deflate"}
SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{:010d}.json"

# 公告分类 (按标题关键字，先对上的先算)：页面上的筛选按钮
ANN_CATS = [
    ("results", "财报"), ("dividend", "派息·权益"), ("corporate", "企业活动"), ("holding", "持股变动"),
    ("buyback", "回购"), ("uma", "异常交易"), ("people", "人事"), ("meeting", "会议·年报"), ("other", "其他"),
]
BURSA_CAT_RULES = [
    ("uma", r"unusual market activity|\bUMA\b|\bquery\b"),
    ("results", r"quarterly r(?:e)?p(?:or)?t|financial result|financial statement|interim report|audited account"),
    ("dividend", r"entitlement|dividend|distribution"),
    ("buyback", r"buy[\s-]?back"),
    ("holding", r"substantial shareholder|change in sub|changes? in director|director'?s interest|shareholding|dealings? in listed securities|"
                r"notice of (?:interest|person ceasing)|interest in securities"),
    ("people", r"change in (?:boardroom|principal officer|audit committee|company secretary|chief)"),
    ("meeting", r"annual report|general meeting|\bAGM\b|\bEGM\b"),
    ("corporate", r"transaction|acquisition|disposal|proposal|placement|rights issue|bonus|merger|contract|award|"
                  r"memorandum|\bMOU\b|joint venture|listing|conversion|warrant|expiry|redemption"),
]
SEC_FORMS = {  # 只收这些 (内部人交易 Form 4、银行的结构性票据 424B2 之类太多太杂，不列)
    "8-K": "8-K 重大事件", "10-Q": "10-Q 季报", "10-K": "10-K 年报", "20-F": "20-F 年报 (外国公司)",
    "40-F": "40-F 年报 (加拿大公司)", "6-K": "6-K 外国公司报告", "DEF 14A": "DEF 14A 股东大会委托书",
    "SC 13D": "13D 大股东持股", "SC 13G": "13G 大股东持股", "SCHEDULE 13D": "13D 大股东持股", "SCHEDULE 13G": "13G 大股东持股",
    "S-1": "S-1 证券发行登记", "S-3": "S-3 证券发行登记", "S-4": "S-4 并购相关证券登记",
}
SEC_FORM_CATS = {"10-Q": "results", "10-K": "results", "20-F": "results", "40-F": "results", "DEF 14A": "meeting",
                 "SC 13D": "holding", "SC 13G": "holding", "SCHEDULE 13D": "holding", "SCHEDULE 13G": "holding",
                 "S-1": "corporate", "S-3": "corporate", "S-4": "corporate", "6-K": "other"}
SEC_8K_ITEMS = {
    "1.01": ("签订重大协议", "corporate"), "1.02": ("终止重大协议", "corporate"), "2.01": ("完成收购 / 出售资产", "corporate"),
    "2.02": ("业绩公告", "results"), "2.03": ("新增债务", "corporate"), "2.05": ("重组 / 裁员", "corporate"),
    "2.06": ("资产减值", "results"), "3.01": ("上市地位通知", "other"), "3.02": ("发行未登记股票", "corporate"),
    "5.02": ("董事 / 高管变动", "people"), "5.03": ("修改公司章程", "other"), "5.07": ("股东投票结果", "meeting"),
    "7.01": ("公开披露 (Reg FD)", "other"), "8.01": ("其他事件", "other"),
}


def ann_category(title):
    for cat, pattern in BURSA_CAT_RULES:
        if re.search(pattern, title, re.I):
            return cat
    return "other"


def _strip_tags(x):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", x or "")).split())


def parse_bursa_row(row):
    """Bursa 公告搜索 API 的一行 (几段 HTML 字符串) → {id, date, title, code, company, link, cat}；认不出来返回 None。
    格式没有官方文档，这里尽量宽松：从整行里找 ann_id=数字 的链接当标题、"24 Sep 2026" 这种日期、stock_code=代码"""
    blob = " ".join(str(x) for x in (row.values() if isinstance(row, dict) else row if isinstance(row, (list, tuple)) else [row]))
    m = re.search(r"<a[^>]*ann_id=(\d+)[^>]*>(.*?)</a>", blob, re.S | re.I)
    if not m:
        return None
    title = _strip_tags(m.group(2))
    d = re.search(r"\b(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})\b", blob)
    date = None
    if d:
        try:
            date = datetime.strptime(f"{d.group(1)} {d.group(2).title()} {d.group(3)}", "%d %b %Y").strftime("%Y-%m-%d")
        except ValueError:
            date = None
    code = re.search(r"stock_code=([0-9A-Z]+)", blob)
    comp = re.search(r"<a[^>]*stock_code=[0-9A-Z]+[^>]*>(.*?)</a>", blob, re.S | re.I)
    if not title or not date:
        return None
    return {"id": m.group(1), "date": date, "title": title, "code": code.group(1) if code else None,
            "company": _strip_tags(comp.group(1)) if comp else None, "link": BURSA_ANN_DETAIL + m.group(1), "cat": ann_category(title)}


# Bursa 官网 (API 和网页) 都在 Cloudflare 后面，GitHub Actions 的机器一律 403 (11/10 实测)。
# 改用 KLSE Screener 的公告页 (内容同样来自 Bursa)：个股 /v2/announcements/stock/<代码>，全市场最新 /v2/announcements
KLSE_ANN_STOCK = "https://www.klsescreener.com/v2/announcements/stock/{}"
KLSE_ANN_LIST = "https://www.klsescreener.com/v2/announcements"
KLSE_ANN_VIEW = "https://www.klsescreener.com/v2/announcements/view/{}"
KLSE_HEADERS = {"User-Agent": BURSA_HEADERS["User-Agent"], "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"}
KLSE_ITEM_RE = re.compile(r'<a[^>]+href="/v2/announcements/view/(\d+)"[^>]*class="announcement-item"[^>]*>(.*?)</a>', re.S | re.I)
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def parse_klse_announcements(page_html, today):
    """KLSE Screener 公告列表 → [{id, date, title, company, link, cat}]。日期只有「日 + 月」，年份按今天推：比今天晚就是去年"""
    out = []
    for ann_id, body in KLSE_ITEM_RE.findall(page_html):
        day = re.search(r'class="day"[^>]*>\s*(\d{1,2})', body)
        mon = re.search(r'class="month"[^>]*>\s*([A-Za-z]{3})', body)
        title = re.search(r'class="title"[^>]*>(.*?)</div>', body, re.S)
        if not (day and mon and title) or mon.group(1).lower() not in _MONTHS:
            continue
        m, d = _MONTHS[mon.group(1).lower()], int(day.group(1))
        year = today.year - (1 if (m, d) > (today.month, today.day) else 0)
        try:
            date = datetime(year, m, d).strftime("%Y-%m-%d")
        except ValueError:
            continue
        title_txt = _strip_tags(title.group(1))
        tag = re.search(r'class="category-tag[^"]*"[^>]*>(.*?)</span>', body, re.S)
        comp = re.search(r'class="company-label"[^>]*>(.*?)</span>', body, re.S)
        tag_txt = _strip_tags(tag.group(1)) if tag else ""
        out.append({"id": ann_id, "date": date, "title": title_txt, "company": _strip_tags(comp.group(1)) if comp else None,
                     "link": KLSE_ANN_VIEW.format(ann_id), "cat": ann_category(f"{title_txt} {tag_txt}")})
    return out


def klse_announcements(code=None):
    """个股 (code) 或全市场最新公告；页面认不出来就报错 (网站改版时在日志里看得到)"""
    url = KLSE_ANN_STOCK.format(code) if code else KLSE_ANN_LIST
    r = requests.get(url, headers=KLSE_HEADERS, timeout=20)
    r.raise_for_status()
    items = parse_klse_announcements(r.text, datetime.now(LOCAL_TZ).date())
    if not items and "announcement-item" in r.text:
        raise ValueError("KLSE Screener 公告格式认不出来 (网站可能改版了)")
    return items


def bursa_announcements(company="", per_page=20, page=1):
    params = {"ann_type": "company", "keyword": "", "dt_ht": "", "dt_lt": "", "company": company, "mkt": "", "sec": "",
              "subsec": "", "per_page": per_page, "page": page}
    r = requests.get(BURSA_ANN_API, params=params, headers=BURSA_HEADERS, timeout=15)
    r.raise_for_status()
    rows = r.json().get("data") or []
    items = [x for x in (parse_bursa_row(row) for row in rows) if x]
    if rows and not items:
        raise ValueError("Bursa 公告格式认不出来 (网站可能改版了)")
    return items


_SEC_CIKS = None


def sec_cik_map():
    """SEC 的 代码 → CIK 对照表 (一次运行只下载一次)"""
    global _SEC_CIKS
    if _SEC_CIKS is None:
        r = requests.get(SEC_TICKERS_URL, headers=SEC_HEADERS, timeout=20)
        r.raise_for_status()
        _SEC_CIKS = {str(v["ticker"]).upper(): int(v["cik_str"]) for v in r.json().values()}
    return _SEC_CIKS


def sec_filings(ticker):
    cik = sec_cik_map().get(ticker.upper()) or sec_cik_map().get(ticker.upper().replace("-", "."))
    if not cik:
        return []
    r = requests.get(SEC_SUBMISSIONS_URL.format(cik), headers=SEC_HEADERS, timeout=15)
    r.raise_for_status()
    rec = (r.json().get("filings") or {}).get("recent") or {}
    forms, dates, accs = rec.get("form") or [], rec.get("filingDate") or [], rec.get("accessionNumber") or []
    docs, items8k = rec.get("primaryDocument") or [], rec.get("items") or []
    out = []
    for i, form in enumerate(forms):
        base = form[:-2] if form.endswith("/A") else form
        if base not in SEC_FORMS or i >= len(dates) or i >= len(accs):
            continue
        acc = accs[i].replace("-", "")
        doc = docs[i] if i < len(docs) and docs[i] else f"{accs[i]}-index.htm"
        title, cat = SEC_FORMS[base] + (" (修正)" if form.endswith("/A") else ""), SEC_FORM_CATS.get(base, "other")
        if base == "8-K":
            codes = [x.strip() for x in (items8k[i] if i < len(items8k) else "").split(",") if x.strip() and x.strip() != "9.01"]
            labels = [SEC_8K_ITEMS[x][0] for x in codes if x in SEC_8K_ITEMS]
            if labels:
                title = "8-K " + "、".join(labels)
            cat = next((SEC_8K_ITEMS[x][1] for x in codes if x in SEC_8K_ITEMS), "other")
        out.append({"date": dates[i], "title": title, "link": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}", "cat": cat})
    return out


def ann_official_page(code):
    if MARKET_ID == "US":
        return "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&owner=include&count=40&CIK=" + code
    return BURSA_ANN_PAGE + "?company=" + code


def fetch_announcements(symbol, now):
    code = symbol.split(".")[0]
    if MARKET_ID == "US":
        items, source = sec_filings(code), "SEC EDGAR"
        time.sleep(0.3)  # SEC 限每秒 10 个请求 (4 个线程各停 0.3 秒，大约每秒 8 个)
    else:
        items, source = klse_announcements(code), "Bursa Malaysia (via KLSE Screener)"
        time.sleep(0.5)  # 别打太快
    oldest = (now.date() - pd.Timedelta(days=ANN_MAX_DAYS)).strftime("%Y-%m-%d")
    seen, keep = set(), []
    for it in sorted(items, key=lambda x: x["date"], reverse=True):
        if it["date"] < oldest or it["link"] in seen:
            continue
        seen.add(it["link"])
        keep.append({k: it[k] for k in ("date", "title", "link", "cat")})
    return {"v": 1, "symbol": symbol, "fetched_at": now.isoformat(timespec="minutes"), "source": source,
            "page": ann_official_page(code), "items": keep[:ANN_KEEP]}


def ann_file(code):
    return os.path.join(ANN_DIR, f"{code}.json")


def read_ann(code):
    try:
        with open(ann_file(code), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def refresh_announcements(stocks, now):
    """补一批个股公告文件，再合成页面上的公告栏。返回 (抓了几支, 写入几支, 删掉几个过期文件, 公告栏条目)"""
    listed = [s for s in stocks if s["data"]]
    by_code = {s["symbol"].split(".")[0]: s for s in listed}
    candidates = sorted(listed, key=lambda s: (not s["matched"], -(s["data"].get("turnover") or 0)))
    todo = []
    for s in candidates:
        old = read_ann(s["symbol"].split(".")[0])
        try:
            age = (now - datetime.fromisoformat(old["fetched_at"])).total_seconds() / 3600 if old else None
        except Exception:
            age = None
        if age is None or age >= ANN_MAX_AGE_HOURS:
            todo.append(s)
        if len(todo) >= ANN_PER_RUN:
            break
    written = 0
    if todo:
        os.makedirs(ANN_DIR, exist_ok=True)
        if MARKET_ID == "US":
            try:
                sec_cik_map()
            except Exception as e:
                print(f"⚠️ SEC 代码对照表下载失败 ({type(e).__name__}: {e})，这次不抓公告")
                todo = []
        errors = []

        def safe_fetch(s):
            try:
                return fetch_announcements(s["symbol"], now)
            except Exception as e:
                errors.append(f"{s['symbol']}: {type(e).__name__}: {e}")
                return None
        with ThreadPoolExecutor(max_workers=ANN_WORKERS) as pool:
            for s, ann in zip(todo, pool.map(safe_fetch, todo)):
                if ann is None:
                    continue
                with open(ann_file(s["symbol"].split(".")[0]), "w", encoding="utf-8") as f:
                    json.dump(ann, f, ensure_ascii=False, separators=(",", ":"))
                written += 1
        if errors:
            print(f"⚠️ 公告抓取失败 {len(errors)} 支，例如 {errors[0]}")

    # 公告栏: 报告里每支股票的公告文件 + (马股) 全市场最新公告，只留最近 ANN_BOARD_DAYS 天
    board, seen = [], set()
    since = (now.date() - pd.Timedelta(days=ANN_BOARD_DAYS)).strftime("%Y-%m-%d")

    def add(code, it):
        if it["date"] >= since and it["link"] not in seen:
            seen.add(it["link"])
            s = by_code[code]
            board.append({"code": code, "name": s["name"], "signal": bool(s["matched"]), **{k: it[k] for k in ("date", "title", "link", "cat")}})
    if MARKET_ID == "MY":
        try:  # 全市场最新公告只有公司全名 (JAG BERHAD)，按报告里股票的公司全名对回代码
            by_name = {full_name(c, s["name"]).upper(): c for c, s in by_code.items()}
            for it in klse_announcements():
                code = by_name.get((it.get("company") or "").upper())
                if code:
                    add(code, it)
        except Exception as e:
            print(f"⚠️ 全市场最新公告获取失败 ({type(e).__name__}: {e})，公告栏只用个股公告文件")
    for code in by_code:
        ann = read_ann(code)
        for it in (ann or {}).get("items", []):
            add(code, it)
    board.sort(key=lambda x: (x["date"], x["signal"]), reverse=True)

    pruned = 0
    if os.path.isdir(ANN_DIR):
        for name in os.listdir(ANN_DIR):
            code = name[:-len(".json")]
            if not name.endswith(".json") or code in by_code:
                continue
            ann = read_ann(code)
            try:
                age = (now - datetime.fromisoformat(ann["fetched_at"])).days if ann else None
            except Exception:
                age = None
            if age is None or age > ANN_PRUNE_DAYS:
                os.remove(os.path.join(ANN_DIR, name))
                pruned += 1
    return len(todo), written, pruned, board[:ANN_BOARD_MAX]


def build_sparkline(values, baseline=None, width=72, height=24):
    """
    生成一个内嵌 SVG 迷你折线图 (服务端直接画好，不需要 JS，也不用加载图表库)。
    baseline: 画一条虚线基准 (日内图用昨收)；颜色按"最后一个点 相对 基准(或第一个点)"决定涨跌。
    颜色走 CSS 变量 --up/--down，所以报告页面里改颜色也会同步到这里。
    """
    if not values or len(values) < 2:
        return ""
    ref = baseline if baseline is not None else values[0]
    lo = min(values + [ref])
    hi = max(values + [ref])
    span = (hi - lo) or 1
    step = width / (len(values) - 1)

    def y(v):
        return height - 1 - (v - lo) / span * (height - 2)

    points = " ".join(f"{i * step:.1f},{y(v):.1f}" for i, v in enumerate(values))
    # 跟"涨跌%"同一套颜色规则：涨=绿、跌=红、没变=灰
    trend = "spark-up" if values[-1] > ref else "spark-down" if values[-1] < ref else "spark-flat"
    base_line = f'<line x1="0" x2="{width}" y1="{y(ref):.1f}" y2="{y(ref):.1f}"/>' if baseline is not None else ""
    return (f'<svg class="spark {trend}" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'preserveAspectRatio="none" aria-hidden="true">{base_line}<polyline points="{points}"/></svg>')


def sar_pill_html(bullish):
    """SAR 多空标签；None = 天数太少算不出来 (新上市第一天)"""
    if bullish is None:
        return "—"
    return '<span class="pill pill-up">多头</span>' if bullish else '<span class="pill pill-down">空头</span>'


def history_badge(data):
    """历史不到 CHART_HISTORY_DAYS (90) 个交易日的股票 (多半是新上市) 标"上市 N 天" (从第一根日线算的日历天)，提醒部分指标算不出来"""
    days = data.get("history_days")
    if not days or days >= CHART_HISTORY_DAYS:
        return ""
    listed = data.get("listed_days") or days
    return (f'<span class="new-badge" title="新上市：只有 {days} 个交易日的数据，天数不够的指标显示 —">上市 {listed} 天</span>')


def tick_size(price):
    """Bursa 最小跳动 (美股一律 0.01)"""
    if MARKET_ID != "MY":
        return 0.01
    return 0.005 if price < 1 else 0.01 if price < 10 else 0.02 if price < 100 else 0.1


def tick_badge(price):
    """低价股跳一格就是好几个百分点 (0.035 跳 0.005 = 14%)，≥ 5% 的标出来"""
    if not price or MARKET_ID != "MY":
        return ""
    pct = tick_size(price) / price * 100
    if pct < 5:
        return ""
    return f'<span class="tick-badge" title="最小跳动 {tick_size(price):g}，跳一格就是 {pct:.0f}%">跳一格 {pct:.0f}%</span>'


def fmt_compact(v):
    """成交额 / 成交量这类大数字: 最多 3 位有效数字 (81.1M、425M、5.72M)，手机上一格放得下"""
    if v is None:
        return "—"
    for div, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= div:
            x = v / div
            return (f"{x:.0f}" if x >= 100 else f"{x:.1f}" if x >= 10 else f"{x:.2f}") + suffix
    return f"{v:.0f}"


_FULL_NAMES = {}


def full_name(code, name):
    """公司全名 (个股资料 stock/代码.json 里的 long_name，例如 "Northern Solar Berhad")；没有就用短名。美股不用 (名称本来就是全名)"""
    if code not in _FULL_NAMES:
        try:
            with open(os.path.join(DETAIL_DIR, f"{code}.json"), encoding="utf-8") as f:
                _FULL_NAMES[code] = (json.load(f).get("long_name") or "").strip() or None
        except (OSError, ValueError):
            _FULL_NAMES[code] = None
    return _FULL_NAMES[code] or name


_NAME_SUFFIX_RE = re.compile(r"[\s,.&]*\b(berhad|bhd)\b\.?\s*$", re.I)


def short_company_name(code, name):
    """显示用的名称 = Bursa 股票简称"""
    return name  # 显示 Bursa 的股票简称 (VITROX / RAMSSOL / CBHB)，不用公司全名


def table_ok(symbol, data):
    """「其余股票」股票池：马股 = 成交量 ≥ 1M 的全部 (其余交给页面上的筛选按钮)；美股 = 进报告的全部"""
    if POOL_MIN_VOLUME:
        return (data.get("volume") or 0) >= POOL_MIN_VOLUME
    return True


def name_pair(code, name):
    """(主名称, 副标)。马股名称短，主名称 = 名称、副标 = 代号；美股公司全名很长 (Micron Technology, Inc.)，
    手机上会把代号挤掉 → 主名称 = 代号 (MU)、副标 = 公司名"""
    return (code, name) if MARKET_ID == "US" else (short_company_name(code, name), code)


def chip_code(code, name):
    """标签里名称后面的灰色代码；名称就是代码 (新股还没有名称) 时不重复"""
    main, sub = name_pair(code, name)
    return "" if main == sub else f'<small class="chip-code">{html.escape(sub)}</small>'


def display_name(code, name):
    return name_pair(code, name)[0]


def info_btn(gloss, label, tip=""):
    """标题旁边的 ⓘ：点一下弹出说明气泡 (report.js)。gloss = 名词解释里那一条，tip = 这里专用的说明 (可以带当天的数字，\n 分段)"""
    tip_attr = f' data-tip="{html.escape(tip)}"' if tip else ""
    return f'<button type="button" class="info-btn" data-gloss="{gloss}"{tip_attr} aria-label="{html.escape(label)}说明" aria-expanded="false">ⓘ</button>'


def tip_attrs(gloss="", tip="", cls=""):
    """名称 / 数字格子点一下弹出说明 (虚线底)：加在元素上的属性 (cls = 元素本来的 class)"""
    out = f' class="{cls + " " if cls else ""}has-tip" tabindex="0" role="button" aria-expanded="false"'
    if gloss:
        out += f' data-gloss="{gloss}"'
    if tip:
        out += f' data-tip="{html.escape(tip)}"'
    return out


def pct_text(v, digits=1, plus=True):
    if v is None:
        return "—"
    return f"{'+' if plus and v > 0 else ''}{v:.{digits}f}%"


def rm_text(points, position, plus=True):
    """回测的"点" (每笔本金 = 100 点) 换成金额：每笔投入 position 令吉时是多少 RM (四舍五入跟网页 Math.round 一样)"""
    if points is None:
        return "—"
    r = math.floor(points * position / 100 + 0.5)
    return f"RM\u00a0{'+' if plus and r > 0 else '-' if r < 0 else ''}{abs(r):,}"


def fmt_num(v, pattern, missing="—"):
    """数字格式化；None / NaN 显示成 "—"。价格 14 天没动的股票 RSI 会是 NaN (0/0)，以前表格里直接显示 "nan"。"""
    if v is None or (isinstance(v, float) and v != v):
        return missing
    return pattern.format(v)


# === 4. 筛选策略 ===
# 条件写在 strategy.json (见上面"后台策略")，get_stock_data 已经用 engine.py 算好今天成不成立 (data["strategy_hit"])。
# 网页内置策略「后台策略」也是读同一份 (main.py 放在页面 report-meta 里)，所以网页套用后结果跟后台信号一致。


def check_strategy(data):
    """返回: (是否符合, 原因)。新股天数不够、指标算不出来的条件当成不成立 (照样会进表格)"""
    if not data.get("strategy_hit"):
        return False, None
    return True, "🎯 " + "；".join(data.get("strategy_hits") or [STRATEGY["name"]])

# === 5. 呼叫 DeepSeek 进行分析 ===
# system prompt 独立成常量、内容完全固定 (不拼时间戳/随机数)，且不含任何逐股票才知道的数据；
# 每支股票变化的部分全部放进 user message。DeepSeek 的 prompt cache 是按"从头开始逐字节比对的
# 最长公共前缀"计费打折的，一次运行里命中的股票经常不止一支，只要 system prompt 前缀完全一致，
# 从第二支股票开始这一段就能命中缓存、按缓存价计费，比混在一起写省钱也通常更快。
DEEPSEEK_SYSTEM_PROMPT = f"""你是{MKT['analyst']}的消息面整理助手。

任务: 用户会给出一支股票最近 30 天的新闻标题和交易所公告标题 (附日期)。请判断有没有会影响股价的重大事件
(业绩、派息、合同 / 订单、并购 / 出售资产、配售 / 附加股、大股东或董事增减持、停牌 / 交易所质询、诉讼)，
用一句话概括最重要的一两件，写明日期。没有重大事件就说「近 30 天没有重大消息」。

输出 JSON: {{"zh": "中文一句话，40 字以内", "en": "the same in English, under 25 words"}}

严格要求: 只根据给出的标题，不要猜测标题以外的内容；不要给任何操作或投资建议，
不要出现买入、卖出、观望、持有、加仓、减仓、止损、止盈、目标价之类的字眼。"""
DIGEST_DAYS = 30


def recent_headlines(code, now):
    """这支股票最近 DIGEST_DAYS 天的新闻 + 公告标题 [(日期, 来源, 标题)]，新的在前"""
    since = (now.date() - pd.Timedelta(days=DIGEST_DAYS)).strftime("%Y-%m-%d")
    out = []
    try:
        with open(os.path.join(NEWS_DIR, f"{code}.json"), encoding="utf-8") as f:
            for it in json.load(f).get("items") or []:
                day = datetime.fromtimestamp(it["time"], LOCAL_TZ).strftime("%Y-%m-%d") if it.get("time") else None
                if day and day >= since:
                    out.append((day, "新闻", it["title"]))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    for it in (read_ann(code) or {}).get("items", []):
        if it.get("date", "") >= since:
            out.append((it["date"], "公告", it["title"]))
    out.sort(reverse=True)
    return out[:12]


def ask_deepseek(code, name, headlines):
    """消息面摘要 → (中文, English)；出错返回 (None, None)"""
    lines = "\n".join(f"- {d} [{src}] {t}" for d, src, t in headlines)
    try:
        response = ai_chat(
            messages=[{"role": "system", "content": DEEPSEEK_SYSTEM_PROMPT},
                      {"role": "user", "content": f"股票: {name} ({code})\n最近 {DIGEST_DAYS} 天的标题:\n{lines}"}],
            temperature=0.1, max_tokens=300, response_format={"type": "json_object"})
        usage = getattr(response, "usage", None)
        if usage and getattr(usage, "prompt_cache_hit_tokens", None) is not None:
            print(f"   💰 DeepSeek prompt cache: 命中 {usage.prompt_cache_hit_tokens} tokens / 未命中 {usage.prompt_cache_miss_tokens} tokens")
        out = json.loads(response.choices[0].message.content or "{}")
        return (out.get("zh") or "").strip() or None, (out.get("en") or "").strip() or None
    except Exception as e:
        print(f"⚠️ DeepSeek 消息面摘要失败 {code} ({type(e).__name__}: {e})")
        return None, None


EN_ADVICE_RE = re.compile(r"\b(buy|sell|hold|accumulate|stop[- ]?loss|take[- ]?profit|target price)\b", re.I)


def add_news_digests(stocks, now):
    """信号股：把最近 30 天的新闻 + 公告标题交给 DeepSeek 写一句消息面摘要 (中英文)，放在信号卡片和下载文件里。
    没有新闻 / 公告就不调用 (直接写「近 30 天没有新闻或公告」)。返回调用了几次"""
    calls = 0
    for s in stocks:
        if not s["matched"]:
            continue
        code = s["symbol"].split(".")[0]
        heads = recent_headlines(code, now)
        if not heads:
            s["ai_comment"], s["ai_comment_en"] = f"近 {DIGEST_DAYS} 天没有新闻或公告", f"No news or announcements in the last {DIGEST_DAYS} days"
            continue
        if calls:
            time.sleep(1)  # DeepSeek 限频
        zh, en = ask_deepseek(code, s["name"], heads)
        calls += 1
        s["ai_comment"] = strip_trade_advice(zh) if zh else None
        s["ai_comment_en"] = en if en and not EN_ADVICE_RE.search(en) else None
    return calls

# 就算模型没听话，也把带操作建议的分句删掉再放进报告 (图表下方、Excel、PDF 都用这个结果)
TRADE_ADVICE_RE = re.compile(
    r"买入|买进|卖出|抛售|观望|建议|加仓|减仓|建仓|清仓|止损|止盈|目标价|入场|进场|离场|出场|持有|逢低|逢高|介入"
)


def strip_trade_advice(text):
    """按标点切成分句，去掉含操作建议字眼的分句；全部被去掉就返回空字符串 (页面上不显示点评)。"""
    if not text:
        return ""
    parts = re.split(r"([，,。！？!?；;：:\n])", text)
    kept = []
    for i in range(0, len(parts), 2):
        clause, sep = parts[i], parts[i + 1] if i + 1 < len(parts) else ""
        if clause.strip() and not TRADE_ADVICE_RE.search(clause):
            kept.append(clause + sep)
    result = "".join(kept).strip().rstrip("，,；;：:")
    return result + "。" if result and result[-1] not in "。！？!?" else result


# === 6. 报告页面资源 ===
# CSS / 模板条 / 终端跳转脚本在 report_assets.py (普通字符串，不是 f-string)。
# 图表脚本放在 docs/report.js (不再内嵌在 HTML 里)：浏览器可以缓存，改起来也好测试。
# 网址后面带上文件内容的哈希，改了脚本后浏览器会自动拿新版本，不会用到缓存里的旧脚本。
REPORT_JS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "report.js")


FOLD_JS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "fold.js")  # 首页收纳 (区块折叠 + 顶部目录)，在 report.js 之前载入


I18N_JS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "i18n.js")  # 中文 / English 切换 (右上角 EN 按钮)，在 report.js 之前载入 (名词解释要先换好)
I18N_GLOSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "i18n-gloss.js")  # 名词解释的英文版


def report_js_version(path=REPORT_JS_PATH):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:10]
    except OSError:
        return "dev"


def build_screener_html(cards, chips):
    """筛选器区块: (多套策略时) 按策略分类 + 股票标签 + 全局工具栏 (由 report.js 填) + 卡片轮播。没有信号就只显示一句话。"""
    if not cards:
        return "<p class='no-data'>今日无符合条件的股票。</p>"
    counts = [sum(1 for c in cards if re.search(rf'data-strats="(?:[\d ]* )?{k}(?: [\d ]*)?"', c)) for k in range(len(STRATEGY["strategies"]))]
    strat_filter = ""
    if len(STRATEGY["strategies"]) > 1:
        strat_filter = ('<div class="strat-filter" id="strat-filter" role="tablist" aria-label="按策略分类">'
                        f'<button type="button" role="tab" data-sf="all" aria-selected="true">全部 <small>{len(cards)}</small></button>'
                        + "".join(f'<button type="button" role="tab" data-sf="{k}" aria-selected="false"{" disabled" if not n else ""}>'
                                  f'{html.escape(st["name"])} <small>{n}</small></button>'
                                  for k, (st, n) in enumerate(zip(STRATEGY["strategies"], counts)))
                        + "</div>")
    return f"""<section class="screener" id="screener" aria-label="筛选器图表">
  {strat_filter}
  <div class="sym-strip">
    <button type="button" class="sym-nav" data-dir="-1" aria-label="股票标签向左滚动">‹</button>
    <div class="sym-list" role="list">{''.join(chips)}</div>
    <button type="button" class="sym-nav" data-dir="1" aria-label="股票标签向右滚动">›</button>
  </div>
  <div class="chart-toolbar" id="chart-toolbar"></div>
  <div class="carousel">
    <div class="car-track" id="car-track" tabindex="0" aria-label="左右滑动切换股票">
{''.join(cards)}
    </div>
    <div class="car-ctrl">
      <button type="button" class="car-nav prev" aria-label="上一支">‹</button>
      <span class="car-count" id="car-count" aria-live="polite"></span>
      <button type="button" class="car-nav next" aria-label="下一支">›</button>
    </div>
  </div>
</section>"""


WEEKDAYS_ZH = "一二三四五六日"
DOWNLOAD_FORMATS = (("csv", "CSV"), ("xlsx", "Excel"), ("pdf", "PDF"))


def build_downloads_html(downloads):
    """报告页面上的"📥 下载报告"区块：一条近 7 天的日期选择条，选中哪天就下载哪天的 CSV / Excel / PDF。
    没有导出成功 (downloads 为 None) 就不显示。默认选中最新一天，不开 JS 也能直接下载最新一天。"""
    if not downloads or not downloads.get("days"):
        return ""

    days = list(reversed(downloads["days"]))  # 选择条左旧右新，跟时间轴方向一致
    info = []
    for d in days:
        dt = datetime.strptime(d["date"], "%Y-%m-%d")
        signals = d.get("signals", [])
        sig_text = f"信号 {len(signals)} 支 ({'、'.join(signals)})" if signals else "无信号"
        info.append({
            "date": d["date"],
            "weekday": "周" + WEEKDAYS_ZH[dt.weekday()],
            "short": f"{dt.month}/{dt.day}",
            "time": d["generated_at"][-5:],
            "summary": f"{sig_text} · 共 {d.get('count', 0)} 支",
            "files": {k: f"downloads/{d['files'][k]}" for k, _ in DOWNLOAD_FORMATS},
        })

    # 放进 <script> 里，"</" 转义掉，免得名字里万一有 "</script>" 把脚本截断
    days_json = json.dumps(info, ensure_ascii=False).replace("</", "<\\/")
    latest = len(info) - 1
    chips = "".join(
        f'<button type="button" class="dl-day" role="radio" data-i="{i}" '
        f'aria-checked="{"true" if i == latest else "false"}" tabindex="{0 if i == latest else -1}" '
        f'aria-label="{x["date"]} {x["weekday"]}">'
        f'<b>{x["short"]}</b><small>{x["weekday"]}</small>'
        f'{"<span class=dl-sig>● 信号</span>" if days[i].get("signals") else "<small>" + x["time"] + "</small>"}'
        f'</button>'
        for i, x in enumerate(info)
    )
    cur = info[latest]
    buttons = "".join(f'<a class="dl-link" data-fmt="{k}" href="{cur["files"][k]}" download>{label}</a>'
                      for k, label in DOWNLOAD_FORMATS)
    combined = downloads.get("combined")
    combined_html = (
        f'<p class="dl-combined">近 {len(info)} 天合并：'
        f'<a class="dl-link" href="downloads/{combined["xlsx"]}" download>Excel (每天一个工作表)</a>'
        f'<a class="dl-link" href="downloads/{combined["csv"]}" download>CSV</a></p>'
        if combined else ""
    )
    pool = downloads.get("pool")
    if pool:
        new = pool.get("new") or []
        combined_html += (
            f'<p class="dl-combined">股票池存档：'
            f'<a class="dl-link" href="downloads/{pool["today"]}" download>今天 CSV</a>'
            f'<a class="dl-link" href="downloads/{pool["history"]}" download>近 {pool["days"]} 天合并 CSV</a>'
            f'{f"<span class=dl-new>今天新进 {len(new)} 支</span>" if new else ""}</p>')
    return f"""<details class="downloads" id="downloads">
  <summary>下载报告 (近 {downloads["keep_days"]} 个交易日)</summary>
  <div class="downloads-body">
    <div class="dl-days" role="radiogroup" aria-label="选择日期">{chips}</div>
    <div class="dl-picked">
      <p class="dl-meta" aria-live="polite"><b>{cur["date"]} {cur["weekday"]}</b> · <span>{cur["time"]} 更新 · {html.escape(cur["summary"])}</span></p>
      <div>{buttons}</div>
    </div>
    {combined_html}
  </div>
</details>
<script>
(function () {{
  var DAYS = {days_json};
  var box = document.getElementById("downloads");
  if (!box) return;
  var strip = box.querySelector(".dl-days");
  var chips = strip.querySelectorAll(".dl-day");
  var meta = box.querySelector(".dl-meta");
  function pick(i, focus) {{
    var d = DAYS[i];
    chips.forEach(function (c, j) {{
      c.setAttribute("aria-checked", j === i ? "true" : "false");
      c.tabIndex = j === i ? 0 : -1;
    }});
    meta.querySelector("b").textContent = d.date + " " + d.weekday;
    meta.querySelector("span").textContent = d.time + " 更新 · " + d.summary;
    box.querySelectorAll(".dl-link[data-fmt]").forEach(function (a) {{
      a.href = d.files[a.dataset.fmt];
    }});
    if (focus) chips[i].focus();
    chips[i].scrollIntoView({{block: "nearest", inline: "nearest"}});
  }}
  chips.forEach(function (c) {{
    c.addEventListener("click", function () {{ pick(+c.dataset.i); }});
  }});
  strip.addEventListener("keydown", function (e) {{
    var cur = +(strip.querySelector('[aria-checked="true"]') || chips[0]).dataset.i;
    var next = {{ArrowLeft: cur - 1, ArrowRight: cur + 1, Home: 0, End: DAYS.length - 1}}[e.key];
    if (next === undefined) return;
    e.preventDefault();
    pick(Math.max(0, Math.min(DAYS.length - 1, next)), true);
  }});
  // 展开时把选择条滚到最右 (最新一天)
  box.addEventListener("toggle", function () {{
    if (box.open) strip.scrollLeft = strip.scrollWidth;
  }});
}})();
</script>"""


def build_dashboard_html(signal_count, stock_count, updated, downloads_html=""):
    """左上角 ☰ 打开的导航抽屉。「筛选器种类」的内容 (我的模板 + 内置策略) 由 report.js 生成，
    因为模板存在浏览器的 localStorage 里，后台不知道；「条件命中」的数字也是 report.js 算完填进 #dash-hits。"""
    markets = []
    for mid, m in MARKETS.items():
        label = f'<b>{html.escape(m["name"])}</b><small>{html.escape(m["universe_short"])}</small>'
        if mid == MARKET_ID:
            markets.append(f'<a class="dash-mkt on" href="./" aria-current="page">{label}</a>')
        elif os.path.exists(os.path.join(m["docs_dir"], "index.html")):
            href = os.path.relpath(m["docs_dir"], DOCS_DIR).replace(os.sep, "/") + "/"
            markets.append(f'<a class="dash-mkt" href="{html.escape(href)}">{label}</a>')
        else:  # 另一个市场还没跑过 (例如美股第一次手动运行之前)，链接点了会 404，先不给点
            markets.append(f'<span class="dash-mkt off" aria-disabled="true"><b>{html.escape(m["name"])}</b>'
                           f'<small>第一次运行后出现</small></span>')
    return f"""<div class="dash-backdrop" id="dash-backdrop" hidden></div>
<nav class="dash" id="dash" aria-label="导航" hidden>
  <div class="dash-head"><b>导航</b><button type="button" class="dash-x" aria-label="关闭导航">×</button></div>
  <section class="dash-sec" aria-labelledby="dash-h-mkt">
    <h2 id="dash-h-mkt">市场</h2>
    <div class="dash-mkts">{''.join(markets)}</div>
  </section>
  <section class="dash-sec" aria-labelledby="dash-h-ov">
    <h2 id="dash-h-ov">概览</h2>
    <dl class="dash-stats">
      <div><dt>后台信号</dt><dd>{signal_count}</dd></div>
      <div title="{html.escape(MKT["universe"])}，成交量达标的才进报告"><dt>报告内股票</dt><dd>{stock_count}</dd></div>
      <div><dt>条件命中</dt><dd id="dash-hits" title="当前模板的选股条件在报告里命中几支">—</dd></div>
      <div><dt>更新时间</dt><dd class="dash-time">{html.escape(updated)}</dd></div>
    </dl>
    <ul class="dash-links">
      <li><a href="#sec-market">今日市场</a></li>
      <li><a href="#sec-screener">筛选器</a></li>
      <li><a href="#sec-signals">后台信号</a></li>
      <li><a href="#sec-backtest">策略回测</a></li>
      <li><a href="#sec-ann">公司公告</a></li>
      <li><a href="#sec-table">其余股票</a></li>
      {'<li><a href="terminal/" data-ui="term">切换到终端风格</a></li>' if MARKET_ID == "MY" else ''}
    </ul>
  </section>
  <section class="dash-sec" aria-labelledby="dash-h-tools">
    <h2 id="dash-h-tools">工具</h2>
    <div class="dash-tools">
      <button type="button" class="dash-tool" data-dash="calc"><b>股票计算器</b></button>
      <button type="button" class="dash-tool" data-dash="gloss"><b>名词解释</b></button>
    </div>
  </section>
  <section class="dash-sec" aria-labelledby="dash-h-watch">
    <h2 id="dash-h-watch">自选</h2>
    <div id="dash-watch"><p class="dash-note">需要开启 JavaScript 才能看到自选股。</p></div>
  </section>
  <section class="dash-sec" aria-labelledby="dash-h-scr">
    <h2 id="dash-h-scr">筛选器种类</h2>
    <div id="dash-screeners"><p class="dash-note">需要开启 JavaScript 才能看到你的模板。</p></div>
  </section>
  {f'<section class="dash-sec dash-dl" aria-label="下载报告">{downloads_html}</section>' if downloads_html else ''}
</nav>"""


def market_state(now):
    """报告生成时交易所开没开: live = 盘中 (最新一根日线还没收完)、pre = 开市前、closed = 已收盘 / 休市"""
    mins = now.hour * 60 + now.minute
    if now.weekday() >= 5 or mins >= MKT["session_end"]:
        return "closed"
    return "pre" if mins < MKT["session_start"] else "live"


def state_badge_html(state, delay):
    """标题旁的「盘中 / 开市前 / 已收盘」小标签，点一下弹出说明 (报价延迟几分钟也写在说明里)"""
    if state == "live":
        tip = "信号用的是还没收完的日线，收盘前可能变化" + (f"；报价约延迟 {delay} 分钟" if delay else "")
        return f'<span{tip_attrs("state", tip, "mstate live")}>盘中</span>'
    if state == "pre":
        return f'<span{tip_attrs("state", "今天还没开市，数字是上一个交易日的", "mstate")}>开市前</span>'
    return f'<span{tip_attrs("state", "", "mstate closed")}>已收盘</span>'


def change_pct_of(data):
    prev = round(data["prev_close"], 3) if data.get("prev_close") else None
    return (data["close"] - prev) / prev * 100 if prev else 0.0


MOVER_MIN_TURNOVER = 1_000_000 if MARKET_ID == "MY" else 100_000_000  # 涨跌榜只看成交额够大的，免得被仙股跳一格占满


WATCHLIST_CHANGES_PATH = os.path.join("data", "watchlist_changes.json")
CHANGES_SHOW_DAYS = 14


def watchlist_changes_html(in_report):
    """「今日市场」下面：最近 14 天股票名单的变动 (新上市 / 改名 / 下市)，来自 scripts/fetch_watchlist.py 每天的比较结果。
    在这次报告里的股票可以点开看图"""
    if MARKET_ID != "MY":
        return ""
    try:
        with open(WATCHLIST_CHANGES_PATH, encoding="utf-8") as f:
            events = json.load(f).get("events") or []
    except (OSError, ValueError):
        return ""
    since = (datetime.now(LOCAL_TZ) - timedelta(days=CHANGES_SHOW_DAYS)).strftime("%Y-%m-%d")
    events = [e for e in events if e.get("date", "") >= since]
    if not events:
        return ""
    groups = []
    for kind, title in (("new", "新上市"), ("renamed", "改名"), ("removed", "下市")):
        rows = [e for e in events if e.get("type") == kind][:12]
        if not rows:
            continue
        items = []
        for e in rows:
            code = e["symbol"].split(".")[0]
            label = (f'{html.escape(e["old"])} → ' if e.get("old") else "") + html.escape(e["name"])
            when = e["date"][5:].replace("-", "/")
            if code in in_report:
                items.append(f'<button type="button" class="mk-chip" data-code="{html.escape(code)}"><b>{label}</b><small class="chip-code">{code}</small><span class="mk-val">{when}</span></button>')
            else:
                items.append(f'<span class="mk-chip mk-chip-off"><b>{label}</b><small class="chip-code">{code}</small><span class="mk-val">{when}</span></span>')
        groups.append(f'<div class="mk-group"><h4>{title}</h4><div>{"".join(items)}</div></div>')
    return f'<div class="mk-movers mk-changes" aria-label="股票名单变动 (近 {CHANGES_SHOW_DAYS} 天)">{"".join(groups)}</div>'


def build_market_html(market, stocks):
    """页面顶部"今日市场"：大盘指数、全市场涨跌家数 / 52 周新高新低、报告里的涨跌榜和成交额榜"""
    market = market or {}
    parts = []
    tiles = []
    for ix in market.get("indices") or []:
        cls = "change-up" if ix["chg"] > 0 else "change-down" if ix["chg"] < 0 else "change-neutral"
        sign = "+" if ix["chg"] > 0 else ""
        spark = build_sparkline(ix["spark"][-22:], width=96, height=28)
        tiles.append(f'<div class="mk-idx"><span class="mk-name">{html.escape(ix["label"])}</span>'
                     f'<b>{ix["last"]:,.2f}</b><span class="{cls}">{sign}{ix["chg"]:,.2f} ({sign}{ix["chg_pct"]:.2f}%)</span>'
                     f'<span class="mk-spark" title="近一个月">{spark}</span></div>')
    b = market.get("breadth")
    if b:
        def w(n):
            return f"{n / b['total'] * 100:.1f}%"
        tiles.append(f"""<div class="mk-breadth">
    <div class="mk-bar" role="img" aria-label="上涨 {b['up']} 家，平盘 {b['flat']} 家，下跌 {b['down']} 家">
      <span class="up" style="width:{w(b['up'])}"></span><span class="flat" style="width:{w(b['flat'])}"></span><span class="down" style="width:{w(b['down'])}"></span></div>
    <div class="mk-counts"><span class="change-up">涨 {b['up']}</span><span class="change-neutral">平 {b['flat']}</span><span class="change-down">跌 {b['down']}</span></div>
    <p class="mk-note"><span>成交额 {CURRENCY_SYMBOL} {fmt_compact(b['turnover'])}</span><span>新高 {b['highs']} · 新低 {b['lows']}</span></p>
  </div>""")
    if tiles:
        parts.append(f'<div class="mk-row">{"".join(tiles)}</div>')

    listed = [s for s in stocks if s["data"]]
    tip = [f"全市场 {b['total']} 支：涨 {b['up']} · 平 {b['flat']} · 跌 {b['down']}"] if b else []
    if listed:
        def chip(s, value, cls):
            code = s["symbol"].split(".")[0]
            return (f'<button type="button" class="mk-chip" data-code="{html.escape(code)}" title="{html.escape(s["name"])}"><b>{html.escape(display_name(code, s["name"]))}</b>{chip_code(code, s["name"])}'
                    f'<span class="{cls}">{value}</span></button>')
        liquid = [s for s in listed if (s["data"].get("turnover") or 0) >= MOVER_MIN_TURNOVER]
        gainers = sorted((s for s in liquid if change_pct_of(s["data"]) > 0), key=lambda s: -change_pct_of(s["data"]))[:3]
        losers = sorted((s for s in liquid if change_pct_of(s["data"]) < 0), key=lambda s: change_pct_of(s["data"]))[:3]
        active = sorted(listed, key=lambda s: -(s["data"].get("turnover") or 0))[:3]
        groups = []
        if gainers:
            groups.append(("涨幅榜", "".join(chip(s, pct_text(change_pct_of(s["data"]), 2), "change-up") for s in gainers)))
        if losers:
            groups.append(("跌幅榜", "".join(chip(s, pct_text(change_pct_of(s["data"]), 2), "change-down") for s in losers)))
        if active:
            groups.append(("成交额", "".join(chip(s, fmt_compact(s["data"]["turnover"]), "mk-val") for s in active)))
        pairs = [(s["data"]["turnover"], s["data"]["turnover_avg20"]) for s in listed if s["data"].get("turnover_avg20")]
        base_sum = sum(b2 for _, b2 in pairs)
        ratio = sum(a for a, _ in pairs) / base_sum if pairs and base_sum else None
        if ratio:
            tip.append(f"报告里 {len(listed)} 支股票今天的成交额是前 20 天平均的 {ratio:.2f} 倍")
        tip.append(f"涨跌榜只看成交额 ≥ {CURRENCY_SYMBOL} {fmt_compact(MOVER_MIN_TURNOVER)} 的股票")
        if groups:
            parts.append('<div class="mk-movers">' + "".join(f'<div class="mk-group"><h4>{t}</h4><div>{c}</div></div>' for t, c in groups)
                         + "</div>")
    changes = watchlist_changes_html({s["symbol"].split(".")[0] for s in listed})
    if changes:
        parts.append(changes)
    if not parts:
        return ""
    return (f'<section class="market" id="sec-market" aria-labelledby="sec-market-h">'
            f'<h2 class="section" id="sec-market-h">今日市场{info_btn("market", "今日市场", chr(10).join(tip))}</h2>{"".join(parts)}</section>')


REPORT_FOCUS = {"new": []}  # build_html_report 算好的「今天的新信号」，生成终端版时直接用


def news_digest_html(s):
    """信号卡片上的一行消息面摘要 (DeepSeek 看新闻 + 公告写的)；中文模式显示中文、英文模式显示英文"""
    zh, en = s.get("ai_comment"), s.get("ai_comment_en")
    if not zh and not en:
        return ""
    zh_html = f'<span class="nd-zh" data-keep="1">{html.escape(zh)}</span>' if zh else ""
    en_html = f'<span class="nd-en" data-keep="1">{html.escape(en)}</span>' if en else ""
    return f'<p{tip_attrs("", "AI 根据最近 30 天的新闻和交易所公告标题整理，只是摘要，请看原文", "news-digest")}><b>消息面</b> {zh_html}{en_html}</p>'


def build_backtest_html(bt):
    """"后台信号"下面的策略回测区块 (纯 HTML，不开 JS 也看得到)。
    上面：上个月 (基准) / 本月至今 / 合计 三栏 + 10 日平均 vs 基准；「详细数据」展开：全部、月度、固定天数涨跌、风险报酬、分布、最近信号。
    画面上只放数字和名称 (中文 + 英文)，规则、公式都收在 ⓘ / 名称的虚线里 (点一下弹出)。网页「自定义回测」用 report.js
    backtestResultHtml 画同一套版面，改的话两边一起改"""
    if not bt:
        return ""

    def cls(v):
        return "" if v is None else "change-up" if v > 0 else "change-down" if v < 0 else "change-neutral"

    def num(v, d=2):
        return "—" if v is None else f"{v:.{d}f}"

    def pct(v, d=1):
        return "—" if v is None else f"{v:.{d}f}%"

    pos = bt.get("position") or POSITION_DEFAULT

    def rm(v, plus=True):
        # 每笔投入 pos 令吉 (默认 RM20,000) 时的金额
        return rm_text(v, pos, plus)

    def diff(x, y):
        return None if x is None or y is None else x - y

    def label(zh, gloss):
        """名称：有名词解释的带虚线，点一下弹出说明"""
        return f'<span{tip_attrs(gloss)}><span class="tl">{zh}</span></span>' if gloss else zh

    def h5(zh, en, gloss=""):
        return f'<h5>{label(zh, gloss)} <small>{en}</small></h5>'

    a = bt["all"]
    # 三个时间窗口 (上个月 / 本月至今 / 合计)
    rows = [
        ("信号笔数", "Trades", "", lambda w: f'{w["n"]}' + (f'<small>持有 {w["open"]}</small>' if w["open"] else ""), lambda w: ""),
        ("胜率", "Win Rate", "winrate", lambda w: pct(w["win_rate"]), lambda w: ""),
        ("期望值", "Expectancy", "expectancy", lambda w: pct_text(w["avg"], 2) + (f'<small>{rm(w["avg"])}</small>' if w["avg"] is not None else ""),
         lambda w: cls(w["avg"])),
        ("合计盈亏", "Net P/L (RM)", "netpl", lambda w: rm(w["total"]).replace("RM\u00a0", ""), lambda w: cls(w["total"])),
        ("盈亏比", "Payoff Ratio", "payoff", lambda w: num(w["payoff"]), lambda w: ""),
        ("获利因子", "Profit Factor", "pf", lambda w: num(w["pf"]), lambda w: ""),
        ("最大回撤", "Max Drawdown", "mdd", lambda w: pct_text(w["mdd_pct"], 1) + (f'<small>{rm(w["mdd"])}</small>' if w["mdd"] else ""),
         lambda w: "change-down" if w["mdd"] else ""),
        ("持有中浮动", "Open P/L", "openpl", lambda w: pct_text(w["open_avg"], 2) if w["open"] else "—", lambda w: cls(w["open_avg"]) if w["open"] else ""),
    ]
    heads = "".join(f'<th class="num"><b>{html.escape(w["label"])}</b><small>{w["start"][5:].replace("-", "/")} ~ {w["end"][5:].replace("-", "/")}</small></th>'
                    for w in bt["windows"])
    body = "".join(f'<tr><th scope="row">{label(zh, g)}<small>{en}</small></th>' + "".join(f'<td class="num {c(w)}">{f(w)}</td>' for w in bt["windows"]) + "</tr>"
                   for zh, en, g, f, c in rows)
    windows = f'<div class="bt-table-wrap"><table class="bt-table bt-win"><thead><tr><th>指标</th>{heads}</tr></thead><tbody>{body}</tbody></table></div>'

    h10 = next((h for h in bt["horizons"] if h["h"] == 10), None)
    vs = ""
    if h10 and h10["avg"] is not None and h10["base_avg"] is not None:
        ex = diff(h10["avg"], h10["base_avg"])
        vs = (f'<div class="bt-vs"{tip_attrs("forward")}>'
              f'<div><span class="tl">10 日平均</span><b class="{cls(h10["avg"])}">{pct_text(h10["avg"], 2)}</b></div>'
              f'<div><span>基准 Benchmark</span><b class="{cls(h10["base_avg"])}">{pct_text(h10["base_avg"], 2)}</b></div>'
              f'<div><span>超额 Excess</span><b class="{cls(ex)}">{pct_text(ex, 2)}</b></div></div>')

    tiles = [
        ("胜率", "Win Rate", "winrate", pct(a["win_rate"]), "", f'已结算 {a["closed"]} 笔'),
        ("期望值", "Expectancy", "expectancy", pct_text(a["avg"], 2), cls(a["avg"]), f'每笔 {rm(a["avg"])} · 中位\u00a0{pct_text(a["median"], 2)}'),
        ("合计盈亏", "Net P/L", "netpl", rm(a["total"]), cls(a["total"]), f'每笔投入 {rm(100, False)}'),
        ("盈亏比", "Payoff Ratio", "payoff", num(a["payoff"]), "", f'{pct_text(a["avg_win"], 1)} / {pct_text(a["avg_loss"], 1)}'),
        ("获利因子", "Profit Factor", "pf", num(a["pf"]), "", ""),
        ("最大回撤", "Max Drawdown", "mdd", pct_text(a["mdd_pct"], 1), "change-down" if a["mdd"] else "",
         f'{rm(a["mdd"])} · 同时最多 {a["slots"]}\u00a0笔' if a["mdd"] is not None else ""),
        ("平均持有", "Avg Holding", "", f'{num(a["avg_days"], 1)} 天' if a["avg_days"] is not None else "—", "", ""),
        ("系统品质", "SQN", "sqn", num(a["sqn"]), "", ""),
        ("最多连亏", "Max Losing Streak", "", f'{a["max_streak"]} 笔', "", ""),
    ]
    tiles_html = "".join(f'<div{tip_attrs(g) if g else ""}><dt><span class="tl">{zh}</span> <i>{en}</i></dt><dd class="{c}">{v}</dd>'
                         + (f'<small>{sub}</small>' if sub else "") + "</div>" for zh, en, g, v, c, sub in tiles)
    hz_rows = "".join(
        f'<tr><th scope="row">{h["h"]} 天</th><td class="num {cls(h["avg"])}">{pct_text(h["avg"], 2)}</td><td class="num">{pct(h["win"])}</td>'
        f'<td class="num {cls(h["base_avg"])}">{pct_text(h["base_avg"], 2)}</td>'
        f'<td class="num {cls(diff(h["avg"], h["base_avg"]))}">{pct_text(diff(h["avg"], h["base_avg"]), 2)}</td><td class="num">{h["n"]}</td></tr>'
        for h in bt["horizons"])
    risk = [
        ("初始风险", "Initial Risk", "irisk", pct_text(-a["risk_median"], 1) if a["risk_median"] else "—"),
        ("最大涨幅", "MFE", "mfe", pct_text(a["mfe_median"], 1)),
        ("最大跌幅", "MAE", "mfe", pct_text(a["mae_median"], 1)),
        ("平均 R", "Avg R-Multiple", "r", num(a["avg_r"])),
        ("最好 / 最差", "Best / Worst", "", f'{pct_text(a["best"], 1)} / {pct_text(a["worst"], 1)}'),
    ]
    risk_html = "".join(f'<div{tip_attrs(g) if g else ""}><dt><span class="tl">{zh}</span> <i>{en}</i></dt><dd>{v}</dd></div>' for zh, en, g, v in risk)
    exits = "".join(f'<span class="bt-chip">{EXIT_REASON_LABELS[k][0]} <b>{v}</b></span>'
                    for k, v in sorted(a["exits"].items(), key=lambda kv: -kv[1])) or '<span class="hint">—</span>'
    labels = ["< -10%", "-10~-5%", "-5~0%", "0~5%", "5~10%", "> 10%"]
    peak = max(bt["dist"]) or 1
    dist = "".join(f'<div class="bt-bin {"neg" if i < 3 else "pos"}"><b>{c}</b><span class="bt-bin-track"><span class="bt-bin-bar" style="height:{c / peak * 100:.0f}%"></span></span>'
                   f'<small>{labels[i]}</small></div>' for i, c in enumerate(bt["dist"]))
    month_rows = "".join(
        f'<tr><th scope="row">{m["month"]}</th><td class="num">{m["n"]}</td><td class="num">{pct(m["win_rate"])}</td>'
        f'<td class="num {cls(m["avg"])}">{pct_text(m["avg"], 2)}</td><td class="num">{num(m["pf"])}</td>'
        f'<td class="num">{pct_text(m["mdd_pct"], 1)}</td></tr>' for m in reversed(bt["monthly"]))
    status = {k: v[0] for k, v in EXIT_REASON_LABELS.items()}
    rule_names = STRATEGY["strategies"][0]["labels"] if len(STRATEGY["strategies"]) == 1 else []

    def rm_chips(rm):
        """信号日命中了哪几条：①②③ 亮的 = 成立 (悬停看条件全名)"""
        if rm is None or len(rule_names) < 2:
            return ""
        return '<span class="cbt-rm">' + "".join(
            f'<i class="{"on" if rm & (1 << k) else "off"}" title="{html.escape(nm)}">{CIRCLED[k] if k < len(CIRCLED) else k + 1}</i>'
            for k, nm in enumerate(rule_names)) + "</span>"
    rule_legend = ('<p class="cbt-rm-legend">' + " ".join(f'<span><i class="on">{CIRCLED[k]}</i>{html.escape(nm)}</span>'
                                                          for k, nm in enumerate(rule_names[:len(CIRCLED)])) + "</p>") if len(rule_names) > 1 else ""
    recent_rows = "".join(
        f'<tr data-code="{html.escape(t["code"])}" tabindex="0"><td><b>{html.escape(name_pair(t["code"], t["name"])[0])}</b> <small>{html.escape(name_pair(t["code"], t["name"])[1])}</small></td>'
        f'<td>{t["sig"][5:].replace("-", "/")}</td><td class="num bt-hide-sm">{fmt_price(t["entry"])}</td><td class="num">{fmt_price(t["exit"])}</td>'
        f'<td class="num {cls(t["ret"])}">{pct_text(t["ret"], 1)}</td><td class="num bt-hide-sm">{pct_text(t["mae"], 1)}</td>'
        f'<td><span class="bt-st {t["reason"]}">{status[t["reason"]]}</span> <small>{t["days"]} 天</small>{rm_chips(t.get("rm"))}</td></tr>'
        for t in bt["recent"])
    if recent_rows:
        recent = (h5("最近信号", "Recent Signals", "recent") + rule_legend +
                  f'<div class="bt-table-wrap"><table class="bt-table bt-recent"><thead><tr><th>股票</th><th>信号日</th><th class="num bt-hide-sm">计入价</th>'
                  f'<th class="num">现价 / 结算</th><th class="num">收益</th><th class="num bt-hide-sm">MAE</th><th>状态</th></tr></thead><tbody>{recent_rows}</tbody></table></div>'
                  + (f'<button type="button" class="sp-btn bt-all" data-act="bt-all">显示全部 {len(bt["recent"])} 条</button>' if len(bt["recent"]) > BT_RECENT_SHOW else ""))
    else:
        recent = h5("最近信号", "Recent Signals", "recent") + f'<p class="hint">最近 {BT_RECENT_BARS} 个交易日没有信号</p>'
    period = f'{bt["from"][5:].replace("-", "/")} ~ {bt["to"][5:].replace("-", "/")}' if bt["from"] else "近 6 个月"
    # 模拟账户：从 start 那天起才买，「持有中」= 这个账户真的买进、还没卖的 (满仓没买到的不算)
    paper_html = ""
    pp = bt.get("paper")
    if pp:
        ps, md = pp["stats"], (lambda d: d[5:].replace("-", "/"))
        held = [t for t in pp["trades"] if t["reason"] == "open"]
        done = [t for t in pp["trades"] if t["reason"] != "open"]
        open_rm = sum(t["ret"] for t in held)

        def prow(t):  # 一行一笔：名称 · 进场日 → 状态 · 收益 (11/10 改版：原来 6 栏的表在手机上挤)
            v = t["ret"] if t["reason"] == "open" else t["net"]
            nm, cd = name_pair(t["code"], t["name"])
            return (f'<li data-code="{html.escape(t["code"])}" tabindex="0" role="button"><span class="pp-nm"><b>{html.escape(nm)}</b><small>{html.escape(cd)}</small></span>'
                    f'<span class="pp-mid"><small>{md(t["entry_date"])} · {fmt_price(t["entry"])} → {fmt_price(t["exit"])}</small>'
                    f'<span class="bt-st {t["reason"]}">{status[t["reason"]]} · {t["days"]} 天</span></span>'
                    f'<span class="pp-ret num {cls(v)}">{pct_text(v, 1)}<small>{rm(v)}</small></span></li>')
        kpi = (f'<p class="pp-kpi">{len(pp["trades"])} 笔 · 持有 {len(held)}/{bt["slots"] or "不限"}'
               + (f' · 已卖 <b class="{cls(ps["total"])}">{rm(ps["total"])}</b>' if done else "")
               + (f' · 浮动 <b class="{cls(open_rm)}">{rm(open_rm)}</b>' if held else "")
               + (f' · 胜率 {pct(ps["win_rate"])}' if done else "") + '</p>')
        body = (f'<ul class="pp-list">{"".join(prow(t) for t in held + done)}</ul>' if pp["trades"]
                else f'<p class="hint">{md(pp["start"])} 以后的信号才会买进，还没有交易。</p>')
        paper_html = f'<div class="bt-paper"><h5>{label("模拟账户", "paper")} <span class="pp-from">{md(pp["start"])} 起</span></h5>{kpi}{body}</div>'
    ev = bt.get("every")
    every_html = (f'<p class="bt-every"{tip_attrs("every")}><span class="tl">每个信号都买</span>'
                  f'<span>{ev["n"]} 笔 · 胜率 {pct(ev["win_rate"])} · 期望 <b class="{cls(ev["avg"])}">{pct_text(ev["avg"], 2)}</b></span></p>') if ev and ev["n"] else ""
    if h10 and h10["avg"] is not None and h10["base_avg"] is not None:
        vs = (f'<p class="bt-every"{tip_attrs("forward")}><span class="tl">持有 10 天</span>'
              f'<span>平均 <b class="{cls(h10["avg"])}">{pct_text(h10["avg"], 2)}</b> · 基准 {pct_text(h10["base_avg"], 2)}'
              f' · 超额 <b class="{cls(diff(h10["avg"], h10["base_avg"]))}">{pct_text(diff(h10["avg"], h10["base_avg"]), 2)}</b></span></p>')
    # 上面只放 4 个数字 (账户全部交易)；三个时间窗口的对照表收进「详细数据」
    kpis = [("胜率", "winrate", pct(a["win_rate"]), "", f'{a["closed"]} 笔已结算'),
            ("期望值", "expectancy", pct_text(a["avg"], 2), cls(a["avg"]), f'每笔 {rm(a["avg"])}'),
            ("合计盈亏", "netpl", rm(a["total"]), cls(a["total"]), f'每笔投入 {rm(100, False)}'),
            ("最大回撤", "mdd", pct_text(a["mdd_pct"], 1), "change-down" if a["mdd"] else "", f'同时最多 {a["slots"]} 笔')]
    kpi_html = '<dl class="bt-kpi">' + "".join(f'<div{tip_attrs(g)}><dt class="tl">{zh}</dt><dd class="{c}">{v}</dd><small>{sub}</small></div>'
                                              for zh, g, v, c, sub in kpis) + '</dl>'
    rule_tip = "\n".join([f"进场：{strategy_note_text()}" + (" (任何一套命中都算)" if len(STRATEGY["strategies"]) > 1 else ""),
                          (f"仓位：最多同时 {bt['slots']} 笔，满了新信号跳过 (这段期间 {bt['signals']} 个信号，满仓跳过 {bt['skipped']} 个)；同一天先买相对量高的"
                           if bt.get("slots") else "仓位：不限 (每个信号都买)"),
                          f"离场：{' / '.join(exit_labels(bt['exit']))}",
                          f"成本：来回 {bt['cost']:g}% · 每笔 {rm(100, False)} · {period} · {bt['stocks']} 支"])
    return f"""<div class="bt" id="sec-backtest">
  <div class="bt-head"><h4>策略回测 <i>Backtest</i>{info_btn("backtest", "策略回测", rule_tip)}</h4>
    <span class="bt-sub">{period} · {a['n']} 笔{f" · {bt['slots']} 仓" if bt.get("slots") else ""}</span>
    <button type="button" class="sp-btn bt-custom" data-act="my-holdings">我的持仓 ›</button>
    <button type="button" class="sp-btn bt-custom" data-act="custom-backtest">自定义回测 ›</button></div>
  {kpi_html}
  {paper_html}
  {every_html}
  {vs}
  <details class="bt-more"><summary>详细数据</summary>
    {h5("按月份", "By period")}
    {windows}
    {h5("全部", f"All · {period}")}
    <dl class="bt-tiles">{tiles_html}</dl>
    {h5("月度表现", "Monthly", "monthly")}
    <div class="bt-table-wrap"><table class="bt-table"><thead><tr><th>月份</th><th class="num">笔数</th><th class="num">胜率</th>
      <th class="num">期望值</th><th class="num">PF</th><th class="num">回撤</th></tr></thead><tbody>{month_rows}</tbody></table></div>
    {h5("固定天数涨跌", "Forward Returns", "forward")}
    <div class="bt-table-wrap"><table class="bt-table"><thead><tr><th>持有</th><th class="num">信号平均</th><th class="num">胜率</th>
      <th class="num">基准</th><th class="num">超额</th><th class="num">笔数</th></tr></thead><tbody>{hz_rows}</tbody></table></div>
    {h5("风险与报酬", "Risk / Reward")}
    <dl class="bt-risk">{risk_html}</dl>
    {h5("离场原因", "Exit Reasons", "exit")}
    <div class="bt-chips">{exits}</div>
    {h5("收益分布", "Distribution", "dist")}
    <div class="bt-dist">{dist}</div>
    {recent}
  </details>
</div>"""


def build_board_html(board):
    """公司公告栏：报告里的股票最近 ANN_BOARD_DAYS 天的公告；分类筛选、点股票名打开完整图表由 report.js 处理"""
    official = BURSA_ANN_PAGE if MARKET_ID == "MY" else "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent"
    source = "Bursa 官网" if MARKET_ID == "MY" else "SEC EDGAR"
    cat_label = dict(ANN_CATS)
    count = ""
    if not board:
        body = f'<p class="hint">这次没有抓到公告 · <a href="{official}" target="_blank" rel="noopener">{source} ↗</a></p>'
    else:
        counts = {}
        for it in board:
            counts[it["cat"]] = counts.get(it["cat"], 0) + 1
        chips = [f'<button type="button" class="ann-chip" data-cat="" aria-pressed="true">全部 <small>{len(board)}</small></button>']
        chips += [f'<button type="button" class="ann-chip" data-cat="{c}" aria-pressed="false">{label} <small>{counts[c]}</small></button>'
                  for c, label in ANN_CATS if counts.get(c)]
        items = "".join(
            f'<li class="ann-item" data-cat="{it["cat"]}"><time datetime="{it["date"]}">{it["date"][5:].replace("-", "/")}</time>'
            f'<button type="button" class="ann-stock{" sig" if it["signal"] else ""}" data-code="{html.escape(it["code"])}" title="{html.escape(it["name"])}">{html.escape(display_name(it["code"], it["name"]))}</button>{chip_code(it["code"], it["name"])}'
            f'<span class="ann-cat">{cat_label.get(it["cat"], "其他")}</span>'
            f'<a href="{html.escape(it["link"])}" target="_blank" rel="noopener noreferrer">{html.escape(it["title"])}</a></li>'
            for it in board)
        body = (f'<div class="ann-filter" role="toolbar" aria-label="公告分类">{"".join(chips)}</div>'
                f'<ul class="ann-board" id="ann-board">{items}</ul>'
                f'<p class="hint ann-src">来源 <a href="{official}" target="_blank" rel="noopener">{source} ↗</a></p>')
        count = f' <span class="section-count">({len(board)})</span>'
    return (f'<h2 class="section" id="sec-ann">公司公告{count}'
            f'{info_btn("ann", "公司公告", f"报告里的股票最近 {ANN_BOARD_DAYS} 天的公告 ({source})")}</h2>{body}')


# === 7. 生成 HTML 报告 (只有命中信号的股票画 K 线图，其余用表格) ===
def build_html_report(stocks, downloads=None, table_charts_version=None, market=None, backtest=None, board=None, card_charts=None):
    now_dt = datetime.now(LOCAL_TZ)
    now = now_dt.strftime("%Y-%m-%d %H:%M")
    state = market_state(now_dt)
    delay = ((market or {}).get("breadth") or {}).get("delay")
    mfe_median = backtest["all"].get("mfe_median") if backtest else None
    meta = {}  # 每支股票给 report.js 用的数字 (详情顶部的市值 / 市盈率、计算器、自选列表)

    cards = []
    chips = []
    focus_new = REPORT_FOCUS["new"] = []  # 首页「今天关注」的新增信号 (终端版也用这一份，见 terminal_site)
    take_pct = STRATEGY["exit"].get("take_pct") or 0
    chart_payload = {}
    table_rows = []
    no_data_count = 0

    for s in stocks:
        code = s["symbol"].split(".")[0]
        data = s["data"]

        if data is None:
            no_data_count += 1
            continue

        turnover = data.get("turnover") or data["close"] * data["volume"]
        q = QUOTE_META.get(s["symbol"]) or {}
        m = {"n": s["name"], **({"fn": short_company_name(code, s["name"])} if MARKET_ID != "US" and short_company_name(code, s["name"]) != s["name"] else {}), "p": data["close"], "c": round(change_pct_of(data), 2), "t": round(turnover), "sig": 1 if s["matched"] else 0}
        for key, v in (("a", data.get("turnover_avg20")), ("atr", data.get("atr_pct")), ("sar", data.get("sar")),
                       ("rsi", data.get("rsi")), ("l", data.get("listed_days")), ("mc", q.get("mcap")), ("pe", q.get("pe")),
                       ("dy", q.get("dy")), ("hi", q.get("hi52")), ("lo", q.get("lo52"))):
            if v is not None:
                m[key] = round(v, 4) if isinstance(v, float) else v
        if q.get("earnings"):
            m["e"] = q["earnings"]
        meta[code] = m

        if not s["matched"]:
            # 昨收也四舍五入到 3 位再比 (现价已经是 3 位)：不然价格没变的股票会因为浮点尾数算出 -0.00% 并显示成红色
            prev_close = round(data["prev_close"], 3) if data["prev_close"] else None
            change_pct = (data["close"] - prev_close) / prev_close * 100 if prev_close else 0
            if change_pct > 0:
                change_class, change_sign = "change-up", "+"
            elif change_pct < 0:
                change_class, change_sign = "change-down", ""
            else:
                change_class, change_sign = "change-neutral", ""

            # 迷你走势图: 优先用日内 5 分钟数据 (基准线=昨收)，拿不到就退回近 30 日收盘价
            intraday = s.get("intraday")
            if intraday:
                # Yahoo 的 5 分钟线会比最新成交价慢一点 (run #209 里 HEGROUP 当天 +0.94%，但最后一根 5 分钟线
                # 还在昨收下面，走势图被画成红色)。把最新价补在最后，线的终点=现价，颜色就跟"涨跌%"一致
                if intraday[-1] != data["close"]:
                    intraday = intraday + [data["close"]]
                spark = build_sparkline(intraday, baseline=prev_close)
                spark_title = "今日走势 (虚线=昨收)"
            else:
                spark = build_sparkline([c["close"] for c in data["candles"][-30:]])
                spark_title = "近 30 日走势"

            name = html.escape(s["name"])
            fname = html.escape(short_company_name(code, s["name"]))
            rel_vol = data.get("rel_volume")
            if rel_vol is None:
                rel_vol_cell = '<td class="num col-relvol" data-label="相对量" data-value="-1">—</td>'
            elif rel_vol >= 20:  # 平时几乎没成交的股票，今天一有量倍数就几十上百，照实显示会误导
                rel_vol_cell = (f'<td class="num col-relvol relvol-high relvol-odd" data-label="相对量" data-value="{rel_vol}" '
                                f'title="相对量 {rel_vol:.1f} 倍：平时成交很少，倍数容易虚高">20+</td>')
            else:
                rel_vol_cell = (f'<td class="num col-relvol{" relvol-high" if rel_vol >= 2 else ""}" data-label="相对量" '
                                f'data-value="{rel_vol}">{rel_vol:.2f}</td>')
            sar_pill = sar_pill_html(data["sar_bullish_now"])
            sar_value = -1 if data["sar_bullish_now"] is None else int(data["sar_bullish_now"])
            ema = data["ema20_latest"]
            ema_cell = (
                f'<td class="num col-ema {"change-up" if data["close"] > ema else "change-down"}" data-label="EMA20" data-value="{ema}">{fmt_price(ema)}</td>'
                if ema is not None else '<td class="num col-ema" data-label="EMA20" data-value="-1">—</td>'
            )
            new_badge = history_badge(data) + tick_badge(data["close"]) + ('<span class="pool-new" title="今天第一次进股票池">新进</span>' if s.get("pool_new") else "")
            flags = (f'data-new="{1 if s.get("pool_new") else 0}" data-sar="{sar_value}" data-rv="{rel_vol if rel_vol is not None else -1}" '
                     f'data-rsi="{fmt_num(data["rsi"], "{}", "-1")}" data-px="{data["close"]}"')

            # 马股: 徽章 = 名称、灰字 = 代号；美股公司全名太长 (Micron Technology, Inc.)，手机上会把代号挤掉 → 徽章 = 代号、灰字 = 公司名
            main_label, sub_label = (html.escape(x) for x in name_pair(code, s["name"]))
            if s.get("in_pool", table_ok(s["symbol"], data)): table_rows.append((data["volume"], f"""<tr data-search="{code.lower()} {name.lower()} {fname.lower()}" data-code="{code}" data-name="{fname}" tabindex="0" {flags}>
                <td class="idx-cell"></td>
                <td class="stock-cell" data-value="{main_label}"><span class="ticker">{main_label}</span><span class="stock-code">{sub_label}</span>{new_badge}</td>
                <td class="spark-cell" title="{spark_title}">{spark}</td>
                <td class="num col-price" data-value="{data['close']}">{fmt_price(data['close'])}<span class="unit">{MKT['currency']}</span></td>
                <td class="num col-change {change_class}" data-value="{change_pct}">{change_sign}{change_pct:.2f}%</td>
                <td class="num col-vol" data-label="成交量" data-value="{data['volume']}" title="{data['volume']:,} 股">{fmt_compact(data['volume'])}</td>
                {rel_vol_cell}
                <td class="num col-rsi" data-label="RSI" data-value="{fmt_num(data['rsi'], '{}', '-1')}">{fmt_num(data['rsi'], '{:.1f}')}</td>
                <td class="col-sar" data-label="SAR" data-value="{sar_value}">{sar_pill}</td>
                {ema_cell}
            </tr>"""))
            continue

        chart_id = f"chart-{code}"
        bars = {k: v for k, v in (data.get("chart_history") or {}).items() if k not in INTRADAY_SOURCES}
        if "1d" not in bars:
            # 多周期数据整个抓不到时，至少用策略那份 90 天日线把"天"画出来
            candles = data["candles"]
            bars["1d"] = {
                "t": [calendar.timegm(datetime.strptime(c["time"], "%Y-%m-%d").timetuple()) for c in candles],
                "o": [c["open"] for c in candles], "h": [c["high"] for c in candles],
                "l": [c["low"] for c in candles], "c": [c["close"] for c in candles],
                "v": [c["volume"] for c in candles],
            }
        chart_payload[chart_id] = {"bars": bars}
        card = (card_charts or {}).get(code)
        if card:  # 分时在另外的文件 (选了分时周期才下载)
            chart_payload[chart_id].update({"intra": card["keys"], "iu": f"charts/card/{code}.json?v={card['v']}"})

        prev_close = round(data["prev_close"], 3) if data["prev_close"] else None
        change = data["close"] - prev_close if prev_close else 0
        change_pct = change / prev_close * 100 if prev_close else 0
        change_class = "change-up" if change > 0 else "change-down" if change < 0 else "change-neutral"
        sign = "+" if change > 0 else ""
        # 上榜理由 = strategy.json 的每条条件 (价格比价格的写高出多少)，加上今天的量是平时几倍
        close, ema, sar = data["close"], data["ema20_latest"], data.get("sar")
        rel_vol = data.get("rel_volume")
        multi = len(STRATEGY["strategies"]) > 1
        groups = data.get("rule_tags") or [(st["name"], st["labels"]) for st in STRATEGY["strategies"][:1]]
        tags_html = " ".join(
            (f'<b class="strat-badge">{html.escape(name)}</b> ' if multi else "")
            + " · ".join(f'<span title="后台策略的条件 (strategy.json)">{html.escape(x)}</span>' for x in tags)
            for name, tags in groups)
        if rel_vol is not None:
            tags_html += f' · <span title="今天成交量是前 20 天平均的几倍">量 {rel_vol:.1f}×</span>'
        strat_idx = " ".join(str(k) for k, st in enumerate(STRATEGY["strategies"]) if st["name"] in (data.get("strategy_hits") or []))
        # 风险报酬 (都是数字，不是建议)：风险 = 现价跌到最近的离场线 (SAR / 浮动 HL / 回调红K / 止损 %) 要跌多少；
        # 报酬参考 = 回测里同类信号期间最大涨幅的中位数
        stop_ref = data.get("stop_ref")
        risk = (close - stop_ref[0]) / close * 100 if stop_ref and stop_ref[0] < close else None
        rr = mfe_median / risk if mfe_median and risk else None
        sar_pill = sar_pill_html(data["sar_bullish_now"]) + (f' <span class="q-sub">{fmt_price(sar)}</span>' if sar else "")
        # (名称, 数值, 名词解释, 这支股票专用的说明)：有说明的格子名称带虚线，点一下弹出 (不在卡片上写一大段字)
        quote_items = [
            ("成交额", fmt_compact(turnover), "", ""),
            ("相对量", f"{rel_vol:.2f}×" if rel_vol is not None else "—", "relvol", ""),
            ("RSI(14)", fmt_num(data["rsi"], "{:.1f}"), "", ""),
            ("EMA20", fmt_num(ema, PRICE_PATTERN), "", ""),
            ("50日均线", fmt_num(data["sma50"], PRICE_PATTERN), "", ""),
            ("SAR", sar_pill, "", ""),
            ("ATR(14)", pct_text(data.get("atr_pct"), 1, plus=False), "atr", ""),
            ("风险", pct_text(-risk, 1) if risk else "—", "risk",
             f"最近的离场线：{stop_ref[1]} {fmt_price(stop_ref[0])}" if stop_ref else "现价下方没有离场线"),
            ("R/R", f"{take_pct / risk:.1f}" if take_pct and risk else "—", "rr",
             (f"策略目标 +{take_pct:g}% ÷ 到最近更高低点的风险 {risk:.1f}%" if take_pct and risk else "策略没有设目标")
             + (f"。历史参考 (回测同类信号期间最大涨幅中位数 {pct_text(mfe_median, 1)}) = 1 : {rr:.1f}，不是计划" if mfe_median and rr else "")),
        ]
        quote_grid = "".join(f'<div{tip_attrs(g, t) if g or t else ""}><dt>{k}</dt><dd>{v}</dd></div>' for k, v, g, t in quote_items)
        focus_new.append({
            "code": code, "name": s["name"], "price": data["close"], "chg": round(change_pct, 2), "date": data.get("last_date"),
            "strat": [name for name, _ in groups], "why": [x for _, tags in groups for x in tags], "rv": round(rel_vol, 2) if rel_vol is not None else None,
            "stop": round(stop_ref[0], 4) if stop_ref and stop_ref[0] < close else None, "stop_by": stop_ref[1] if stop_ref and stop_ref[0] < close else None,
            # 目标 = 策略里设的止盈 / 锁利润线 (take_pct)；报酬风险比 = 这个 % ÷ 到最近更高低点的风险 %；策略没设 take_pct 就没有目标
            "target": round(close * (1 + take_pct / 100), 4) if take_pct else None, "tp": take_pct or None, "rr": round(take_pct / risk, 1) if take_pct and risk else None,
            "mfe": mfe_median, "hist_rr": round(rr, 1) if rr else None})
        live_badge = '<span class="live-badge" title="盘中信号：用的是还没收完的日线，收盘前可能消失">盘中</span>' if state == "live" else ""

        # 图表下方只放数据 (quote)，不放说明文字/图例/符号；AI 点评只保留在下载的 Excel/PDF 里
        chips.append(f'''<button type="button" class="sym-chip" data-strats="{strat_idx}" aria-current="false"><b>{html.escape(display_name(code, s['name']))}</b>{chip_code(code, s['name'])}'''
                     f'''<span class="sym-price">{fmt_price(data['close'])}</span><span class="{change_class}">{sign}{change_pct:.2f}%</span></button>''')
        cards.append(f"""<section class="card" data-chart="{chart_id}" data-strats="{strat_idx}" aria-roledescription="卡片" aria-label="{html.escape(s['name'])} {code}">
            <div class="card-head">
                <h2>{html.escape(display_name(code, s['name']))}{'' if display_name(code, s['name']) == code else f' <span class="code">{code}</span>'}{history_badge(data)}{live_badge}</h2>
                <div class="card-price"><b>{fmt_price(data['close'])}</b> <span class="{change_class}">{sign}{fmt_price(change)} ({sign}{change_pct:.2f}%)</span></div>
            </div>
            <p class="card-tags">{tags_html}</p>
            {news_digest_html(s)}
            <p class="tf-note" id="{chart_id}-tfnote" hidden></p>
            <div class="chart-wrap">
                <div id="{chart_id}" class="chart"></div>
                <div class="chart-legends" id="{chart_id}-legends"></div>
            </div>
            <div class="quote">
                <div class="quote-live" id="{chart_id}-live"></div>
                <dl class="quote-grid">{quote_grid}</dl>
            </div>
        </section>""")

    # 默认按成交量从高到低排 (9/26 用户要求：表格显示成交量、不显示成交额；成交额在点开的图表里)，点表头 / 排序下拉框仍然可以改
    table_rows = [row for _, row in sorted(table_rows, key=lambda r: r[0], reverse=True)]

    # 放进 <script> 里，"</" 转义掉，免得名字里万一有 "</script>" 把脚本截断
    chart_json = json.dumps(chart_payload, separators=(",", ":")).replace("</", "<\\/")
    no_data_note = f"另有 {no_data_count} 支股票数据不足，没有列入" if no_data_count else ""
    downloads_html = build_downloads_html(downloads)
    dashboard_html = build_dashboard_html(len(cards), len(cards) + len(table_rows), f"{now} ({MKT['tz_label']})", downloads_html)
    page_meta = {"stocks": meta, "lot": MKT["lot_size"], "cur": MKT["currency"], "sym": CURRENCY_SYMBOL, "state": state,
                 "usd_myr": (market or {}).get("usd_myr"),
                 "bt": {k: backtest["all"].get(k) for k in ("mfe_median", "risk_median", "win_rate", "avg")} if backtest else None,
                 # 后台策略 (strategy.json)：网页「后台默认策略」模板、「自定义回测」的默认值、「设为后台信号」都读这一份
                 "strategy": strategy_meta(), "repo": REPO_SLUG,
                 "cost_default": MKT["round_trip_cost_pct"],
                 # 首页「今天关注」：今天新出现的信号 + 之前信号的后续 (持续 / 接近风险线 / 已离场)；confirmed = 收盘确认 (盘中的信号收盘前可能消失)
                 "focus": {"date": backtest["to"] if backtest else None, "confirmed": state != "live", "new": focus_new,
                           "follow": (backtest or {}).get("follow") or [],
                           "strategies": [{"name": st["name"], "labels": st["labels"], "match": match_text(st)} for st in STRATEGY["strategies"]],
                           "exit": exit_labels(STRATEGY["exit"])}}
    meta_json = json.dumps(page_meta, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    market_html = build_market_html(market, stocks)
    backtest_html = build_backtest_html(backtest)
    board_html = build_board_html(board or [])
    # 马股 / 美股两个页面共用 report.js，市场差异全部放在 <body> 的 data-* 里给脚本读
    body_attrs = (f'data-market="{MARKET_ID}" data-session-start="{MKT["session_start"]}" data-price-dp="{PRICE_DP}" '
                  f'data-search-hint="{html.escape(MKT["search_hint"])}" '
                  f'data-table-charts="{f"charts/table.json?v={table_charts_version}" if table_charts_version else ""}"')

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
{UI_REDIRECT_JS if MARKET_ID == "MY" else ""}<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f9f9f7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0d0d0d" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{MKT['name']}报告">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="{ASSET_PREFIX}icons/icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="{ASSET_PREFIX}icons/apple-touch-icon.png">
<title>{MKT['title']}</title>
<script src="{ASSET_PREFIX}vendor/lightweight-charts.js?v=5.2.1"></script>
<style>
  /* 🎨 图表配色：想换颜色直接改这里的 hex 值即可 (--up / --down / --ema) */
  :root {{
    color-scheme: light;
    --page: #f9f9f7;
    --surface: #fcfcfb;
    --text-primary: #0b0b0b;
    --text-secondary: #52514e;
    --muted: #6f6d68;   /* 浅色背景上的灰字: 对比度约 4.9:1 (以前 #898781 只有 3.4:1，小字看不清) */
    --gridline: #e1e0d9;
    --border: rgba(11,11,11,0.10);
    --up: #0ca30c;      /* 阳线(上涨) 边框+影线颜色，空心 */
    --down: #d03b3b;    /* 阴线(下跌) 实心颜色 */
    --ema: #4a3aa7;     /* 强调色 (选中的标签、按钮…) */
    --ema-line: #b59f5b; /* 图表上 EMA20 / 线形图的默认颜色：柔和的卡其色 */
    /* 字体：英文 / 数字用等宽无衬线 (列对得齐)，中文用宋体；等宽字体没有汉字，浏览器逐字回退到后面的宋体 */
    --font: ui-monospace, "SF Mono", "JetBrains Mono", "IBM Plex Mono", Menlo, Consolas, "PingFang SC", "HarmonyOS Sans SC", "Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", sans-serif, monospace;
    /* 字号阶梯 (rem，1rem = 16px)：12 / 13 / 14 / 16 / 20 / 24 —— 12px 是宋体在手机上还看得清的下限，16px 是输入框的下限 (iOS 不会自动放大页面)；
       每一级约 ×1.15–1.25。用法：xs = 注脚 / 单位 / 说明，sm = 表格和标签，md = 正文和一行一行的内容，lg = 关键数字和输入，xl = 大数字 / 小标题，xxl = 页面标题 */
    --fs-xs: 0.75rem; --fs-sm: 0.8125rem; --fs-md: 0.875rem; --fs-lg: 1rem; --fs-xl: 1.25rem; --fs-xxl: 1.5rem;
    /* 字重：400 正文 · 500 标签 · 600 数字和标题 (宋体没有更粗的字形，不用 700) */
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      color-scheme: dark;
      --page: #0d0d0d;
      --surface: #1a1a19;
      --text-primary: #ffffff;
      --text-secondary: #c3c2b7;
      --muted: #898781;
      --gridline: #2c2c2a;
      --border: rgba(255,255,255,0.10);
      --up: #0ca30c;
      --down: #e66767;
      --ema: #9085e9;
      --ema-line: #d1bf84;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 1.5rem;
    background: var(--page);
    color: var(--text-primary);
    font-family: var(--font);
    font-size: var(--fs-md);
    line-height: 1.5;
    font-variant-numeric: tabular-nums;   /* 数字等宽：上下两行的价格、百分比小数点对齐 */
    font-weight: 400;
    -webkit-text-size-adjust: 100%;
  }}
  button, input, select, textarea {{ font-family: inherit; }}
  b, strong, th, h1, h2, h3, h4, h5, h6 {{ font-weight: 600; }}
  small {{ font-size: var(--fs-xs); }}
  table td.num, table th.num, .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  h1 {{ margin: 0 0 0.25rem; font-size: var(--fs-xxl); }}
  .updated {{ color: var(--text-secondary); margin: 0 0 1.5rem; }}
  .site-footer {{
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1px solid var(--border);
    color: var(--muted);
    font-size: var(--fs-xs);
    line-height: 1.6;
  }}
  .site-footer p {{ margin: 0 0 0.25rem; }}
  .site-footer a {{ color: inherit; }}
  .site-footer .legal summary {{ cursor: pointer; margin-top: 0.3rem; }}
  .site-footer .legal p {{ margin: 0.4rem 0 0; }}
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1rem;
  }}
  .card-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.5rem;
  }}
  h2 {{ margin: 0; font-size: var(--fs-lg); }}
  .code {{ color: var(--muted); font-weight: normal; font-size: var(--fs-md); }}
  .no-data {{ color: var(--muted); }}
  .change-up {{ color: var(--up); font-weight: 600; }}
  .change-down {{ color: var(--down); font-weight: 600; }}
  .change-neutral {{ color: var(--muted); }}
  h2.section {{ font-size: var(--fs-lg); margin: 2rem 0 1rem; }}
  h2.section.with-sub {{ margin-bottom: 0.2rem; }}
  .section-count {{ color: var(--muted); font-weight: normal; font-size: var(--fs-md); }}
  .table-wrap {{ overflow-x: auto; }}
  table.data-table {{
    width: 100%;
    border-collapse: collapse;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    font-size: var(--fs-md);
  }}
  table.data-table th, table.data-table td {{
    padding: 0.5rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }}
  table.data-table th {{
    cursor: pointer;
    color: var(--text-secondary);
    user-select: none;
  }}
  table.data-table th:hover {{ color: var(--text-primary); }}
  table.data-table .arrow {{ display: inline-block; width: 0.9em; color: var(--text-primary); }}
  table.data-table tbody tr:hover {{ background: var(--page); }}
{UI_CSS}
{CARD_CSS}
{TABLE_CSS}
{DOWNLOADS_CSS}
{DASH_CSS}
{STRATEGY_CSS}
{MARKET_CSS}
{TOOLS_CSS}
{FOCUS_CSS}
</style>
</head>
<body {body_attrs}>
<header class="topbar">
  <button type="button" class="dash-btn" id="dash-btn" aria-label="导航：市场、概览、工具、自选、筛选器种类、下载" aria-controls="dash" aria-expanded="false">☰</button>
  <h1>{MKT['title']}</h1>
</header>
<p class="updated">更新时间 {now} ({MKT['tz_label']}) {state_badge_html(state, delay)}</p>
<section class="focus" id="sec-focus" aria-labelledby="sec-focus-h">
  <h2 class="section" id="sec-focus-h">今天关注 <span class="section-count fc-date"></span></h2>
  <div class="fc-body"><p class="hint">载入中…</p></div>
</section>
{dashboard_html}
{market_html}

<h2 class="section with-sub" id="sec-screener">筛选器</h2>
{TEMPLATE_BAR_HTML}
<div class="strategy-panel" id="strategy-panel"></div>

<h3 class="subsection" id="sec-signals">{html.escape(" / ".join(st["name"] for st in STRATEGY["strategies"]))} <span class="section-count">· {len(cards)}</span>{info_btn("backend", "后台信号", strategy_note_text())}</h3>
{backtest_html}
{build_screener_html(cards, chips)}

{board_html}

<h2 class="section" id="sec-table">股票池 <span class="section-count">· {len(table_rows)}</span>{info_btn("table", "其余股票", no_data_note)}</h2>
<div class="table-toolbar">
  <div class="tf-chips" id="table-chips" role="group" aria-label="快速筛选">
    <button type="button" class="tf-chip" data-f="watch" aria-pressed="false">★ 自选</button>
    <button type="button" class="tf-chip" data-f="sar" aria-pressed="false">SAR 多头</button>
    <button type="button" class="tf-chip" data-f="new" aria-pressed="false">今天新进</button>
    <button type="button" class="tf-chip" data-f="rv" aria-pressed="false">放量 ≥ 2×</button>
    <button type="button" class="tf-chip" data-f="rsilo" aria-pressed="false">RSI &lt; 30</button>
    <button type="button" class="tf-chip" data-f="rsihi" aria-pressed="false">RSI &gt; 70</button>
    <button type="button" class="tf-chip" data-f="px" aria-pressed="false">{"排除 RM0.10 以下" if MARKET_ID == "MY" else "排除 $5 以下"}</button>{f'<button type="button" class="tf-chip" data-f="mc" aria-pressed="false">市值 ≤ {fmt_compact(STRATEGY["max_mcap"])}</button>' if STRATEGY["max_mcap"] else ""}
  </div>
  <select id="table-sort" class="table-sort" aria-label="排序">
    <option value="5:desc" selected>成交量 ↓</option>
    <option value="5:asc">成交量 ↑</option>
    <option value="4:desc">涨跌% ↓</option>
    <option value="4:asc">涨跌% ↑</option>
    <option value="6:desc">相对量 ↓</option>
    <option value="7:desc">RSI ↓</option>
    <option value="7:asc">RSI ↑</option>
    <option value="3:desc">价格 ↓</option>
    <option value="3:asc">价格 ↑</option>
    <option value="1:asc">{"名称" if MARKET_ID == "MY" else "代码"} A→Z</option>
  </select>
  <span id="table-count" class="table-count"></span>
</div>
<div class="table-wrap">
<table class="data-table" id="watchlist-table">
  <thead>
    <tr>
      <th data-type="none" class="idx-cell">#</th>
      <th data-type="text" class="stock-cell">股票 <span class="arrow"></span></th>
      <th data-type="none">走势</th>
      <th data-type="num" class="num">价格 <span class="arrow"></span></th>
      <th data-type="num" class="num">涨跌% <span class="arrow"></span></th>
      <th data-type="num" class="num" data-default-sort="desc" aria-sort="descending">成交量 <span class="arrow">▼</span></th>
      <th data-type="num" class="num">相对量 <span class="arrow"></span></th>
      <th data-type="num" class="num">RSI <span class="arrow"></span></th>
      <th data-type="num">SAR <span class="arrow"></span></th>
      <th data-type="num" class="num">EMA20 <span class="arrow"></span></th>
    </tr>
  </thead>
  <tbody>
{''.join(table_rows)}
  </tbody>
</table>
</div>

<footer class="site-footer">
  <p>© {datetime.now(LOCAL_TZ).year} {html.escape(company.load()['name'])} · 仅供研究参考，不构成投资建议 · 数据 Yahoo Finance</p>
  <!-- 图表库 Apache 2.0 NOTICE 要求的署名 + 链接，要放在看得到的地方 -->
  <p>K 线图 TradingView Lightweight Charts™ · Copyright (c) 2025 TradingView, Inc. · <a href="https://www.tradingview.com/" target="_blank" rel="noopener">tradingview.com</a></p>
  <details class="legal"><summary>版权与免责声明</summary>
    <p>本报告及其筛选策略、代码与分析方法版权所有 © {datetime.now(LOCAL_TZ).year} {html.escape(company.load()['name'])}，保留一切权利。未经书面授权，禁止复制、转载、二次分发或用于商业用途。</p>
    <p>行情数据来自公开渠道 (Yahoo Finance)，可能有延迟或错误，仅供个人研究参考，不构成投资建议。</p>
    <p>© {datetime.now(LOCAL_TZ).year} {html.escape(company.load()['name'])}. All rights reserved. This report and the underlying strategy/code are proprietary; unauthorized reproduction or redistribution is prohibited.</p>
    <p>K 线图: TradingView Lightweight Charts™ · Copyright (c) 2025 TradingView, Inc. · https://www.tradingview.com/ (Apache License 2.0)</p>
    <p><a href="{ASSET_PREFIX}terminal/legal.html">完整的使用条款、免责声明与隐私说明 ↗</a> (非 SC 持牌投资顾问；AI 生成内容可能有错漏)</p>
  </details>
</footer>

<script id="chart-data" type="application/json">{chart_json}</script>
<script id="report-meta" type="application/json">{meta_json}</script>
<script src="{ASSET_PREFIX}fold.js?v={report_js_version(FOLD_JS_PATH)}"></script>
<script src="{ASSET_PREFIX}i18n-gloss.js?v={report_js_version(I18N_GLOSS_PATH)}"></script>
<script src="{ASSET_PREFIX}i18n.js?v={report_js_version(I18N_JS_PATH)}"></script>
<script src="{ASSET_PREFIX}report.js?v={report_js_version()}"></script>
</body>
</html>"""

def write_manifest():
    """"添加到主屏幕"用的 manifest (每个市场一份，放在报告同一个目录；图标 docs/icons/ 两个市场共用)"""
    manifest = {
        "name": MKT["title"], "short_name": f"{MKT['name']}报告", "lang": "zh", "start_url": "./", "scope": "./",
        "display": "standalone", "background_color": "#0d0d0d", "theme_color": "#0d0d0d",
        "icons": [
            {"src": f"{ASSET_PREFIX}icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": f"{ASSET_PREFIX}icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": f"{ASSET_PREFIX}icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    with open(os.path.join(DOCS_DIR, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)


# === 8. 手机推送通知 (ntfy.sh) ===
def _notify_label(code, name):
    code = str(code or "")
    short = short_company_name(code, name) if MARKET_ID != "US" else (name or code)
    return f"{code} {short}".strip() if short and short != code else code


def notification_highlights(stocks=None, backtest=None):
    """从当天报告里抽出推送用的短名单：新信号、刚离场、接近风险线。"""
    new_signals = []
    for s in stocks or []:
        if s.get("matched"):
            code = str(s.get("symbol") or "").split(".")[0]
            new_signals.append(_notify_label(code, s.get("name") or code))
    exits, risks = [], []
    for item in (backtest or {}).get("follow") or []:
        label = _notify_label(item.get("code") or "", item.get("name") or "")
        status = item.get("status")
        if status == "out":
            reason = item.get("reason")
            exits.append(f"{label} ({reason})" if reason and reason != "open" else label)
        elif status == "near":
            hits = item.get("hits")
            extra = "、".join(str(x) for x in hits) if isinstance(hits, list) and hits else (
                f"距止损 {item['dist']}%" if item.get("dist") is not None else "")
            risks.append(f"{label} {extra}".strip() if extra else label)
    return new_signals, exits, risks


def send_notification(hits, stocks=None, backtest=None):
    if not NTFY_TOPIC:
        print("未设置 NTFY_TOPIC，跳过手机推送通知。")
        return False

    new_signals, exits, risks = notification_highlights(stocks, backtest)
    message = format_daily_message(hits, new_signals, exits, risks)
    ok = post_ntfy(
        NTFY_TOPIC,
        f"📢 {MKT['name']}报告已更新",
        message,
        click=REPORT_URL,
        tags=["chart_with_upwards_trend"],
    )
    if ok:
        print("手机推送已送出")
    return ok

# 判断今天是否为交易日的参考股：固定用流动性极佳的股票 (马股马银行、美股 SPY)，跟 WATCHLIST 具体内容无关
# (非交易日/公共假期时 yfinance 不会有当天的数据)
TRADING_DAY_REFERENCE = MKT["trading_ref"]


SCREENER_PAGE_SIZE = 250  # Yahoo screener 单次请求上限


def screener_query():
    """Yahoo screener 的查询条件：马股 = 地区 my (全部股票)；美股 = 地区 us + 纽交所/纳斯达克 + 市值门槛"""
    from yfinance import EquityQuery
    cfg = MKT["screener"]
    conditions = [EquityQuery("eq", ["region", cfg["region"]])]
    if cfg.get("exchanges"):
        conditions.append(EquityQuery("is-in", ["exchange", *cfg["exchanges"]]))
    if cfg.get("min_market_cap"):
        conditions.append(EquityQuery("gte", ["intradaymarketcap", cfg["min_market_cap"]]))
    return conditions[0] if len(conditions) == 1 else EquityQuery("and", conditions)


# screener 每支股票顺便带回来的基本资料 (不用另外请求)：市值、市盈率、股息率、52 周高低、财报日期、报价延迟…
# 页面上"今日市场"(全市场涨跌家数、52 周新高/新低) 和个股详情顶部那一行都用这里的数字；Yahoo 没给的字段就是 None
QUOTE_META = {}


def _num(v):
    try:
        v = float(v)
        return v if v == v and abs(v) != float("inf") else None
    except (TypeError, ValueError):
        return None


def quote_meta(q):
    dy = _num(q.get("trailingAnnualDividendYield"))
    dy = dy * 100 if dy is not None else _num(q.get("dividendYield"))  # 前者是小数 (0.045)，后者已经是百分比 (4.5)
    earnings = [_num(q.get(k)) for k in ("earningsTimestampStart", "earningsTimestamp", "earningsTimestampEnd")]
    return {
        "price": _num(q.get("regularMarketPrice")),
        "chg_pct": _num(q.get("regularMarketChangePercent")),
        "volume": _num(q.get("regularMarketVolume")),
        "mcap": _num(q.get("marketCap")),
        "pe": _num(q.get("trailingPE")),
        "dy": round(dy, 2) if dy is not None and 0 <= dy < 100 else None,
        "hi52": _num(q.get("fiftyTwoWeekHigh")),
        "lo52": _num(q.get("fiftyTwoWeekLow")),
        "earnings": [int(x) for x in earnings if x],
        "delay": _num(q.get("exchangeDataDelayedBy")),
        "state": q.get("marketState"),
    }


def market_breadth():
    """全市场 (screener 拿到的全部普通股，不只是进报告的) 涨跌家数、成交额、52 周新高 / 新低"""
    up = down = flat = highs = lows = 0
    turnover = 0.0
    for m in QUOTE_META.values():
        chg, price, vol = m["chg_pct"], m["price"], m["volume"]
        if chg is None or not vol:
            continue  # 今天没成交的不算
        if chg > 0.0001:
            up += 1
        elif chg < -0.0001:
            down += 1
        else:
            flat += 1
        if price:
            turnover += price * vol
            if m["hi52"] and price >= m["hi52"] * 0.999:
                highs += 1
            elif m["lo52"] and price <= m["lo52"] * 1.001:
                lows += 1
    total = up + down + flat
    if not total:
        return None
    delays = [m["delay"] for m in QUOTE_META.values() if m["delay"] is not None]
    return {"up": up, "down": down, "flat": flat, "total": total, "turnover": turnover, "highs": highs, "lows": lows,
            "delay": int(max(set(delays), key=delays.count)) if delays else None}


def fetch_indices():
    """大盘指数最近一个月的收盘价 (画迷你走势 + 今天涨跌)；拿不到的指数就不显示"""
    out = []
    for sym, label in MKT["indices"]:
        try:
            closes = [round(float(x), 2) for x in yf.Ticker(sym).history(period="1mo")["Close"].dropna()]
        except Exception as e:
            print(f"⚠️ 指数 {sym} 获取失败 ({type(e).__name__}: {e})")
            continue
        if len(closes) >= 2:
            out.append({"symbol": sym, "label": label, "last": closes[-1], "chg": closes[-1] - closes[-2],
                        "chg_pct": (closes[-1] / closes[-2] - 1) * 100, "spark": closes})
    return out


def fetch_usd_myr():
    """美元兑令吉汇率 (计算器换算用)，拿不到返回 None (网页上自己填)"""
    try:
        closes = yf.Ticker("MYR=X").history(period="5d")["Close"].dropna()
        return round(float(closes.iloc[-1]), 4) if len(closes) else None
    except Exception as e:
        print(f"⚠️ 美元汇率获取失败 ({type(e).__name__}: {e})")
        return None


def prefetch_quotes():
    """
    用 Yahoo screener 几个请求 (每页 250 支) 拿到整个市场的现价 + 当日成交量，
    成交量不够门槛的股票就不用再去下载 6 个月历史了 (马股实测约 70% 的股票会被门槛挡掉)。
    返回 (quotes, equities)：quotes = {symbol: (price, volume)}；equities = {symbol: 名称}，只算普通股
    (跟 scripts/fetch_watchlist.py 同一个规则)，马股用来找出清单里还没有的新上市股票，美股直接当扫描范围。
    screener 出错就返回两个空 dict，调用方会退回"逐支下载历史再判断"。
    """
    try:
        query = screener_query()
        quotes, equities, offset = {}, {}, 0
        for _ in range(20):  # 安全上限
            result = yf.screen(query, offset=offset, size=SCREENER_PAGE_SIZE, sortField="ticker", sortAsc=True)
            page = result.get("quotes", [])
            for q in page:
                symbol, price, volume = q.get("symbol"), q.get("regularMarketPrice"), q.get("regularMarketVolume")
                if symbol and price is not None and volume is not None:
                    quotes[symbol] = (round(float(price), 3), int(volume))
                if symbol and q.get("quoteType") == "EQUITY":
                    equities[symbol] = q.get("shortName") or q.get("longName") or symbol
                    QUOTE_META[symbol] = quote_meta(q)
            offset += SCREENER_PAGE_SIZE
            if not page or offset >= result.get("total", 0):
                break
        return quotes, equities
    except Exception as e:
        print(f"⚠️ screener 预筛选失败 ({e})，改为逐支下载历史数据再判断成交量")
        return {}, {}


def build_scan_list(equities):
    """
    马股: 扫描范围 = data/watchlist.json 清单 + screener 里有、清单里还没有的普通股 (多半是新上市)。
    清单只有手动跑 scripts/fetch_watchlist.py 才会更新，以前新股要等有人更新清单才会被扫描到。
    另外新股刚上市时 Yahoo 还没有名称，清单里名字就是代码 (例如 0468.KL)，这里顺便换成 screener 的新名称。
    美股: 没有清单，扫描范围就是 screener 找到的普通股 (市值门槛以上)；screener 出错时退回几支默认的大型股。
    """
    if not WATCHLIST:
        if equities:
            print(f"📋 screener 找到 {len(equities)} 支股票 ({MKT['universe']})")
            return [{"symbol": sym, "name": name} for sym, name in sorted(equities.items())]
        print(f"⚠️ screener 没拿到股票清单，这次只扫描默认的 {len(DEFAULT_WATCHLIST)} 支")
        return [dict(item) for item in DEFAULT_WATCHLIST]
    scan, known = [], set()
    for item in WATCHLIST:
        name = item["name"]
        if name == item["symbol"] and equities.get(item["symbol"], name) != name:
            name = equities[item["symbol"]]
        scan.append({"symbol": item["symbol"], "name": name})
        known.add(item["symbol"])
    new = [{"symbol": sym, "name": name} for sym, name in sorted(equities.items()) if sym not in known]
    if new:
        shown = "、".join(f"{x['name']} ({x['symbol']})" for x in new[:10]) + (" …" if len(new) > 10 else "")
        print(f"🆕 screener 里有 {len(new)} 支清单里没有的股票 (多半是新上市)，一起扫描: {shown}")
    return scan + new


def fetch_stock(symbol):
    """线程池里跑的单支股票任务：日线 + 指标；会进表格的股票顺便抓日内走势 (塞在 data["intraday"] / ["intraday_bars"])。"""
    data = get_stock_data(symbol)
    if data and not data.get("low_volume") and not check_strategy(data)[0]:
        data["intraday"], data["intraday_bars"] = get_intraday(symbol)
    return data


def is_trading_day(today_local):
    # 只需要知道最新一根日线是不是今天 (交易所当地日期)，抓 5 天就够了，不用拉 6 个月再算一遍全部指标
    try:
        df = yf.Ticker(TRADING_DAY_REFERENCE).history(period="5d")
        return len(df) > 0 and df.index[-1].strftime("%Y-%m-%d") == today_local
    except Exception as e:
        print(f"交易日判断失败 ({e})，按非交易日处理")
        return False

# === 主程序 ===
def main():
    today_local = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d")
    print(f"开始扫描{MKT['name']} ({today_local} {MKT['tz_label']})...")

    print(f"🎯 {strategy_note_text()}；离场: {' / '.join(exit_labels(STRATEGY['exit']))}；成本 {STRATEGY['cost']:g}%"
          + ("" if STRATEGY["custom"] else " (默认策略)"))
    if STRATEGY_NOTE:
        print(f"⚠️ {STRATEGY_NOTE}")

    if FORCE_RUN:
        print("⚠️ FORCE_RUN 模式：跳过交易日检查，直接用最新可用数据扫描 (用于测试)。")
    elif not is_trading_day(today_local):
        print(f"今天 ({today_local}) 非交易日或数据尚未更新，跳过本次扫描。")
        return

    # 第 1 步: screener 几个请求拿全市场现价+成交量，成交量不够的直接判定忽略，不用下载历史
    t_pre = time.perf_counter()
    quotes, equities = prefetch_quotes()
    scan_list = build_scan_list(equities)
    prefiltered = {}
    for item in scan_list:
        q = quotes.get(item["symbol"])
        if q and q[1] < report_volume_for(q[0]):  # 11/10 修：以前用信号门槛，1M~5M 的低价股在这里就被丢掉，进不了股票池
            prefiltered[item["symbol"]] = {"symbol": item["symbol"], "low_volume": True, "close": q[0],
                                           "volume": q[1], "threshold": report_volume_for(q[0])}
    pre_secs = time.perf_counter() - t_pre
    print(f"screener 预筛选: 拿到 {len(quotes)} 支报价，其中 {len(prefiltered)} 支成交量不够、不用下载历史")

    # 第 2 步: 剩下的才并发下载 6 个月历史 + 算指标。screener 里没有的股票也走这一步 (在这里再判断成交量)。
    # 日线和日内走势放在同一个线程里抓：一支股票过了成交量门槛、又没命中信号 (会进表格)，就接着抓日内数据。
    t_fetch = time.perf_counter()
    symbols = [item["symbol"] for item in scan_list if item["symbol"] not in prefiltered]
    print(f"并发抓取 {len(symbols)} 支股票的历史数据 (并发数: {FETCH_WORKERS}) ...")
    with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as executor:
        fetched_map = dict(zip(symbols, executor.map(fetch_stock, symbols)))
    fetched = [prefiltered.get(item["symbol"]) or fetched_map.get(item["symbol"]) for item in scan_list]
    fetch_secs = time.perf_counter() - t_fetch

    t_filter = time.perf_counter()
    stocks = []
    low_volume_by_tier = {}
    no_data = 0
    deepseek_calls = 0
    for item, data in zip(scan_list, fetched):
        symbol = item["symbol"]

        # 流动性门槛 (马股按价格分级，美股按成交额，见 min_volume_for): 成交量不够的直接忽略，不放进报告
        if data and data.get("low_volume"):
            tier = 0 if MIN_TURNOVER else data["threshold"]  # 美股每支的门槛股数都不一样，合成一行
            low_volume_by_tier[tier] = low_volume_by_tier.get(tier, 0) + 1
            continue
        if data is None:
            no_data += 1

        intraday = data.pop("intraday", None) if data else None
        intraday_bars = data.pop("intraday_bars", None) if data else None
        matched, reason, ai_comment = False, None, None
        if data:
            matched, reason = check_strategy(data)
            if matched:
                # AI 点评改成看新闻 / 公告 (11/10)：要等后面抓完新闻和公告才写，见 add_news_digests
                data["chart_history"] = get_chart_history(symbol)
                deepseek_calls += 1
                print(f"✅ 找到机会: {symbol}")

        stocks.append({
            "symbol": symbol,
            "name": item["name"],
            "data": data,
            "matched": matched,
            "reason": reason,
            "ai_comment": ai_comment,
            "intraday": intraday,
            "intraday_bars": intraday_bars,
        })
    filter_secs = time.perf_counter() - t_filter

    for threshold in sorted(low_volume_by_tier):
        print(f"⏭️ {volume_rule_text(threshold)} 被忽略: {low_volume_by_tier[threshold]} 支")
    for s in stocks:  # 「其余股票」股票池 (网页表格、下载文件、股票池存档都用这个)
        s["in_pool"] = bool(s["data"]) and not s["data"].get("low_volume") and not s["matched"] and table_ok(s["symbol"], s["data"])
    table_stocks = [s for s in stocks if s["data"] and not s["matched"]]
    got_intraday = sum(1 for s in table_stocks if s["intraday"])
    print(f"进入报告: {len(stocks) - no_data} 支 (信号 {deepseek_calls} 支, 表格 {len(table_stocks)} 支)；"
          f"数据不足/抓取失败 {no_data} 支")
    print(f"日内走势: {got_intraday}/{len(table_stocks)} 支拿到数据，其余用近 30 日走势代替")


    # 点开"其余股票"看完整图表 (以及网页上的选股条件) 用的K线 + 个股资料 (财报、长期K线，一周刷新一次，每次补一批)。
    # 出错都不影响报告本身
    t_fin = time.perf_counter()
    table_charts_version = None
    try:
        table_charts_version = write_table_charts(stocks)
    except Exception as e:
        print(f"⚠️ 写表格股票K线失败 ({type(e).__name__}: {e})，这次点表格看不了完整图表、选股条件也只算得了信号股")
    card_charts = {}
    try:
        card_charts = write_card_charts(stocks)
    except Exception as e:
        print(f"⚠️ 写信号股分时K线失败 ({type(e).__name__}: {e})，这次信号卡片只有天 / 周 / 月线")
    try:
        tried, written, with_fin, pruned = refresh_details(stocks, today_local)
        if tried or pruned:
            print(f"📊 个股资料 (财报 + 2 年日线 + 10 年月线): 这次抓 {tried} 支，写入 {written} 支，其中 {with_fin} 支 Yahoo 有财报"
                  + (f"，{tried - written} 支没拿到下次再试" if tried > written else "")
                  + (f"，删掉 {pruned} 个过期文件" if pruned else ""))
    except Exception as e:
        print(f"⚠️ 更新个股资料失败 ({type(e).__name__}: {e})")
    try:
        n = add_profile_zh(stocks)
        if n:
            print(f"🏢 公司中文介绍: 这次补了 {n} 家")
    except Exception as e:
        print(f"⚠️ 公司中文介绍失败 ({type(e).__name__}: {e})")
    try:
        tried, written, with_items, pruned = refresh_news(stocks, datetime.now(LOCAL_TZ))
        if tried or pruned:
            print(f"📰 个股新闻: 这次抓 {tried} 支，写入 {written} 支，其中 {with_items} 支有最近 {NEWS_MAX_DAYS} 天的新闻"
                  + (f"，{tried - written} 支没拿到下次再试" if tried > written else "")
                  + (f"，删掉 {pruned} 个过期文件" if pruned else ""))
    except Exception as e:
        print(f"⚠️ 更新个股新闻失败 ({type(e).__name__}: {e})")
    board = []
    try:
        tried, written, pruned, board = refresh_announcements(stocks, datetime.now(LOCAL_TZ))
        print(f"📢 公司公告: 这次抓 {tried} 支，写入 {written} 支" + (f"，{tried - written} 支没拿到下次再试" if tried > written else "")
              + (f"，删掉 {pruned} 个过期文件" if pruned else "") + f"；公告栏 {len(board)} 条 (最近 {ANN_BOARD_DAYS} 天)")
    except Exception as e:
        print(f"⚠️ 更新公司公告失败 ({type(e).__name__}: {e})")
    fin_secs = time.perf_counter() - t_fin

    # 信号股的消息面摘要 (DeepSeek，看新闻 + 公告标题)：要在导出和生成网页之前
    t_ai = time.perf_counter()
    try:
        n = add_news_digests(stocks, datetime.now(LOCAL_TZ))
        if any(s["matched"] for s in stocks):
            print(f"🤖 消息面摘要: 调用 DeepSeek {n} 次")
    except Exception as e:
        print(f"⚠️ 消息面摘要失败 ({type(e).__name__}: {e})")
    filter_secs += time.perf_counter() - t_ai

    # 导出 CSV / Excel / PDF 下载文件 (要在生成网页之前，网页上的下载区块才能列出最新的文件)。
    # 导出出错不能拖垮主流程：报告照样生成和发布，只是这次没有下载区块。
    t_export = time.perf_counter()
    downloads = None
    try:
        downloads = export_downloads(stocks, today_local, datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M"),
                                     downloads_dir=DOWNLOADS_DIR, title=MKT["title"], tz_label=MKT["tz_label"],
                                     file_prefix=MKT["file_prefix"], close_hhmm=f"{MKT['session_end'] // 60:02d}:{MKT['session_end'] % 60:02d}")
        pf = downloads.get("pool") or {}
        new_codes = set(pf.get("new_codes") or [])
        for s in stocks:
            s["pool_new"] = s["symbol"].split(".")[0] in new_codes
        if downloads.get("kept"):
            print(f"📥 {downloads['days'][0]['date']} 收盘后已有完整存档，这次股票少了两成以上 (资料不全)，保留原来的存档不覆盖")
        print(f"📥 下载文件已导出: 保留 {len(downloads['days'])} 天 ({downloads['days'][0]['date']} 起)；"
              f"股票池存档 {pf.get('days', 0)} 天，今天新进 {len(pf.get('new') or [])} 支"
              + (f" ({'、'.join(pf['new'][:10])}{' …' if len(pf['new']) > 10 else ''})" if pf.get("new") else ""))
    except Exception as e:
        print(f"⚠️ 导出下载文件失败 ({type(e).__name__}: {e})，报告照常生成，只是这次没有下载区块")
    export_secs = time.perf_counter() - t_export

    # 今日市场 (大盘指数 + 全市场涨跌家数) 和策略回测：出错都不影响报告
    market = {"indices": [], "breadth": None, "usd_myr": None}
    try:
        market = {"indices": fetch_indices(), "breadth": market_breadth(), "usd_myr": fetch_usd_myr()}
    except Exception as e:
        print(f"⚠️ 今日市场数据获取失败 ({type(e).__name__}: {e})")
    backtest = None
    try:
        backtest = summarize_backtest(stocks)
        if backtest:
            a = backtest["all"]
            print(f"🧪 策略回测 ({backtest['from']} ~ {backtest['to']}，{backtest['stocks']} 支): {a['n']} 笔 "
                  f"(已结算 {a['closed']})，胜率 {a['win_rate']}%，每笔平均 {a['avg']}% = {rm_text(a['avg'], STRATEGY['position'])} "
                  f"(每笔 {rm_text(100, STRATEGY['position'], False)}，已扣成本 {backtest['cost']}%)，最大回撤 {a['mdd_pct']}% (同时最多 {a['slots']} 笔)；"
                  + "；".join(f"{w['label']} {w['n']} 笔 胜率 {w['win_rate']}% 平均 {w['avg']}%" for w in backtest["windows"]))
    except Exception as e:
        print(f"⚠️ 策略回测失败 ({type(e).__name__}: {e})")

    t_report = time.perf_counter()
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(build_html_report(stocks, downloads, table_charts_version, market=market, backtest=backtest, board=board, card_charts=card_charts))
    try:
        write_manifest()
    except OSError as e:
        print(f"⚠️ manifest 写入失败 ({e})")
    # 公开展示站 (精简版：没有指标、规则、回测)：写到 public_site/，workflow 再推到另一个公开仓库；出错不影响完整报告
    if MARKET_ID == "MY":
        try:
            import public_site
            now_dt = datetime.now(LOCAL_TZ)
            out_dir = public_site.build(stocks, market, market_state(now_dt), now_dt.strftime("%Y-%m-%d %H:%M") + f" ({MKT['tz_label']})",
                                        MKT["title"], CURRENCY_SYMBOL, os.path.join(DOCS_ROOT, "vendor", "lightweight-charts.js"), full_name=short_company_name)
            if out_dir:
                print(f"🌐 公开展示站已生成: {out_dir}/")
        except Exception as e:
            print(f"⚠️ 公开展示站生成失败 ({type(e).__name__}: {e})")
    # 终端版 (纯文字 / Nord，只做马股)：docs/terminal/，跟完整报告同一份数据；出错不影响完整报告
    if MARKET_ID == "MY":
        try:
            import terminal_site
            now_dt = datetime.now(LOCAL_TZ)
            out_dir = terminal_site.build(
                stocks, market, backtest, board, REPORT_FOCUS["new"], market_state(now_dt), now_dt.strftime("%Y-%m-%d %H:%M"), MKT["tz_label"],
                LEDGER_PATH, WATCHLIST_CHANGES_PATH, os.path.join(DOWNLOADS_DIR, "pool", "pool_index.json"),
                mcaps={sym: q.get("mcap") for sym, q in QUOTE_META.items()}, report_url=REPORT_URL, out_dir=os.path.join(DOCS_DIR, "terminal"),
                    watchlist_path=WATCHLIST_PATH, downloads=downloads)
            if out_dir:
                print(f"🖥️ 终端版已生成: {out_dir}/")
                # 新股 IPO 日历 + 上市表现 (KLSE Screener IPO 页 + Yahoo 日线)：状态在 data/ipos.json，终端版读 docs/terminal/ipo.json
                try:
                    import ipo_calendar
                    ipo_calendar.export(ipo_calendar.update(os.path.join("data", "ipos.json"), now_dt), os.path.join(out_dir, "ipo.json"))
                except Exception as e:
                    print(f"⚠️ IPO 日历更新失败 ({type(e).__name__}: {e})")
        except Exception as e:
            print(f"⚠️ 终端版生成失败 ({type(e).__name__}: {e})")
    report_secs = time.perf_counter() - t_report

    hits = sum(1 for s in stocks if s["matched"])
    if hits:
        print(f"报告已生成，共 {hits} 个信号")
    else:
        print("今日无符合条件的股票，报告已更新")

    t_notify = time.perf_counter()
    send_notification(hits, stocks=stocks, backtest=backtest)
    notify_secs = time.perf_counter() - t_notify

    # 耗时分解：Action 跑超过 1 分钟时，直接看这一行就知道慢在哪
    print(f"⏱️ 耗时: 导入库 {IMPORT_SECS:.1f}s | screener 预筛选 {pre_secs:.1f}s | 抓取+指标+日内 {fetch_secs:.1f}s | "
          f"筛选+DeepSeek {filter_secs:.1f}s | 导出下载 {export_secs:.1f}s | 图表+财报+新闻 {fin_secs:.1f}s | 生成报告 {report_secs:.1f}s | 推送 {notify_secs:.1f}s | "
          f"总计 {time.perf_counter() - PROCESS_START:.1f}s")

if __name__ == "__main__":
    main()
