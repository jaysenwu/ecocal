# Changelog

All notable changes to ecocal-db are documented here.

---

## [1.1.1] — 2026-03-17

### Changed
- `sync.py` 移除 Phase 1（Backfill），每小时同步只执行滚动更新（过去 7 天→未来 14 天），历史回填由 `backfill` 命令负责

---

## [1.1.0] — 2026-03-17

### Added
- 图表生成模块 `chart.py`：支持 trend / surprise / compare / heatmap / deviation 五种图表
- 对比分析模块 `analyze.py`：支持 deviation-report / cross-country / indicator-summary / week-ahead 四种分析报告
- 历史回填脚本 `backfill.py`：按月份批量导入历史数据
- `README.md`：面向用户的快速入门文档
- `LICENSE`：MIT 许可证，版权归属 Jaysen
- `.gitignore`：排除数据库文件和图表输出文件
- `fetch_ecocal()` 网络重试机制（失败自动重试 2 次，间隔 30 秒）
- `sync.py` / `backfill.py` 异常堆栈追踪（traceback）
- SKILL.md 新增 `version`、`author`、`license` frontmatter 字段
- SKILL.md 新增版权声明章节

### Changed
- SKILL.md 意图识别映射表扩展至 21 个常见场景

---

## [1.0.0] — 2026-03-01

### Added
- 初始版本：SQLite 经济日历数据库核心功能
- `setup_db.py`：数据库初始化（39 字段表结构 + 7 个索引）
- `sync.py`：两阶段同步（回填 30 天 + 滚动更新 7+14 天）
- `query.py`：查询命令（today / week / range / updated / stats）
- `utils.py`：公共函数库（DB 连接、fetch_ecocal、upsert、格式化）
- `ecocal.py`：统一命令入口
- `SKILL.md`：Claude Code 技能注册文档
- `requirements.txt`：Python 依赖清单
- WAL 模式 SQLite 配置（并发读写支持）
- 多格式输出：table / json / csv / markdown
