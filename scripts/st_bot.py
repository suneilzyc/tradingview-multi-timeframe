#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""飞书应用机器人：在飞书里发一句话，就回一条盯盘结论。

用法:
    python3 scripts/st_bot.py            # 常驻轮询（默认 20 秒一次）
    python3 scripts/st_bot.py --once     # 只处理一轮，便于测试
    python3 scripts/st_bot.py --say "主动推一条"

依赖 ~/.stwatch.json:
    {
      "feishu_app_id": "cli_xxx",
      "feishu_app_secret": "xxx",
      "feishu_chat_id": "oc_xxx",
      "feishu_webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"   # 可选
    }
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://open.feishu.cn/open-apis"
CONFIG_PATH = os.path.expanduser("~/.stwatch.json")
STATE_PATH = os.path.expanduser("~/.stwatch_bot_state.json")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def http_json(url, payload=None, headers=None, method=None):
    data = None
    hdrs = {"Content-Type": "application/json; charset=utf-8"}
    if headers:
        hdrs.update(headers)
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=hdrs,
                                 method=method or ("POST" if data else "GET"))
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def tenant_token(cfg):
    app_id = cfg.get("feishu_app_id")
    app_secret = cfg.get("feishu_app_secret")
    if not app_id or not app_secret:
        raise RuntimeError("缺少 feishu_app_id / feishu_app_secret")
    resp = http_json(f"{BASE}/auth/v3/tenant_access_token/internal",
                     {"app_id": app_id, "app_secret": app_secret})
    if resp.get("code") != 0:
        raise RuntimeError(f"取 token 失败: {resp}")
    return resp["tenant_access_token"]


def send_text(token, chat_id, text):
    body = {"receive_id": chat_id, "msg_type": "text",
            "content": json.dumps({"text": text}, ensure_ascii=False)}
    resp = http_json(f"{BASE}/im/v1/messages?receive_id_type=chat_id", body,
                     {"Authorization": f"Bearer {token}"})
    return resp.get("code") == 0, resp


def recent_messages(token, chat_id, page_size=5):
    url = (f"{BASE}/im/v1/messages?container_id_type=chat&container_id={chat_id}"
           f"&page_size={page_size}&sort_type=ByCreateTimeDesc")
    resp = http_json(url, None, {"Authorization": f"Bearer {token}"})
    if resp.get("code") != 0:
        raise RuntimeError(f"拉消息失败: {resp}")
    return resp.get("data", {}).get("items", [])


def load_state():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(st):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f)


def read_text(msg):
    try:
        return json.loads(msg.get("body", {}).get("content", "{}")).get("text", "")
    except Exception:
        return ""


def answer(text):
    """把用户那句话翻译成回复内容。"""
    from st_watch import analyze  # 复用同一套指标逻辑

    t = (text or "").strip()
    symbol, tf = "BTCUSDT", "5m"
    for w in t.replace("，", " ").replace(",", " ").split():
        wu = w.upper()
        if wu.endswith("USDT"):
            symbol = wu
        elif wu.endswith("M") and wu[:-1].isdigit():
            tf = wu.lower()
        elif wu.endswith("H") and wu[:-1].isdigit():
            tf = wu.lower()
    if any(k in t for k in ("帮助", "怎么用", "help", "？?", "使用")):
        return ("用法：直接发「状态」看当前结论；发「ETHUSDT 15m」换标的和周期；"
                "发「做T」只要价位那一行。")
    report, alert = analyze(symbol, tf)
    if "做T" in t:
        keep = [x for x in report.splitlines()
                if x.startswith(("做T价位", "判定", "5m 方向", "3m 方向", "触发事件"))]
        return "\n".join(keep) if keep else report
    return report


def handle_once(cfg, token, first_run=False):
    chat_id = cfg.get("feishu_chat_id")
    if not chat_id:
        return 0
    st = load_state()
    last = st.get("last_create_time", "0")
    items = recent_messages(token, chat_id)
    fresh = []
    for m in reversed(items):  # 时间正序处理
        ct = str(m.get("create_time", "0"))
        if ct <= last:
            continue
        if m.get("sender", {}).get("sender_type") == "app":
            continue
        if m.get("msg_type") != "text":
            continue
        fresh.append(m)
    if first_run:  # 首次启动只记录水位，不回补历史
        if items:
            st["last_create_time"] = str(max(str(m.get("create_time", "0")) for m in items))
            save_state(st)
        return 0
    n = 0
    for m in fresh:
        text = read_text(m)
        try:
            reply = answer(text)
        except Exception as e:
            reply = f"查询失败：{e}"
        ok, resp = send_text(token, chat_id, reply)
        if not ok:
            print(f"[回复失败] {resp}")
        st["last_create_time"] = str(max(str(m.get("create_time", "0")),
                                         st.get("last_create_time", "0")))
        save_state(st)
        n += 1
    return n


def main():
    cfg = load_config()
    args = sys.argv[1:]
    if "--say" in args:
        i = args.index("--say")
        token = tenant_token(cfg)
        ok, resp = send_text(token, cfg["feishu_chat_id"],
                             args[i + 1] if i + 1 < len(args) else "测试")
        print("发送", "成功" if ok else f"失败 {resp}")
        return
    token = tenant_token(cfg)
    if "--once" in args:
        n = handle_once(cfg, token, first_run=False)
        print(f"处理 {n} 条")
        return
    print(f"机器人已启动，chat_id={cfg.get('feishu_chat_id')}，每 20 秒轮询一次")
    first = True
    while True:
        try:
            token = tenant_token(cfg)  # token 有效期 2 小时，每轮重取最省心
            handle_once(cfg, token, first_run=first)
            first = False
        except Exception as e:
            print(f"[轮询异常] {e}")
        time.sleep(20)


if __name__ == "__main__":
    main()
