#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SuperTrend 多周期盯盘脚本
- 1h SuperTrend(10,3) 定方向
- 5m SuperTrend(10,3) 定执行；RSI(14) / CCI(20) 做超买超卖过滤
- 输出：当前方向、各周期状态、是否触发做T/入场/出场信号

数据源：Binance 公共行情（data-api.binance.vision），失败时回退 gate.io。
无第三方依赖，仅需 Python3 标准库。
"""

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))

ST_LEN = 10
ST_MULT = 3.0
RSI_LEN = 14
CCI_LEN = 20


# ---------------- 数据获取 ----------------
def http_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "st-watch/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def fetch_binance(symbol, interval, limit=300):
    url = ("https://data-api.binance.vision/api/v3/klines"
           f"?symbol={symbol}&interval={interval}&limit={limit}")
    raw = http_json(url)
    # [openTime, open, high, low, close, volume, closeTime, ...]
    return [{"t": int(k[0]) // 1000,
             "o": float(k[1]), "h": float(k[2]),
             "l": float(k[3]), "c": float(k[4]),
             "v": float(k[5])} for k in raw]


def fetch_gate(symbol, interval, limit=300):
    pair = symbol.replace("USDT", "_USDT")
    url = ("https://api.gateio.ws/api/v4/spot/candlesticks"
           f"?currency_pair={pair}&interval={interval}&limit={limit}")
    raw = http_json(url)
    # [timestamp, quoteVolume, close, high, low, open, baseVolume, ...]
    out = []
    for k in raw:
        out.append({"t": int(k[0]),
                    "o": float(k[5]), "h": float(k[3]),
                    "l": float(k[4]), "c": float(k[2]),
                    "v": float(k[6])})
    out.sort(key=lambda x: x["t"])
    return out


def get_klines(symbol, interval):
    try:
        d = fetch_binance(symbol, interval)
        if len(d) > ST_LEN + 5:
            return d, "binance"
    except Exception:
        pass
    d = fetch_gate(symbol, interval)
    return d, "gate"


# ---------------- 指标 ----------------
def atr_rma(highs, lows, closes, length):
    trs = []
    for i in range(len(closes)):
        if i == 0:
            trs.append(highs[i] - lows[i])
        else:
            trs.append(max(highs[i] - lows[i],
                           abs(highs[i] - closes[i - 1]),
                           abs(lows[i] - closes[i - 1])))
    out, prev = [], None
    for i, tr in enumerate(trs):
        if i < length:
            if i == length - 1:
                prev = sum(trs[:length]) / length
                out.append(prev)
            else:
                out.append(None)
        else:
            prev = (prev * (length - 1) + tr) / length
            out.append(prev)
    return out


def supertrend(highs, lows, closes, length=ST_LEN, mult=ST_MULT):
    atr = atr_rma(highs, lows, closes, length)
    n = len(closes)
    final_ub = [None] * n
    final_lb = [None] * n
    trend = [None] * n      # 1 多, -1 空
    line = [None] * n       # 当前 ST 线取值

    for i in range(n):
        if atr[i] is None:
            continue
        hl2 = (highs[i] + lows[i]) / 2
        basic_ub = hl2 + mult * atr[i]
        basic_lb = hl2 - mult * atr[i]

        if i == 0 or final_ub[i - 1] is None:
            final_ub[i] = basic_ub
            final_lb[i] = basic_lb
            trend[i] = 1
            line[i] = final_lb[i]
            continue

        prev_ub, prev_lb = final_ub[i - 1], final_lb[i - 1]
        final_ub[i] = basic_ub if (basic_ub < prev_ub or closes[i - 1] > prev_ub) else prev_ub
        final_lb[i] = basic_lb if (basic_lb > prev_lb or closes[i - 1] < prev_lb) else prev_lb

        if trend[i - 1] == 1:
            trend[i] = -1 if closes[i] < final_lb[i] else 1
        else:
            trend[i] = 1 if closes[i] > final_ub[i] else -1
        line[i] = final_lb[i] if trend[i] == 1 else final_ub[i]

    return trend, line


def rsi(closes, length=RSI_LEN):
    n = len(closes)
    if n <= length:
        return [None] * n
    gains, losses = [0.0] * n, [0.0] * n
    for i in range(1, n):
        ch = closes[i] - closes[i - 1]
        gains[i] = max(ch, 0.0)
        losses[i] = max(-ch, 0.0)
    out = [None] * n
    ag = sum(gains[1:length + 1]) / length
    al = sum(losses[1:length + 1]) / length
    out[length] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(length + 1, n):
        ag = (ag * (length - 1) + gains[i]) / length
        al = (al * (length - 1) + losses[i]) / length
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def cci(highs, lows, closes, length=CCI_LEN):
    n = len(closes)
    tp = [(highs[i] + lows[i] + closes[i]) / 3 for i in range(n)]
    out = [None] * n
    for i in range(length - 1, n):
        win = tp[i - length + 1:i + 1]
        ma = sum(win) / length
        md = sum(abs(x - ma) for x in win) / length
        out[i] = 0.0 if md == 0 else (tp[i] - ma) / (0.015 * md)
    return out


# ---------------- 主逻辑 ----------------
def analyze(symbol, tf="5m"):
    k5, src5 = get_klines(symbol, tf)
    k1h, src1h = get_klines(symbol, "1h")
    # 丢弃尚未收盘的最后一根，避免信号闪烁
    k5 = k5[:-1]
    k1h = k1h[:-1]

    def arrays(k):
        return ([x["h"] for x in k], [x["l"] for x in k], [x["c"] for x in k])

    h5, l5, c5 = arrays(k5)
    h1, l1, c1 = arrays(k1h)

    t5, st5 = supertrend(h5, l5, c5)
    t1, st1 = supertrend(h1, l1, c1)
    r5 = rsi(c5)
    cc5 = cci(h5, l5, c5)

    i5, i1 = len(c5) - 1, len(c1) - 1
    price = c5[i5]
    dir5 = t5[i5]
    dir1 = t1[i1]
    flip5 = t5[i5] != t5[i5 - 1]
    flip1 = t1[i1] != t1[i1 - 1]
    line5 = st5[i5]
    line1 = st1[i1]

    r_last, r_prev = r5[i5], r5[i5 - 1]
    cc_last, cc_prev = cc5[i5], cc5[i5 - 1]

    events = []

    if flip1:
        events.append(f"1h 超级趋势翻{'多' if dir1 == 1 else '空'}，方向切换：按规则平掉反向仓、止损出局")

    if flip5:
        events.append(f"{tf} 超级趋势翻{'多' if dir5 == 1 else '空'}，短线触发")

    if r_last is not None and r_prev is not None:
        if r_prev < 30 <= r_last:
            events.append(f"{tf} RSI 从超卖回升（{r_prev:.1f} → {r_last:.1f}）")
        if r_prev > 70 >= r_last:
            events.append(f"{tf} RSI 从超买回落（{r_prev:.1f} → {r_last:.1f}）")

    if cc_last is not None and cc_prev is not None:
        if cc_prev < -100 <= cc_last:
            events.append(f"{tf} CCI 上穿 -100（{cc_prev:.0f} → {cc_last:.0f}）")
        if cc_prev > 100 >= cc_last:
            events.append(f"{tf} CCI 下穿 +100（{cc_prev:.0f} → {cc_last:.0f}）")

    # 信号合成
    aligned = (dir1 == dir5)
    bias = "做多" if dir1 == 1 else "做空"
    action = "观望"

    stop5 = line5
    stop1 = line1
    risk_pct = abs(price - stop5) / price * 100 if price else 0

    # ---- ATR 量化的做T区间 ----
    atr5 = atr_rma(h5, l5, c5, ST_LEN)[i5]
    dist_atr = 0.0
    zone_txt = ""
    state = ""
    add_lo = add_hi = red1 = red2 = 0.0
    if atr5:
        if dir5 == 1:
            dist_atr = (price - line5) / atr5
            add_lo, add_hi = line5, line5 + 0.3 * atr5
            red1, red2 = line5 + 1.5 * atr5, line5 + 2.5 * atr5
        else:
            dist_atr = (line5 - price) / atr5
            add_lo, add_hi = line5 - 0.3 * atr5, line5
            red1, red2 = line5 - 1.5 * atr5, line5 - 2.5 * atr5

        if dist_atr <= 0.3:
            state = "贴线（回踩加仓区）"
        elif dist_atr < 1.5:
            state = "正常持有区"
        else:
            state = "远离（减仓区）"

        if dir5 == 1:
            r1_flag = "✓已越过" if price >= red1 else ""
            r2_flag = "✓已越过" if price >= red2 else ""
        else:
            r1_flag = "✓已越过" if price <= red1 else ""
            r2_flag = "✓已越过" if price <= red2 else ""

        zone_txt = (f"加仓 {add_lo:.4f}~{add_hi:.4f} | "
                    f"减仓 {red1:.4f}（1/3）{r1_flag}、{red2:.4f}（再1/3）{r2_flag} | "
                    f"止损 {line5:.4f}（收盘破线）")

    # 只有同向才建议做 T
    if aligned and not flip5:
        action = f"{bias}持仓中，当前位置：{state}；可做T（回踩加、远离减、破线止损）"
    elif aligned and flip5:
        action = f"顺势{('做多' if dir5 == 1 else '做空')}（{tf} 与 1h 同向翻）"
    if not aligned:
        action = f"多空不同向（1h {('多' if dir1 == 1 else '空')} / {tf} {('多' if dir5 == 1 else '空')}），空仓等共振，下方区间仅作参考"

    lines = []
    now = datetime.now(CST).strftime("%m-%d %H:%M")
    lines.append(f"[{now} CST] {symbol} 收 {price:.4f}（数据源 {src5}）")
    lines.append(f"1h 方向: {'多头' if dir1 == 1 else '空头'} | ST 线 {line1:.4f} | 距价 {abs(price-line1)/price*100:.2f}%")
    lines.append(f"{tf} 方向: {'多头' if dir5 == 1 else '空头'} | ST 线 {line5:.4f} | 止损空间 {risk_pct:.2f}%")
    r_txt = f"{r_last:.1f}" if r_last is not None else "-"
    c_txt = f"{cc_last:.0f}" if cc_last is not None else "-"
    lines.append(f"{tf} RSI {r_txt} | CCI {c_txt} | ATR {atr5:.4f} | 距线 {dist_atr:.2f} ATR（{state}）")
    if zone_txt:
        lines.append(f"做T价位: {zone_txt}")
    lines.append(f"判定: {action}")
    if events:
        lines.append("触发事件: " + "；".join(events))
    else:
        lines.append("触发事件: 无")

    # 只有真正发生事件（ST 翻转、RSI/CCI 穿越）才推送通知，避免每 5 分钟骚扰
    return "\n".join(lines), bool(events)


# ---- 飞书推送（自定义机器人 Webhook，无需登录态，适合 launchd 常驻）----
CONFIG_PATH = os.path.expanduser("~/.stwatch.json")


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def feishu_push(text):
    """向飞书自定义机器人 webhook 推送文本；返回 True 表示成功。"""
    cfg = load_config()
    url = os.environ.get("ST_FEISHU_WEBHOOK") or cfg.get("feishu_webhook")
    if not url:
        return False
    payload = {"msg_type": "text", "content": {"text": text}}
    secret = os.environ.get("ST_FEISHU_SECRET") or cfg.get("feishu_secret")
    if secret:
        import base64
        import hashlib
        import hmac
        import time as _t
        ts = str(int(_t.time()))
        sign_str = f"{ts}\n{secret}".encode("utf-8")
        sign = base64.b64encode(hmac.new(sign_str, b"", hashlib.sha256).digest()).decode()
        payload["timestamp"] = ts
        payload["sign"] = sign
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            resp = json.loads(r.read().decode("utf-8"))
        return resp.get("code", resp.get("StatusCode", 0)) == 0
    except Exception as e:
        print(f"[飞书推送失败] {e}")
        return False


def notify(title, text):
    try:
        import subprocess
        safe_t = text.replace('"', "'").replace("\\", " ")
        subprocess.run(["osascript", "-e",
                        f'display notification "{safe_t}" with title "{title}" sound name "Glass"'],
                       timeout=8, check=False)
    except Exception:
        pass


def main():
    args = [a for a in sys.argv[1:]]
    symbol = "BTCUSDT"
    tf = "5m"
    do_notify = False
    for a in args:
        if a == "--notify":
            do_notify = True
        elif a.endswith("m") or a.endswith("h"):
            tf = a
        else:
            symbol = a.upper()
    try:
        report, alert = analyze(symbol, tf)
    except Exception as e:
        print(f"拉取行情失败：{e}")
        print("可能原因：本机网络到交易所接口被拦截，稍后重试。")
        sys.exit(2)
    print(report)
    print("ALERT=" + ("1" if alert else "0"))
    if do_notify and alert:
        head = [x.strip() for x in report.splitlines()]
        keep = [x for x in head if x.startswith(("1h", "5m", "3m", "做T价位", "5m RSI", "3m RSI"))]
        summary = " / ".join(keep)[:180]
        notify("盯盘信号 " + symbol, summary)
        feishu_push(f"【盯盘信号 {symbol}】\n" + report)


if __name__ == "__main__":
    main()
