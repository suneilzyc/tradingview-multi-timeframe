# TradingView 多周期看盘台
一个单文件网页，把 **同一标的的多个时间周期 K 线**放在一屏里实时看，用来做多周期共振判断、盯收盘、找进场点位。

打开 `index.html` 即用，无需构建、无需安装、无后端。所有图表由 TradingView 官方嵌入式组件渲染，行情为实时数据。



***

## 它解决什么问题

传统看盘要么在 TradingView 里反复切周期（切走就丢上下文），要么开一堆浏览器窗口（对不齐价格轴、不知道哪根 K 是谁的）。这个页面把 5 分、15 分、1 小时、4 小时摆在一起，一眼能看出 "大周期定方向、小周期找进场"，并且给每根 K 线配了收盘倒计时和提示音 —— 避免在 K 线还没收盘时抢跑、被假突破骗。



***

## 功能一览

### 多窗口布局



* 每个窗口一个独立周期；**交易类（加密/外汇/商品）默认 5 分 / 15 分 / 1 小时 / 4 小时**，**指数类（A股/美股/海外指数）默认 日线 / 周线 / 月线 / 年线**，2×2 排布。

* 窗口数量不限：顶部「窗口」下拉选周期 + 「添加」即可新增。交易类支持 1 分、3 分、5 分、15 分、30 分、1 小时、2 小时、4 小时、12 小时、日线、周线；指数类支持 日线、周线、月线、年线。交易类与指数类互相切换时，窗口按对应组默认周期重建（交易类默认 5/15/1h/4h，指数类默认 日/周/月/年）；同组内切换分类只刷新标的列表，不重建窗口。

* 每个窗口标题栏右侧 `×` 可关闭，最少保留一个。

* 布局自适应：1 个窗口全屏，2–4 个两列，5 个以上三列；图表高度按视口自动均分，窗口增减后立即重排。

* **拖动换位**：按住某个窗口的标题栏（⠿ 处）拖动，可与其他窗口交换位置。

### 行情分类与快捷切换

顶部分类标签 + 标的按钮，点一下就整套窗口切到该标的：



| 分类  | 周期组 | 内置标的                                   |
| --- | --- | -------------------------------------- |
| 加密  | 交易类 | BTC、ETH、SOL、BNB、XRP、DOGE（BINANCE 现货）   |
| 外汇  | 交易类 | EURUSD、USDJPY、GBPUSD、AUDUSD、USDCNH、DXY |
| 商品  | 交易类 | 黄金、白银、原油、铜                             |
| A 股 | 指数类 | 上证指数、深证成指、沪深 300、创业板指、科创 50、中证 500、贵州茅台、宁德时代、中芯国际、比亚迪、东方财富、招商银行 |
| 美股  | 指数类 | 标普 500、纳指 100、道指、英伟达、特斯拉、苹果            |
| 指数  | 指数类 | 恒生、日经 225、德国 DAX、VIX、美债 10Y            |

也可以在最上面的输入框直接填 TradingView 符号（如 `BINANCE:ETHUSDT`、`NASDAQ:AAPL`、`HKEX:700`）后回车或点「应用」。

### 技术指标（六窗口同步）

点一下 Chip，所有窗口同时叠加同一个指标，再点关闭：



* **超级趋势**（默认开启，ATR 10 / 倍数 3）

* 布林带

* MACD

* RSI

* CCI

上面这些 Chip 只是一键批量套用的快捷入口，不是图里指标的全部能力。每张图内部仍保留 TradingView 顶部工具栏（左上角「指标」按钮可挑任意内置指标、搜索社区脚本）和左侧画线工具栏（趋势线、斐波那契、矩形等）。唯一被关掉的是图内换标的（`allow_symbol_change: false`），换标的统一走顶部输入框或分类按钮，避免六个窗口标的错位。

### K 线收盘倒计时

每张图标题栏右侧显示距该周期 K 线收盘的剩余时间：



* 精确到秒，格式随周期变化（5 分显示 `04:37`，1 小时显示 `47:12`，日线 / 周线显示 `h:mm:ss`）。

* 剩 60 秒内转黄，剩 10 秒内转红，归零瞬间闪蓝光。

* **整点去重**：同一时刻多个周期同时收盘时，只有周期最大的那个窗口提示。例如 15:00 是 5 分和 15 分的共同收盘点，只会提示 15 分，不会连响三次。

* **可筛选响铃周期**：点「响铃 全部」打开面板，勾选你真正关心的周期（比如只勾 15 分和 1 小时），其他周期收盘完全静音。

* 提示音用 Web Audio 实时合成（880Hz → 1318Hz 双音），不依赖音频文件，离线可响；「声音 开 / 关」可整体静音。

### 界面



* **顶栏折叠**：右上角「收起 / 展开」，收起后只留标题、符号输入框和应用按钮，状态会记住。

* **最大化**：点「⛶ 最大化」隐藏整条导航栏并尝试进入浏览器全屏，图表铺满视口；点右上角悬浮的「⤡ 退出最大化」或按 `Esc` 退出。

* **图例开关**：控制图表左上角的图例（符号名、OHLC、指标数值），默认开启，状态记忆。
* **整页刷新**：点「⟳ 刷新」重新加载页面，把自己手动加的指标、拖乱的窗口、最大化状态一次性恢复到默认。

* 深色主题，桌面端优先；窄屏（<800px）自动降为单列，适合手机临时看一眼。

### 状态记忆

以下偏好存放在浏览器 `localStorage`，下次打开自动恢复：



| Key                | 含义      |
| ------------------ | ------- |
| `tv_mtf_collapsed` | 顶栏是否折叠  |
| `tv_mtf_legend`    | 是否显示图例  |
| `tv_mtf_sound`     | 提示音总开关  |
| `tv_mtf_ring`      | 响铃周期白名单 |

窗口组合、当前标的、手动加的指标不持久化（刷新回到默认四窗口）。



***

## 快速开始

### 本地打开



```
git clone git@github.com:<your-name>/tradingview-multi-timeframe.git
cd tradingview-multi-timeframe
open index.html        # macOS
# 或者双击 index.html
```

也可以用任意静态服务器跑，便于手机在同一局域网访问：



```
python3 -m http.server 8080
# 浏览器访问 http://localhost:8080
```

### 依赖

唯一外部依赖是 TradingView 官方的组件脚本：



```
https://s3.tradingview.com/tv.js
```

它会在每张图的容器里动态创建 iframe 加载图表。因此：



* **必须联网**，断网时图表区空白（倒计时和界面仍然工作）。

* 网络环境下 `s3.tradingview.com` 需要可达；部分企业网络或特定地区可能加载缓慢。

* 不需要任何账号即可看图；但**在图内使用社区脚本（自定义指标）需要登录 TradingView**，免费账号可加 1 个。



***

## 项目结构



```
tradingview-multi-timeframe/
├── index.html    # 全部代码：HTML 结构 + CSS + 原生 JS，单文件自包含
└── README.md
```

没有构建步骤、没有 node\_modules、没有框架。改完保存刷新即生效。



***

## 代码导览

`index.html` 内部按以下顺序组织，便于二次修改：



| 区块                   | 作用                                      |
| -------------------- | --------------------------------------- |
| `<style>`            | 深色主题、顶栏、Chip、卡片、倒计时配色、折叠 / 最大化状态        |
| `<header>`           | 三行：品牌与符号输入 / 窗口与指标 / 分类与标的              |
| `TRADE_INTERVALS` / `INDEX_INTERVALS` | 交易类 / 指数类周期清单（值、显示名），新增周期改这里 |
| `CATS`               | 行情分类与标的清单，加标的改这里                        |
| `STUDIES`            | 指标清单（TradingView study id + 显示名），加指标改这里 |
| `mount(c)`           | 单图渲染：组装 TradingView.widget 参数并创建图表      |
| `addChart(interval)` | 建卡片、绑拖动 / 关闭、挂载图表、刷新倒计时                 |
| `tick()`             | 每 800ms 刷新所有倒计时，判定收盘、去重、响铃              |
| `beep()`             | Web Audio 合成提示音                         |

### 图表参数

每张图对应一个 iframe，参数来自 `mount()` 里的配置对象：



```
new TradingView.widget({
  container_id: c.uid,        // 卡片唯一的容器 id
  autosize: true,             // 宽高跟随容器，配合 flex 自适应
  symbol: currentSymbol,      // 当前标的
  interval: c.interval,       // 该窗口周期
  timezone: 'Asia/Shanghai',
  theme: 'dark',
  style: '1',                 // 1=蜡烛图
  locale: 'zh_CN',
  hide_top_toolbar: false,
  hide_legend: !showLegend,
  hide_side_toolbar: false,
  allow_symbol_change: false,
  withdateranges: false
});
```

### 常用定制

**加一个周期**：在对应分组的 `TRADE_INTERVALS` / `INDEX_INTERVALS` 里追加 `{v:'30', t:'30 分'}`，并在 `IV_MS` 里补上对应毫秒数。

**加一个标的**：在 `CATS` 对应分类的 `list` 里追加 `{t:'显示名', s:'交易所:代码'}`。

**加一个指标**：在 `STUDIES` 里追加 `{id:'指标ID', t:'显示名'}`；需要默认开启就加 `on:true`。指标 ID 可用 TradingView 的 `xxx@tv-basicstudies` 或新版的 `STD;名称` 形式。

**改默认窗口组合**：文件末尾的 `['5','15','60','240'].forEach(addChart);`。

**改默认标的**：搜 `currentSymbol = 'BINANCE:BTCUSDT'`。



***

## 已知限制



* **倒计时按 UTC 整点边界计算**。加密 7×24 完全吻合；A 股、美股、期货有休市，倒计时仍会走到 0，但那一刻并不是该周期真正的收盘，参考意义有限。

* TradingView 图例**只有「显示 / 完全隐藏」两种状态**，没有折叠成小胶囊的中间态，所以「图例」开关是二值的。

* 改标的或增减指标会重建对应 iframe，**图上手画的线会丢失**。

* 拖动窗口时，图表 iframe 内的画线工具会短暂无法点击，松手即恢复。

* 刷新页面不保留窗口组合与手动添加的指标。



***

## License

本项目采用 [MIT License](LICENSE) 开源协议，可自由使用、修改、合并、发布、分发、再授权或商用，只需在副本中保留版权与许可声明。

> 说明：页面内嵌的 TradingView 图表来自其官方组件，第三方组件、行情与数据服务各自保留其原有条款；本仓库协议仅覆盖本项目自有代码（页面脚本与盯盘脚本）。
---

## 盯盘脚本（可选）

`scripts/st_watch.py` 是一个零依赖的 Python 3 脚本，直接从交易所公开接口拉 K 线、本地计算指标，用来替代「截图看图」那种不靠谱的盯盘方式。

```bash
python3 scripts/st_watch.py BTCUSDT 5m          # 打印状态
python3 scripts/st_watch.py BTCUSDT 5m --notify # 有事件时弹 macOS 通知
```

- 数据源：`data-api.binance.vision`（Binance 公共行情），失败时自动回退 gate.io 接口。
- 指标：1h 与执行周期各算一套 SuperTrend(10,3)，执行周期另算 RSI(14)、CCI(20)。
- **只用已收盘的 K 线**，最后一根未收盘数据会被丢弃，所以信号不会中途闪烁。
- 输出：现价、1h/5m 方向、两条 ST 线位置、止损空间、触发事件、`ALERT=1/0`。

**判定规则**

| 情形 | 含义 |
| --- | --- |
| 1h ST 翻向 | 方向改变，平掉反向仓、止损出局 |
| 5m 与 1h 同向翻转 | 顺势入场 |
| 同向且价格未破 5m ST 线 | 持仓中可做 T：回踩加、反弹减，止损跟 5m ST |
| 1h 与 5m 方向不一致 | 空仓等共振 |

**每 5 分钟自动跑（macOS launchd）**

`~/Library/LaunchAgents/com.suneil.stwatch.plist`，`StartInterval=300`，日志在 `~/Library/Logs/stwatch.log`。只有真实事件（ST 翻转、RSI/CCI 穿越）才会推送通知，不会每 5 分钟打扰。

```bash
launchctl unload ~/Library/LaunchAgents/com.suneil.stwatch.plist   # 停
launchctl load   ~/Library/LaunchAgents/com.suneil.stwatch.plist   # 启
```

> 平台侧的定时任务最小间隔是 1 小时，做不了 5 分钟级盯盘，所以高频部分放在本地 launchd；平台侧只保留每小时一次的文字复盘。

### 做T价位（ATR 量化）

脚本按 ATR 把「贴线 / 正常 / 远离」量化成可挂单的价格：

| 距离（收盘价与执行周期 ST 线的 ATR 倍数） | 含义 |
| --- | --- |
| ≤ 0.3 | 贴线，回踩加仓区 |
| 0.3 ~ 1.5 | 正常持有区，不动 |
| ≥ 1.5 | 远离，减仓区（1.5 倍减 1/3，2.5 倍再减 1/3） |
| 收盘价穿到 ST 线另一侧 | 止损，T 仓先出 |

- 加仓区 = ST 线到 ST 线 ± 0.3 ATR 之间；减仓位 = ST 线 ± 1.5 / 2.5 ATR；止损 = ST 线本身（收盘确认）。
- 已越过的减仓位会标「✓已越过」，方便判断现在是第几档。
- 参数写死在脚本顶部附近（`0.3 / 1.5 / 2.5`），不同标的波动率不同，需要自己调。

### 飞书双向查询（应用机器人）

`scripts/st_bot.py` 让飞书里的机器人能直接回话（发「状态」就回一段复盘）：

| 命令 | 作用 |
| --- | --- |
| `python3 scripts/st_bot.py` | 常驻轮询，每 20 秒看一次群里的新消息并回复 |
| `python3 scripts/st_bot.py --once` | 只跑一轮，用于测试 |
| `python3 scripts/st_bot.py --say "文本"` | 主动往群里推一条 |

配置文件 `~/.stwatch.json`（权限 600）：

```json
{
  "feishu_app_id": "cli_xxx",
  "feishu_app_secret": "xxx",
  "feishu_chat_id": "oc_xxx",
  "feishu_webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
}
```

- `feishu_webhook` 走自定义机器人，无需鉴权，适合 5 分钟级单向告警。
- `feishu_app_id/secret/chat_id` 走应用机器人，支持「发一句话要结论」的双向查询，需要自建应用并开通 `im:message`、`im:message:send_as_bot`、`im:chat:readonly` 权限。
- 消息里的标的与周期可以改：「ETHUSDT 15m」「状态」「做T」都能识别。
