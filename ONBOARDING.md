# 队友接手指南 · ONBOARDING

欢迎加入 Cross-Border Litigation Radar。这份文档告诉你**怎么在半小时内把项目在本地跑起来 + 领第一个任务**。技术细节看 [README.md](./README.md),这里只讲"人"的部分。

---

## 半小时上手路径

### 0. 先了解你在做什么(5 分钟)

按顺序读:
1. [README.md](./README.md) §1-2 — 项目一句话说明 + 快速启动
2. [PRD.md](./PRD.md) §1-3 — 产品定位、目标用户、核心用户故事
3. [AUTO_LOG.md](./AUTO_LOG.md) 最后一段"最终盘点" — 现在做到哪了

### 1. 环境准备(10 分钟)

需要装:
- **Python 3.11+**([python.org](https://www.python.org/downloads/) 安装时勾 "Add to PATH")
- **Node 20+**([nodejs.org](https://nodejs.org/))
- **Git**
- 一个你惯用的编辑器 — VSCode / Cursor / 任意能装 workbuddy 的宿主都行

Windows 用 PowerShell,Mac/Linux 把 `.venv\Scripts\Activate` 换成 `source .venv/bin/activate`。

### 2. Clone + 启动(10 分钟)

跟着 [README.md §快速启动](./README.md#快速启动windows--powershell) 走。三段:后端起 8000、前端起 5173、`scripts/seed_demo.py` 灌样本数据。

跑通的标志:
- 浏览器打开 http://localhost:5173/login,用 `demo@radar.local` / `demo1234` 能登进去
- 看板上有 5 条案件,其中 2 条红色 CRITICAL / 2 条橙色 HIGH
- 点任一案件进去能看到"数据溯源 · Provenance"卡片(4 步时间线)

### 3. 跑一遍测试(5 分钟)

```powershell
cd backend
.venv\Scripts\python.exe -m pytest -q
```

应该全绿。如果有失败,**先别急着改**,在群里 @ 一下 —— 可能是环境差异,不是你的问题。

---

## 项目现状速查

| 想知道 | 看哪 |
|---|---|
| 现在做到什么进度 | [AUTO_LOG.md](./AUTO_LOG.md) 从下往上 |
| 有哪些代办的技术任务 | 群里问 · 或看 GitHub Issues |
| 需要人手配置的 API token | [HUMAN_TODO.md](./HUMAN_TODO.md) |
| 数据库结构 | `backend/app/models.py` |
| 前端页面清单 | `frontend/src/pages/` |
| 抓取管道各阶段 | `backend/app/scheduler.py` `run_pipeline()` |
| 项目自定义规范(commit / 代码风格 / AI 用法) | [AGENTS.md](./AGENTS.md) ⚠️ 用 AI 工具前必读 |

---

## 用 workbuddy / Cursor / 其他 AI 助手时

这个项目**是由 AI 辅助生成的**,已经积累了一些规范。你用你的工具接手前,请:

1. **让工具读 [AGENTS.md](./AGENTS.md)** — 里面有 commit 规范、SQLite 事务模式、样本 fallback 策略等**从代码里看不出来的隐性约束**。多数 AI 编辑器(Cursor / Continue / Cline / Aider / workbuddy)都会自动加载项目根的 `AGENTS.md`。
2. **让工具读 [HUMAN_TODO.md](./HUMAN_TODO.md)** — 需要真实 token 才能跑的功能,别让 AI 现场瞎编 mock。
3. **不要让 AI 直接改 `alembic/versions/*`** — 数据库迁移改错会污染大家的本地 DB。要动 schema,先跟大家同步,再让 AI 用 `alembic revision --autogenerate` 生成。

---

## 认领任务的三种情形

**A. "我想跟着现有 sprint 做"** — 看 [PRD.md](./PRD.md) §Sprint 2 待办清单,或 GitHub Issues 里 `good-first-issue` 标签。

**B. "我发现一个 bug"** — 开 issue → 自己认领 → 建 feature 分支 → PR。分支命名 `fix/xxx` 或 `feat/xxx`。

**C. "我想做个大改动 / 加个大模块"** — 先在群里说一嗓子,避免和别人撞车。大改动写个短 RFC 贴到 issue 里(3 段就够:动机 / 方案 / 影响面)。

---

## 分支和 PR 约定

- `master` = 可运行的主干,直接 push 需 review
- 个人分支 `feat/<名字>-<功能>` 或 `fix/<描述>`
- PR 要求:后端改动附 `pytest -q` 截图;前端改动附 `npx tsc --noEmit` 截图
- Commit message 用中英混排都行,但**不要**用工具自动加的 `Co-Authored-By` 尾巴(见 [AGENTS.md](./AGENTS.md))

---

## 常见坑

| 症状 | 原因 | 解 |
|---|---|---|
| 前端白屏,控制台 `does not provide an export named 'Xxx'` | lucide-react 图标不存在 | 到 [lucide.dev](https://lucide.dev/icons) 挑一个存在的替代 |
| pytest 报 `database is locked` | SQLite 单写者,某处长事务没关 | 用短事务 · 看 [AGENTS.md](./AGENTS.md) 的"SQLite 事务"节 |
| `alembic upgrade head` 报 duplicate column | 本地 DB 和 head 不一致 | 删 `backend/data/dev.sqlite3` 重跑 seed(**只在自己电脑**这么做) |
| 前端 `Cannot GET /api/xxx` | 后端没启动 / 后端 CORS 未放行 | 确认 `.env` 里 `FRONTEND_ORIGIN=http://localhost:5173` |

---

## 联系方式

- 项目群:__(填你的)__
- 卡住 30 分钟以上就 @ 出来,不要闷头搞
- 找不到人 → 直接开 issue,别在私信里堆

祝顺利。
