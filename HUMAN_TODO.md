# 人工待办清单

> 系统会写入需要你亲自处理的事项。逐条完成后把变量填入 `backend/.env`。
> 未处理前，相关功能会使用 mock/sample 数据或返回明确占位错误，不影响系统启动。

---

## [H01] CourtListener API Token（**核心，MVP 必需**）

- **为什么需要你**：CourtListener v4 REST 已强制鉴权，`/dockets/` `/parties/` 匿名一律 401。免费账号即可拿 token（5 req/min），做真实抓取无绕行方案。
- **具体怎么做**：
  1. 打开 https://www.courtlistener.com/sign-up/ 注册免费账号（邮箱验证即可）
  2. 登录后进入 https://www.courtlistener.com/profile/ ，页面上有一栏 **API Token**（形如 `abcdef0123456789…`）
  3. 复制那串 token
  4. （可选）如果之后要跑大规模抓取，可以在 https://free.law/donate/ 捐赠 $10+/mo 升级为 Member，速率限制会大幅提高
- **拿到后填哪里**：`backend/.env` 里的
  ```
  COURTLISTENER_TOKEN=<你的 token>
  ```
- **相关代码位置**：
  - `backend/app/ingest/courtlistener.py:22` (BASE_URL / 鉴权头拼接)
  - `backend/app/ingest/courtlistener.py:200` (`run_ingest`；没 token 会自动 fallback 到 `samples.py` 的 5 条示例案件)

---

## [H02] Anthropic Claude API Key（LLM 二次判定；Sprint 2）

- **为什么需要你**：正则+拼音识别中国主体已经覆盖约 80% 情况，剩下疑难主体（例如英文名完全没中国地名的空壳公司，或个人被告）需要 LLM 综合判断。用你现有的 API 网关也可以。
- **具体怎么做**：
  1. 拿到一份 Anthropic API key（`sk-ant-...`）——或者用你现在这台机器 `~/.claude/config.json` 里同一份 gateway token 也行，把 `ANTHROPIC_BASE_URL` 一起填进 `.env`
  2. 每月大概 $10-20 就够 MVP 用（每 docket 大约 1000 tokens）
- **拿到后填哪里**：`backend/.env`
  ```
  ANTHROPIC_API_KEY=<key>
  ANTHROPIC_BASE_URL=<可选，如 https://moyuu.cc/anthropic>
  ```
- **相关代码位置**：`backend/app/enrich/llm_judge.py`（会在 Sprint 2 生成；MVP 保留占位函数）

---

## [H03] SMTP 邮件账号（预警推送；MVP 后期需要）

- **为什么需要你**：预警系统需要能真实发邮件给企业法务客户。开发阶段用 Mailtrap 或 QQ/163 SMTP 都行。
- **具体怎么做**（推荐 Mailtrap，30 秒开完）：
  1. 打开 https://mailtrap.io/ → 注册 → 进 Sandbox → 拿 SMTP credentials（host/port/user/pass）
  2. 或用 QQ 邮箱：设置 → 账户 → 开启 IMAP/SMTP → 获取"授权码"
- **拿到后填哪里**：`backend/.env`
  ```
  SMTP_HOST=sandbox.smtp.mailtrap.io
  SMTP_PORT=2525
  SMTP_USER=<user>
  SMTP_PASSWORD=<pass>
  SMTP_FROM=noreply@radar.local
  ```
- **相关代码位置**：`backend/app/notify/email.py`（Task #8 生成）

---

## [H04] 飞书 / 企业微信 Webhook URL（可选，站外通知）

- **为什么需要你**：律所工作台希望即时看到高危案件，飞书/企微群机器人比邮件更快。
- **具体怎么做**：飞书群 → 设置 → 群机器人 → 添加自定义机器人 → 拿 webhook URL
- **拿到后填哪里**：`backend/.env` 里 `FEISHU_WEBHOOK_URL=` 或 `WECOM_WEBHOOK_URL=`
- **相关代码位置**：`backend/app/notify/webhook.py`（Task #8 生成）

---

## [H05] 天眼查 / 企查查 API Key（工商反查；Sprint 2）

- **为什么需要你**：从美国案件里拿到的中文/拼音公司名，反查国内 USCC 才能精确锁定唯一实体。
- **具体怎么做**：天眼查开放平台 https://open.tianyancha.com/ 认证个人开发者 → 申请免费额度（一般 100 次/天试用）
- **拿到后填哪里**：`backend/.env` `TIANYANCHA_TOKEN=`
- **相关代码位置**：`backend/app/enrich/uscc_lookup.py`（Sprint 2）

---

## [H06] PACER 账号凭据（深挖付费文档；Sprint 2+）

- **为什么需要你**：CourtListener 只镜像了社区上传过的 PACER 文档；如果想拿到最新 complaint PDF 原文（做 LLM 抽案由/金额），需要 RECAP Fetch API 用你的 PACER 凭据实时购买（$0.10/页，$3/文件上限）。
- **具体怎么做**：https://pacer.uscourts.gov/register-account 注册 → 拿 username/password（记得每 180 天要改一次）
- **拿到后填哪里**：`backend/.env` `PACER_USER=` / `PACER_PASSWORD=`
- **相关代码位置**：`backend/app/ingest/recap_fetch.py`（Sprint 2）
