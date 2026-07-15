# 自主开发日志

> 每完成一个任务，追加一条记录：做了什么 / 验收结果 / 备注。

## 2026-07-15
- **初始化**：创建项目目录、写 PRD、TECH_STACK、HUMAN_TODO、AUTO_LOG，`git init`。
- **Task #1 完成 · 脚手架**：
  - backend: FastAPI + SQLAlchemy 2 + Alembic + httpx + pypinyin + rapidfuzz + jose + APScheduler，`uvicorn app.main:app` 起 8000，`GET /health` 返回 `{status:"ok"}` ✅
  - frontend: Vite + React 18 + TS + TailwindCSS + TanStack Query + react-router-dom + axios + zustand，`npm run dev` 起 5173，页面标题命中「跨境司法风险预警 · Cross-Border Litigation Radar」，展示中文首页 + 后端连接状态卡片 ✅
  - Commit: 3c7f045
- **Task #2 完成 · 数据库层**：12 张业务表 (courts/dockets/parties/docket_entries/china_signals/risk_scores/users/watchlists/alerts/law_firms/case_leads/service_defect_checklists)；Alembic 初始迁移 `db43fb6aaf62_initial_schema.py` 已 upgrade head 到 `backend/data/dev.sqlite3`；3 个 pytest 冒烟测试全绿 (docket 全关系图 / user-watchlist-alert / law_firm JSON 列)。Commit: f0eb894
- **Task #3 完成 · CourtListener 客户端**：`app/ingest/courtlistener.py` httpx 异步客户端，含 rate-limit throttling + 429/5xx 重试 + Token 认证；`app/ingest/samples.py` 5 条真实结构 sample dockets (Nintendo/Sunpower/LV/Acme/SEC)；无 token 自动 fallback；`python -m app.ingest.run_courtlistener --samples` 入库 4 courts / 5 dockets / 16 parties；CourtListener v4 强制鉴权已在 HUMAN_TODO [H01] 记录 (人工待办)；共 8 pytest 全绿 (含 401/429 mock)。Commit: 2bfe251
- **Task #4 完成 · 中国主体识别**：`app/enrich/china_detector.py` 综合规则引擎 (地名 0.60 + 后缀 0.18 + 拼音密度 0.10-0.25 + 全大写 +0.05 + 明星品牌负样本 -0.35 + Schedule-A context +0.10)；覆盖全部 34 省市 + 92 主要城市；`app/enrich/run_enrich.py` CLI；对 sample data 端到端跑：**5/5 docket 全部处理，4/5 命中为中国被告** (Nintendo/Sunpower/LV/SEC-Wuxi)，Broadcom 正确判为非中国。27 条参数化单测 + 8 条其他 = 35 pytest 全绿。LLM 二次判定占位保留 (H02)。Commits: 95cf503 + eda1dda
- **Task #5 完成 · 风险评分**：`app/scoring/risk.py` 6 因子 (案由/中国被告置信度/Schedule A/法院辖区/被告数/答辩期紧迫)；答辩期用 FRCP 12(a) 21天基线。tier 分档 LOW<31, MID<56, HIGH<81, CRITICAL≥81。真数据分布：CRITICAL 2 (LV+Nintendo Schedule A) / HIGH 2 (Sunpower-Zhejiang + SEC-Wuxi) / MID 1 (Broadcom) / LOW 0。7 单测全绿。ingest/enrich 现支持注入 session（测试隔离更干净），42 pytest 从 repo root 全绿。Commits: ec686c8 + 7b34017

### 中间盘点 (完成 5/15)
- 全部 42 pytest 绿；backend 骨架、DB 模型、CourtListener 客户端 (含 sample fallback)、中国主体识别、风险评分五大核心模块就绪
- 已入库的 sample 演示数据：5 dockets / 4 courts / 16 parties / 5 china_signals / 5 risk_scores
- 下一段：API + Auth + 前端页面，把已有数据管道暴露给用户
- 人工待办：CourtListener token (H01)，其余 H02-H06 均为 Sprint 2 增强
