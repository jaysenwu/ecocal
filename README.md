# ecocal-db — Economic Calendar Database Skill

> **© 2026 Jaysen** | [MIT License](LICENSE)
>
> 基于 FXStreet API 的本地经济日历数据库技能，支持全球主要货币的经济事件抓取、查询、图表生成与对比分析。

---

## 功能特性

- **自动同步**：每小时抓取全球经济日历事件，存入本地 SQLite
- **历史回填**：支持从 2025 年起的历史数据补录
- **多维查询**：按日期/国家/影响级别/货币筛选
- **5 种图表**：趋势图、偏差图、跨国对比、热力图、分布图
- **4 种分析报告**：偏差报告、跨国对比、单指标深度分析、下周前瞻
- **无需 API Key**：数据来自 FXStreet 公开接口

**覆盖地区**：US, EU (EMU/DE/FR/IT/ES), UK, CN, JP, AU, CA, NZ, CH, UA

---

## 安装

### 1. 安装 Python 依赖

```bash
pip3 install ecocal pandas matplotlib python-dateutil scipy
```

| 库 | 用途 | 来源 |
|---|---|---|
| `ecocal` | FXStreet 经济日历数据抓取 | [PyPI](https://pypi.org/project/ecocal/) · [GitHub](https://github.com/lcsrodriguez/ecocal) |
| `pandas` | 数据处理 | PyPI |
| `matplotlib` | 图表生成 | PyPI |
| `python-dateutil` | 日期计算 | PyPI |
| `scipy` | 偏差分布图 KDE 曲线（可选）| PyPI |

> **注意**：`ecocal` 是 PyPI 公开包（作者：Lucas Rodriguez），无需私有源，直接 `pip3 install ecocal` 即可。若环境权限受限，使用 `pip3 install ecocal --user`。

### 2. 初始化数据库

```bash
python3 ecocal.py setup
```

### 3. 首次同步数据

```bash
# 同步过去 30 天 + 未来 14 天（约 2-5 分钟）
python3 ecocal.py sync

# 可选：回填更长历史数据
python3 ecocal.py backfill --start 2025-01-01 --end 2025-12-31
```

---

## 快速上手

```bash
# 查看今日 HIGH/MEDIUM 事件
python3 ecocal.py today --impact HIGH,MEDIUM

# 查看本周事件
python3 ecocal.py week --impact HIGH

# 数据库概览
python3 ecocal.py stats

# 美联储利率走势图（最近 24 期）
python3 ecocal.py chart trend --name "Fed Interest Rate Decision" --periods 24

# 中美 CPI 对比图
python3 ecocal.py chart compare --name "Consumer Price Index (YoY)" --currency USD,CNY

# 下周重要事件前瞻
python3 ecocal.py analyze week-ahead --currency USD,CNY
```

---

## 命令总览

| 命令 | 用途 |
|---|---|
| `ecocal setup` | 初始化数据库 |
| `ecocal sync` | 同步数据（回填 + 增量更新）|
| `ecocal backfill --start ... --end ...` | 历史数据回填 |
| `ecocal today` | 今日事件 |
| `ecocal week` | 本周事件 |
| `ecocal range <from> <to>` | 指定日期范围查询 |
| `ecocal updated [--since N]` | 最近 N 小时更新的事件 |
| `ecocal stats` | 数据库统计 |
| `ecocal chart trend` | 指标历史趋势图 |
| `ecocal chart surprise` | Actual vs Consensus 偏差图 |
| `ecocal chart compare` | 跨国/跨指标对比图 |
| `ecocal chart heatmap` | 事件密度热力图 |
| `ecocal chart deviation` | 偏差分布直方图 |
| `ecocal analyze deviation-report` | 预期偏差统计报告 |
| `ecocal analyze cross-country` | 跨国同类指标对比 |
| `ecocal analyze indicator-summary` | 单指标深度分析 |
| `ecocal analyze week-ahead` | 下周重要事件前瞻 |

---

## 目录结构

```
ecocal-db/
├── SKILL.md            # Claude Code 技能注册文档
├── ecocal.py           # 统一命令入口
├── requirements.txt    # Python 依赖
├── scripts/
│   ├── setup_db.py     # 数据库初始化
│   ├── sync.py         # 两阶段同步
│   ├── backfill.py     # 历史回填
│   ├── query.py        # 查询命令
│   ├── chart.py        # 图表生成
│   ├── analyze.py      # 分析报告
│   └── utils.py        # 公共函数库
├── data/               # SQLite 数据库（.gitignore 排除）
└── output/             # 图表输出（.gitignore 排除）
```

---

## 数据来源说明

数据来自 [FXStreet Economic Calendar API](https://www.fxstreet.com/economic-calendar)，无需注册或 API Key。本技能不存储或二次分发 FXStreet 的原始数据，仅用于个人分析用途。数据版权归 FXStreet 所有。

---

## 系统要求

- **平台**：macOS (M 系列推荐) / Linux
- **Python**：3.11+
- **数据库**：SQLite 3（Python 标准库自带）
- **中文字体**：PingFang SC（macOS 自带，用于图表中文标签）

---

## 许可证

本项目基于 [MIT License](LICENSE) 开源。

© 2026 Jaysen. All rights reserved.
