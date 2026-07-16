# AGENTS.md — 项目自定义规范(给 AI 助手读)

> 兼容 Cursor / Continue / Cline / Aider / workbuddy / Claude Code 等基于 AGENTS.md 的编辑器。人也可以读。
> 这份文档汇总**从代码里看不出来但一定要遵守的隐性约束**。修改代码前请通读。

---

## 项目概览

**Cross-Border Litigation Radar** — 美国法院跨境司法风险 AI 预警平台。抓取美联邦 + 各州法院案件,识别中国被告主体,给国内律所送预警。

栈:FastAPI + SQLAlchemy 2 + SQLite(dev)/ Postgres(prod)· React 18 + Vite + TypeScript + Tailwind · APScheduler。

---

## Commit 规范

- **不要在 commit message 末尾加 `Co-Authored-By: Claude <...>` 之类的 AI 署名尾巴**。项目主人明确不要这个。
- 用 `feat: / fix: / chore: / docs: / test: / refactor:` 前缀。中英混排都可以。
- Commit **粒度小**:一个逻辑改动一个 commit。不要把 5 个不相关改动塞一个 commit。
- 描述写"为什么",不是"改了什么"—— `git diff` 已经告诉你改了什么了。
- **别用 `--no-verify` 跳 hook** —— 除非用户显式让你跳。

---

## HUMAN_TODO 模式

遇到"需要用户去申请 API token / 注册第三方账号 / 拿到 credential 才能真跑"的场景:

1. **不要停下来问用户** —— 直接把要跑的部分用 mock / sample 数据实现,让系统能启动、能测试
2. **把需要人做的事情追加到 [HUMAN_TODO.md](./HUMAN_TODO.md)**,格式:
   ```
   ## [Hxx] 事项标题
   - 为什么需要你
   - 具体怎么做(带 URL、步骤)
   - 拿到后填哪里(`.env` 变量名)
   - 相关代码位置(文件:行号)
   ```
3. 在代码里留 `# HUMAN_TODO [Hxx]` 注释指向那条待办

**例子**:CourtListener v4 强制鉴权。没 token 时 `courtlistener.py` 自动 fallback 到 `samples.py` 的 5 条样本数据,系统照常跑;token 在 HUMAN_TODO [H01] 里说清楚怎么申请。

---

## SQLite 事务模式(⚠️ 已踩过的坑)

**SQLite 是单写者数据库。长事务会 block 所有其它写。**

具体规则:
- **不要在长时间函数里持有一个 `SessionLocal()` 实例**。历史教训:`scheduler.run_pipeline` 曾经在函数顶开一个 session 用到底,导致 pipeline 中间的 `upsert_source` 拿不到写权限、报 `database is locked`。
- **用"短事务 + 每次 open 一个新 session"**。看 `backend/app/services/pipeline_status.py` 的 `upsert_source(..., session=None)` 参数:如果调用方传 session 就用它;不传就自己 `SessionLocal()` → `commit()` → `close()`,持有窗口 <100ms。
- 测试里想让多个函数共享 session,用 `conftest.py` 里 `_NoClose` 的 monkeypatch 模式,别改产品代码。

---

## 数据源 fallback 模式

所有对外部数据源(CourtListener / SEC EDGAR / GSXT / SMTP / 飞书 webhook)的调用**必须**:

1. **能在没 credential 的情况下退化到本地样本/日志输出**,让开发者无 token 也能跑通 e2e
2. **把 fallback 事实写入 `IngestSourceStatus`**(`uses_samples=True` 或 `is_live=False`),让 `/app/pipeline` 面板能诚实展示"当前在用样本数据"
3. **不要静默失败**。如果一个源真挂了,写 `last_error` 和 `last_error_at`,让面板红色告警

---

## 前端约定

### 图标
- 只用 [lucide-react](https://lucide.dev/icons) 里**确实存在**的图标。不确定就先 `grep` node_modules 或去 lucide.dev 搜。
- **不要用 `Github` 图标** —— 当前锁定版本没这个 export。用 `BookOpen` / `Code` / `Package` 等替代。

### 色板(严格遵守)
- 项目主色系:**ink(墨黑) + gold(金)**,营造"专业法律" tone
- 不要引入 Tailwind 默认蓝/绿以外的鲜色,除非用于状态语义(`text-ok` `text-warn` `text-danger`)
- 标题用 `font-serif`,正文 `font-sans`

### 数据获取
- 全部走 `TanStack Query`,不要 `useEffect + fetch`
- 实时数据流用 `EventSource`(SSE),不要 WebSocket

---

## 后端约定

### 目录结构语义

```
backend/app/
├── ingest/       抓取(与外部数据源交互 · 必须 fallback)
├── enrich/       打标(中国主体识别 / USCC 反查 · 纯数据处理)
├── scoring/      评分(纯函数 · 无 IO 副作用)
├── notify/       通知(邮件/webhook · 必须 fallback)
├── service_defect/  Hague 送达瑕疵清单
├── services/     跨模块状态服务(如 pipeline_status)
├── api/          FastAPI 路由(只做参数校验 + 转发,不写业务)
└── scheduler.py  编排(串起 ingest → enrich → score → notify)
```

**加新代码前先想它属于哪个目录**。不要在 `api/` 里写业务,不要在 `scoring/` 里发 HTTP 请求。

### 测试
- pytest 用 tmp_path 的 SQLite,不碰 dev.sqlite3
- 新增 API 端点必须有对应的 `test_pipeline_api.py` 风格集成测试
- 用 `MockTransport` mock httpx 请求,别真调外网

### Alembic
- schema 变更走 `alembic revision --autogenerate -m "描述"`
- **不要手写迁移文件**,除非 autogenerate 生成的有问题
- 提交前跑一遍 `alembic upgrade head` 再 `alembic downgrade -1` 再 `upgrade head`,确保可逆

---

## 敏感数据

- `.env` 已在 `.gitignore` 里,**永远不要 `git add backend/.env`**
- 提交前如果对某个文件不确定,`git status` + 内容双检
- Demo 密码(如 `demo1234`、`e2e-password-12345`)是**测试固件**,不是敏感数据
- 真实 API token 只出现在开发者本地的 `.env`,不出现在代码/文档/commit 里

---

## AI 助手行为准则

如果你是 Cursor / Continue / Claude / workbuddy 等 AI 编辑器:

1. **改代码前先 grep** — 别凭记忆写 API,项目里可能已经有 helper
2. **遇到不确定的用户意图,先问再动手** — 除非在 auto mode 下且改动是明显 reversible
3. **不要主动创建文档 `.md` 文件** — 除非用户明确要
4. **不要往代码里写多行注释** — 项目风格是"命名清楚,少注释"。只在**行为反直觉时**加一行 why-comment
5. **不要引入新依赖**,除非讨论过。当前后端依赖锁在 `requirements.txt`,前端在 `package.json`
6. **commit 前跑 pytest / tsc**,别把红色测试推上去

---

## 已知踩过的坑索引

方便新 AI 助手快速避雷:

| 症状 | 根因 | 记录位置 |
|---|---|---|
| `database is locked` in pipeline | 长事务持有 session | `services/pipeline_status.py` 里的短事务写法 |
| `/app/pipeline` 白屏 | lucide-react 无 `Github` export | 只用 lucide.dev 上确认存在的图标 |
| pytest fixture `client` not found | fixture 定义在 test_api.py 而非 conftest | `tests/conftest.py` 已 hoist 所有共享 fixture |
| `bcrypt` warning + 登录失败 | passlib 4.x + bcrypt 5.x 不兼容 | `requirements.txt` 锁 `bcrypt==4.0.1` |
| e2e_http.py 连 `localhost:8000` ABORT | Windows localhost 优先解 IPv6 ::1 | 用 `http://127.0.0.1:8000` |

---

*这份 AGENTS.md 会持续更新。踩了新坑请追加。*
