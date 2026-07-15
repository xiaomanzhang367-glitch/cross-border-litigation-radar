# 技术栈选型

## 后端 (Python)
- **FastAPI** — 现代 async web 框架，OpenAPI 文档自动生成
- **SQLAlchemy 2.x + Alembic** — ORM + 迁移
- **SQLite** (开发) → **PostgreSQL** (v0.2 生产)
- **APScheduler** — 定时抓取任务
- **httpx** — 异步 HTTP 客户端 (调 CourtListener)
- **Juriscraper** — 州法院抓取 (作为 pip 依赖引入)
- **pypinyin** — 拼音生成
- **rapidfuzz** — 字符串模糊匹配
- **passlib[bcrypt] + python-jose** — 密码哈希与 JWT
- **pytest + pytest-asyncio** — 测试
- **ruff** — 代码规范

## 前端 (TypeScript)
- **React 18 + Vite** — 前端框架与构建工具
- **TypeScript** — 类型安全
- **TailwindCSS** — 原子化样式
- **shadcn/ui** (Radix) — 组件库
- **TanStack Query** — 数据获取与缓存
- **React Router v6** — 路由
- **Zustand** — 轻状态管理
- **date-fns** — 时间处理
- **Recharts** — 图表 (风险分布/时序)
- **Playwright** — e2e 测试 (自我验收用)

## 基础设施
- **本地开发**：uvicorn + vite 本地跑；两服务同一 monorepo
- **端口约定**：后端 `http://localhost:8000`；前端 `http://localhost:5173`
- **数据库文件**：`backend/data/dev.sqlite3`
- **代码组织**：monorepo
  ```
  cross-border-litigation-radar/
  ├─ backend/
  ├─ frontend/
  ├─ docs/
  ├─ scripts/
  ├─ PRD.md
  ├─ TECH_STACK.md
  ├─ HUMAN_TODO.md
  └─ AUTO_LOG.md
  ```

## 为什么选 Python 而不是 Node
1. **Juriscraper 是 Python** — 官方州法院抓取库，Node 无对等替代。
2. **CourtListener SDK / 示例代码** 生态都在 Python。
3. **NLP / NER / 拼音处理** — Python 库更成熟 (spaCy、pypinyin、rapidfuzz)。
4. LLM SDK (Anthropic Python) 一等公民。

前端保留 React 是因为要面向律所做复杂表单、看板、图谱。
