---
name: ecocal-db
description: "本地经济日历数据库技能。自动从 FXStreet 抓取全球经济事件（覆盖 US/EU/CN/JP/UK/AU/CA/NZ/CH），存入 SQLite，支持按日期/国家/影响级别查询，生成趋势图表和对比分析报告。触发词：经济日历、economic calendar、ecocal、今日数据、本周事件、CPI、PMI、非农、央行利率、联储、美联储、GDP、通胀、trend chart、surprise chart、week ahead、下周前瞻"
---

# Economic Calendar Database (ecocal-db)

> 所有命令均通过以下方式调用：
> ```bash
> python3 skills/ecocal-db/ecocal.py <command> [subcommand] [options]
> ```

---

## 📦 安装依赖

首次使用前需要安装 Python 依赖库：

```bash
pip3 install ecocal pandas matplotlib python-dateutil scipy
```

**依赖说明**：
| 库 | 用途 |
|---|---|
| `ecocal` | FXStreet 经济日历数据抓取 |
| `pandas` | 数据处理 |
| `matplotlib` | 图表生成 |
| `python-dateutil` | 日期计算 |
| `scipy` | 偏差分布图的 KDE 曲线（可选） |

---

## 🚀 快速开始

### 1. 初始化数据库
```bash
python3 skills/ecocal-db/ecocal.py setup
```

### 2. 同步数据
```bash
# 首次同步（约 2-5 分钟）
python3 skills/ecocal-db/ecocal.py sync
```

### 3. 查看今日事件
```bash
python3 skills/ecocal-db/ecocal.py today --impact HIGH,MEDIUM
```

---

## 🧠 意图识别 → 命令映射

当用户提出经济数据相关请求时，按以下规则自动映射到命令：

| 用户说 | 执行命令 |
|--------|---------|
| 今天有什么重要经济数据 / today events / 今日日历 | `python3 skills/ecocal-db/ecocal.py today --impact HIGH,MEDIUM` |
| 本周日历 / 这周有什么事件 / week ahead | `python3 skills/ecocal-db/ecocal.py week --impact HIGH,MEDIUM` |
| 下周前瞻 / 下周有什么大事 / next week | `python3 skills/ecocal-db/ecocal.py analyze week-ahead` |
| 查询 X 月 X 日到 X 日的事件 / 某段时间的日历 | `python3 skills/ecocal-db/ecocal.py range YYYY-MM-DD YYYY-MM-DD` |
| 同步数据 / 更新日历 / sync | `python3 skills/ecocal-db/ecocal.py sync` |
| 数据库统计 / 有多少数据 / stats | `python3 skills/ecocal-db/ecocal.py stats` |
| **图表类** | |
| 美联储利率走势 / Fed rate history / 联储利率图 | `python3 skills/ecocal-db/ecocal.py chart trend --name "Fed Interest Rate Decision" --periods 24` |
| 美国 CPI 走势 / US CPI trend | `python3 skills/ecocal-db/ecocal.py chart trend --name "Consumer Price Index (YoY)" --currency USD --periods 12` |
| 中国 PMI 走势 / NBS PMI chart | `python3 skills/ecocal-db/ecocal.py chart trend --name "NBS Manufacturing PMI" --currency CNY --periods 12` |
| 非农就业 surprise / NFP 超预期情况 | `python3 skills/ecocal-db/ecocal.py chart surprise --name "Nonfarm Payrolls" --currency USD --periods 12` |
| 中美 CPI 对比 / 比较中美通胀 | `python3 skills/ecocal-db/ecocal.py chart compare --name "Consumer Price Index (YoY)" --currency USD,CNY` |
| 全球央行利率对比 / 主要央行利率 | `python3 skills/ecocal-db/ecocal.py chart compare --name "Fed Interest Rate Decision,ECB Rate On Deposit Facility,PBoC Interest Rate Decision,BoJ Interest Rate Decision" --periods 12` |
| 中国 CPI 和 PPI 对比 | `python3 skills/ecocal-db/ecocal.py chart compare --name "Consumer Price Index (YoY),Producer Price Index (YoY)" --currency CNY --periods 12` |
| 本月事件热力图 / 事件密度 | `python3 skills/ecocal-db/ecocal.py chart heatmap --from YYYY-MM-01 --to YYYY-MM-DD` |
| 偏差分布 / deviation distribution | `python3 skills/ecocal-db/ecocal.py chart deviation --currency USD --periods 50` |
| **分析类** | |
| 上月偏差报告 / 预期偏差统计 | `python3 skills/ecocal-db/ecocal.py analyze deviation-report --from YYYY-MM-01 --to YYYY-MM-DD --impact HIGH` |
| 跨国 CPI 对比分析 / 各国通胀对比 | `python3 skills/ecocal-db/ecocal.py analyze cross-country --name "Consumer Price Index (YoY)" --currency USD,CNY,EUR,JPY,GBP` |
| 非农深度分析 / NFP indicator summary | `python3 skills/ecocal-db/ecocal.py analyze indicator-summary --name "Nonfarm Payrolls" --currency USD --periods 12` |
| NBS PMI 分析 | `python3 skills/ecocal-db/ecocal.py analyze indicator-summary --name "NBS Manufacturing PMI" --currency CNY --periods 12` |

### 参数推断规则

1. **货币代码映射**（用户提国家名时自动转换）：
   - 美国/美联储/US → `USD`
   - 中国/中国人民银行/CN/人民银行 → `CNY`
   - 欧元区/欧洲央行/EMU/EU → `EUR`
   - 日本/日本央行/BOJ → `JPY`
   - 英国/英国央行/BOE → `GBP`
   - 澳大利亚/澳洲/RBA → `AUD`

2. **periods 默认值**：
   - 利率类指标：24 期
   - 其他指标：12 期

3. **日期词转换**（必须转换为具体 YYYY-MM-DD 格式）：
   - "本月" → 当月第一天到最后一天
   - "上月" → 上月第一天到最后一天
   - "本周" → 当周周一到周日
   - "下周" → 下周周一到周日
   - 今天的日期：用 `date` 命令获取

4. **图表输出后**：主动告知用户图表路径，并对数据作简要解读（趋势方向、最新值、与预期对比）

---

## 命令参考

### sync - 同步数据
```bash
python3 skills/ecocal-db/ecocal.py sync
```
- Phase 1: 回填过去 30 天数据
- Phase 2: 滚动更新过去 7 天到未来 14 天
- 首次运行需 2-5 分钟

### backfill - 历史数据回填
```bash
python3 skills/ecocal-db/ecocal.py backfill --start 2025-01-01 --end 2025-12-31
```
- 按月份批量回填历史数据
- 自动跳过已存在的数据

### today / week - 查看事件
```bash
python3 skills/ecocal-db/ecocal.py today
python3 skills/ecocal-db/ecocal.py today --currency USD,CNY --impact HIGH
python3 skills/ecocal-db/ecocal.py week --impact HIGH,MEDIUM
```

### range - 按日期范围查询
```bash
python3 skills/ecocal-db/ecocal.py range 2026-03-01 2026-03-31
python3 skills/ecocal-db/ecocal.py range 2026-03-01 2026-03-31 --country CN --impact HIGH
```

### updated - 最近更新
```bash
python3 skills/ecocal-db/ecocal.py updated --since 4
```

### stats - 数据库统计
```bash
python3 skills/ecocal-db/ecocal.py stats
```

---

## 图表命令

### chart trend - 指标趋势图
```bash
python3 skills/ecocal-db/ecocal.py chart trend --name "Consumer Price Index (YoY)" --currency USD --periods 12
python3 skills/ecocal-db/ecocal.py chart trend --name "Fed Interest Rate Decision" --periods 24
python3 skills/ecocal-db/ecocal.py chart trend --name "NBS Manufacturing PMI" --currency CNY
```

### chart surprise - 预期偏差图
```bash
python3 skills/ecocal-db/ecocal.py chart surprise --name "Nonfarm Payrolls" --currency USD --periods 12
python3 skills/ecocal-db/ecocal.py chart surprise --currency USD --impact HIGH --periods 20
```

### chart compare - 跨国/跨指标对比图
```bash
python3 skills/ecocal-db/ecocal.py chart compare --name "Consumer Price Index (YoY)" --currency USD,CNY,EUR,JPY
python3 skills/ecocal-db/ecocal.py chart compare --name "Consumer Price Index (YoY),Producer Price Index (YoY)" --currency CNY
```

### chart heatmap - 事件密度热力图
```bash
python3 skills/ecocal-db/ecocal.py chart heatmap --from 2026-03-01 --to 2026-03-31
```

### chart deviation - 偏差分布图
```bash
python3 skills/ecocal-db/ecocal.py chart deviation --currency USD --periods 50
```

---

## 分析命令

### analyze deviation-report - 偏差报告
```bash
python3 skills/ecocal-db/ecocal.py analyze deviation-report --from 2026-03-01 --to 2026-03-17 --impact HIGH
```

### analyze cross-country - 跨国对比
```bash
python3 skills/ecocal-db/ecocal.py analyze cross-country --name "Consumer Price Index (YoY)" --currency USD,CNY,EUR,JPY,GBP
```

### analyze indicator-summary - 单指标分析
```bash
python3 skills/ecocal-db/ecocal.py analyze indicator-summary --name "NBS Manufacturing PMI" --currency CNY --periods 12
```

### analyze week-ahead - 下周前瞻
```bash
python3 skills/ecocal-db/ecocal.py analyze week-ahead
python3 skills/ecocal-db/ecocal.py analyze week-ahead --currency USD,CNY
```

---

## 通用参数
| 参数 | 说明 | 示例 |
|---|---|---|
| --currency | 筛选货币（逗号分隔） | USD,CNY,EUR |
| --impact | 筛选影响级别 | HIGH 或 HIGH,MEDIUM |
| --country | 筛选国家代码 | US,CN,JP |
| --name | 事件名称（精确匹配或逗号分隔多个） | "Consumer Price Index (YoY)" |
| --periods | 取最近 N 期数据 | 12 |
| --from / --to | 日期范围 | 2026-03-01 |
| --since | 查看过去 N 小时更新 | 1, 4, 24 |
| --format | 输出格式 | table, json, csv, markdown |

---

## 常用指标名速查

| 类别 | 指标名 | 货币 |
|---|---|---|
| 央行利率 | Fed Interest Rate Decision | USD |
| | ECB Rate On Deposit Facility | EUR |
| | BoJ Interest Rate Decision | JPY |
| | BoE Interest Rate Decision | GBP |
| | PBoC Interest Rate Decision | CNY |
| | RBA Interest Rate Decision | AUD |
| 通胀 | Consumer Price Index (YoY) | 多国 |
| | Producer Price Index (YoY) | 多国 |
| GDP | Gross Domestic Product (QoQ) | 多国 |
| 就业 | Nonfarm Payrolls | USD |
| PMI | NBS Manufacturing PMI | CNY |
| | NBS Non-Manufacturing PMI | CNY |
| | S&P Global Manufacturing PMI | USD/GBP |

---

## 数据覆盖
- 地区：US, EU (EMU/DE/FR/IT/ES), UK, CN, JP, AU, CA, NZ, CH, UA
- 事件：央行决议、CPI/PPI、GDP、PMI、就业、贸易、零售等
- 影响：HIGH / MEDIUM / LOW / NONE
- 数据源：FXStreet Economic Calendar API（无需 API Key）
- 日期范围：2025-01-01 至 2026-03-31（约 14 个月历史数据 + 未来 14 天预告）
- 图表输出：`skills/ecocal-db/output/`

---

## 版权与许可

© 2026 Jaysen. Licensed under the [MIT License](LICENSE).

数据来源：[FXStreet Economic Calendar API](https://calendar-api.fxstreet.com)（`calendar-api.fxstreet.com`）。
本技能仅供个人使用，不存储或二次分发原始数据，数据版权归 FXStreet 所有。
