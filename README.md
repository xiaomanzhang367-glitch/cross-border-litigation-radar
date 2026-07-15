# 美国法院跨境司法风险 AI 预警系统

> Cross-Border Litigation Radar · v0.1 MVP

自动抓取美国联邦及各州法院案件数据，AI 识别中国被告主体，提前预警跨境诉讼风险，
对接律所完成 **美方应诉 + 国内执行抗辩** 全链条服务。

详细产品需求见 [PRD.md](./PRD.md)，技术栈见 [TECH_STACK.md](./TECH_STACK.md)，
自动开发过程见 [AUTO_LOG.md](./AUTO_LOG.md)，人工待办见 [HUMAN_TODO.md](./HUMAN_TODO.md)。

---

## 快速启动（Windows / PowerShell）

### 1. 后端（Python 3.11 +）

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate
pip install -r requirements.txt
copy .env.example .env       # 可选：往里填 COURTLISTENER_TOKEN 等
python -m alembic upgrade head
```

启动 API 服务（8000）：

```powershell
python -m uvicorn app.main:app --reload --port 8000
# 打开 http://localhost:8000/docs 看交互文档
```

### 2. 前端（Node 20+）

```powershell
cd frontend
npm install
npm run dev
# 打开 http://localhost:5173
```

### 3. 灌一批 demo 数据

```powershell
cd backend
.venv\Scripts\python.exe ..\scripts\seed_demo.py
```

这会：
- 用内置样本数据 (`app/ingest/samples.py`) 灌入 5 起案件（Nintendo/Sunpower/LV/Acme/SEC）
- 跑一遍 enrich（中国主体识别）+ 打分
- 建 demo 账号 `demo@example.com` / `demo1234`
- 加两个关注词（Shenzhen、Zhejiang）
- 入驻 3 家合作律所
- 派单预警（SMTP 未配 → 邮件正文打印到控制台）

登录 `http://localhost:5173/login` 用 `demo@example.com` / `demo1234` 即可查看看板。

---

## 数据管道 CLI

| 命令 | 作用 |
|---|---|
| `python -m app.ingest.run_courtlistener --samples` | 手动灌 sample 数据 |
| `python -m app.ingest.run_courtlistener --days 7 --limit 50` | 从 CourtListener 拉真实近 7 天 dockets（需 token） |
| `python -m app.enrich.run_enrich --reset` | 重跑中国主体识别 |
| `python -m app.scoring.run_scoring` | 重跑风险打分 |
| `python -m app.scheduler run-once --samples` | 端到端 pipeline (ingest→enrich→score→dispatch) |
| `python -m app.scheduler serve` | 后台每 6 小时自动扫描一次 |

---

## 测试

```powershell
# 后端 pytest（57+）
cd backend
.venv\Scripts\python.exe -m pytest -q

# 前端 Playwright e2e
cd frontend
npx playwright install chromium         # 首次
npx playwright test
```

---

## 目录结构

```
cross-border-litigation-radar/
├── backend/                        FastAPI + SQLAlchemy + Alembic
│   ├── app/
│   │   ├── ingest/                 CourtListener v4 client + sample fixture
│   │   ├── enrich/                 中国主体识别（规则+拼音+相似度）
│   │   ├── scoring/                风险评分 v1
│   │   ├── notify/                 邮件+飞书+企业微信 通知
│   │   ├── service_defect/         Hague 送达瑕疵清单生成器
│   │   ├── api/                    REST endpoints
│   │   ├── scheduler.py            全流程编排
│   │   ├── models.py               12 张表
│   │   └── main.py                 FastAPI app
│   ├── alembic/                    数据库迁移
│   └── tests/                      pytest
├── frontend/                       React 18 + Vite + TS + Tailwind
│   ├── src/
│   │   ├── lib/                    api / auth / types / utils
│   │   ├── components/             Layout / TierBadge
│   │   └── pages/                  Login/Register/Dockets/Detail/Watchlist/Alerts/LawFirm
│   └── e2e/                        Playwright specs
├── scripts/
│   └── seed_demo.py                一键 demo 灌数据
├── PRD.md
├── TECH_STACK.md
├── HUMAN_TODO.md                   需你处理的事项（第三方 token 等）
└── AUTO_LOG.md                     自动开发日志
```

---

## 已知遗留 / Sprint 2

- **CourtListener API Token**：MVP 使用内置 sample 数据。加了 token 后端自动切到真实数据源（`HUMAN_TODO [H01]`）
- **LLM 二次判定**：对疑难主体加 Claude 二次判定（`HUMAN_TODO [H02]`）
- **中国工商反查**：拿到 USCC 精确锁定唯一实体（`HUMAN_TODO [H05]`）
- **PACER Fetch**：深挖 complaint PDF 原文供 LLM 抽取案由/金额（`HUMAN_TODO [H06]`）
- **判决书 RAG + 图谱**：见 PRD §4.2

---

*生成器: Claude Code /autonomous-dev · MVP 完成于 2026-07-15*
