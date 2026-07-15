# 美国法院跨境司法风险 AI 预警系统 (Cross-Border Litigation Radar)

> 版本 v0.1 · 2026-07-15 · 作者：自主开发循环 (Claude)

## 1. 一句话定位
自动抓取美国联邦及各州法院案件数据，由 AI 识别中国被告主体，提前预警跨境诉讼风险，对接律所完成"美方应诉 + 国内执行抗辩"全链条服务。

## 2. 背景与痛点

### 2.1 市场痛点
1. **信息不对称**：美国法院公开系统 (PACER / CourtListener / 各州法院站) 分散、语言英文、检索复杂，中国企业和律所很难在被起诉早期发现自己是被告。等到收到送达文书时，答辩窗口 (Rule 12 通常 21 天) 已经很紧。
2. **主体识别难**：中国公司在美诉讼中的名称往往是英文/拼音/意译，且一名多译普遍存在 (Guangzhou ABC vs. GUANGZHOU ABC LIMITED vs. 广州甲乙丙有限公司)，需要 NER + 音译匹配 + 工商信息比对才能锁定唯一实体。
3. **默认判决陷阱**：不少中国企业选择"不应诉"，缺席判决落地后，权利人再来中国申请承认与执行 (依据 2024 修订《民诉法》互惠原则)，此时抗辩已被动。若送达程序违反《海牙送达公约》(中国声明保留 Art.10)，则是国内不予承认执行的核心抗辩点，但通常已错过在美记录送达瑕疵的黄金窗口。
4. **律所服务割裂**：擅长美国诉讼的律师和擅长中国执行抗辩的律师往往不是同一批，客户在两地之间协调成本极高。

### 2.2 政策与合规
- 美国法院记录属公众可及信息 (First Amendment + hiQ v. LinkedIn 判例)，抓取公开 PACER/RECAP/州法院数据合法。
- 数据来源以 **Free Law Project 的 CourtListener REST API v4** 为主 (免费公开、无需认证即可查询)，辅以 **Juriscraper** 抓取州法院官网、**RECAP Archive** 获取 PACER 镜像。
- 面向中国用户展示数据时，仅呈现已公开信息，不做个人隐私二次画像。

## 3. 用户与场景

### 3.1 目标用户
| 角色 | 场景 | 核心诉求 |
|---|---|---|
| **企业法务 / 出海企业风控** | 定期扫描"本公司/关联公司/主要客户"是否成为美国诉讼被告 | 早期预警 + 一键对接美国律师 |
| **跨境争议解决律所** | 挖掘案源，为潜在中国被告提供应诉/抗辩服务 | 案件线索池 + 客户智能匹配 |
| **投行/PE 尽调** | 判断标的公司是否深陷美国诉讼 | 结构化诉讼画像 + 风险评级 |
| **保险公司 (D&O / 责任险)** | 承保前风险评估、承保后事件监控 | 索赔预测 + 时效性告警 |

### 3.2 典型故事
> **情景 A：** 深圳某跨境电商深夜收到平台 IP 冻结邮件。系统 3 天前已在纽约南区新立案（Schedule A 打假案）中匹配到被告"SHENZHEN XYZ TECH CO LTD"，早已给企业法务发出预警，附答辩期倒计时和推荐律师。
>
> **情景 B：** 某中资光伏企业在美被反倾销规避调查后被下游客户起诉合同违约。系统识别案件，判定为高风险 (类型=合同/涉税补偿/金额>1M USD)，一键推送给合作的美国 + 中国律师，生成"送达瑕疵抗辩建议"。

## 4. 功能范围

### 4.1 MVP (本轮开发)
✅ = 本轮必做，🟡 = 本轮做占位 + 待人工，⭕ = v0.2+

| 模块 | 功能 | 优先级 |
|---|---|---|
| **数据接入** | CourtListener REST API v4 拉取新立案 (dockets + parties + attorneys) | ✅ |
| | Juriscraper 抓州法院 (先做加州、纽约、德州、佛罗里达 4 州) | ✅ |
| | RECAP Fetch API (购买 PACER 内容) | 🟡 需用户 PACER 凭据 |
| **中国主体识别** | 规则引擎 (关键词: China / Ltd / Guangzhou / Shenzhen / Beijing 等 + 中英对照城市表) | ✅ |
| | 拼音 / 音译匹配 (pypinyin + 字符串相似度) | ✅ |
| | LLM 二次判定 (Claude/DeepSeek，判断是否中国主体、置信度) | 🟡 需 API Key |
| | 中国工商 (GSXT / 天眼查) 反查 USCC | 🟡 需 API Key |
| **风险评级** | 规则打分 (案由 + 金额 + 法院辖区 + 原告类型 + 律所大小) | ✅ |
| | 缺席判决风险预测 (已过答辩期?、律师是否已出庭?) | ✅ |
| **预警与推送** | 前端案件看板 + 筛选/搜索 | ✅ |
| | 邮件 / 站内通知 | ✅ |
| | 企业微信 / 飞书 webhook | 🟡 需 webhook URL |
| **律所服务对接** | 律所目录 + 案件线索认领 | ✅ |
| | "送达瑕疵抗辩" 检查清单生成器 (Hague Art.10、翻译、中央机关章) | ✅ |
| **账户与订阅** | 用户注册 / 登录 (邮箱+密码, JWT) | ✅ |
| | 关注列表 (公司名 / USCC / 关键词) | ✅ |
| **管理后台** | 抓取任务监控 / 手动重跑 / 数据质量看板 | ✅ |

### 4.1.5 v0.2 (本轮增强 · 应用户"太平淡/门槛高"反馈)
- **Sprint A · 让人一眼上瘾**
  - Landing 页 hero + 3 卖点卡 + 6 秒 pipeline 动画（未登录可看）
  - 免登录 Demo 沙盒 `/demo`，鼠标 hover 每个字段有解释气泡
  - 首次登录 3 步 tour + 全局 tooltip（"CRITICAL 阈值 = 81+"）
- **Sprint B · 体现开源数据源，摆脱黑盒感**
  - `/pipeline` 数据引擎面板：CourtListener/Juriscraper/RECAP 接入状态、24h 抓取时序图、3358 家法院覆盖表、开源致谢
  - 案件详情"数据溯源"卡：直链回 CourtListener 原始 docket
  - 看板"实时抓取日志"流（10s 轮询）
- **Sprint C (待议) · 深接办公工具**
  - 飞书/企微 alert 推送 UI
  - 企查查/天眼查 一键反查中国被告
  - 抗辩清单导出 .docx / 案件列表导出 Excel / 周报 PDF
  - 答辩期 iCal 订阅 URL

### 4.2 v0.3+ (先不做但要预留数据结构)
- ⭕ 判决书全文向量化 + RAG 问答
- ⭕ 中国被告在美律所倾向分析 (哪些律所常代理中方)
- ⭕ 关联案件图谱 (同一被告在多案件中的关联)
- ⭕ 承认执行案件回溯：抓中国法院申请承认美国判决案件，倒推抗辩要点数据集

## 5. 非功能需求

| 维度 | 指标 |
|---|---|
| 数据新鲜度 | CourtListener 新立案 ≤ 24h，本地入库 ≤ 6h |
| 主体识别准确率 | 精确率 (China-defendant P) ≥ 0.9；召回率 ≥ 0.75 (MVP 目标) |
| 系统响应 | 看板列表首屏 < 2s；搜索 < 3s |
| 可用性 | 本地开发跑通即可；上线阶段目标 99% |
| 合规 | 仅使用公开数据；用户数据 (关注列表、邮箱) 中国境内存储 |

## 6. 系统架构 (高层)

```
+-----------------------------+       +------------------------+
| 数据源                      |       | 前端 (React + Vite)    |
| - CourtListener REST v4     |       | - 案件看板             |
| - Juriscraper (州法院)      |  -->  | - 关注列表             |
| - RECAP Fetch API           |       | - 律所工作台           |
| - GSXT / 天眼查 (工商反查)  |       | - 抗辩清单生成器       |
+--------------+--------------+       +-----------+------------+
               |                                  |
               v                                  v
       +-------+----------------------------------+------+
       |   FastAPI 后端 (Python)                          |
       |   ├─ ingest       抓取 & 增量入库               |
       |   ├─ enrich       NER + 拼音匹配 + LLM 判定     |
       |   ├─ scoring      风险打分 & 预警               |
       |   ├─ notify       邮件/webhook 推送             |
       |   ├─ api (REST)   前端 & 第三方使用             |
       |   └─ admin        管理后台                      |
       +--------------------+----------------------------+
                            |
                            v
                +-----------+-----------+
                | SQLite (dev)          |
                | Postgres (prod, v0.2) |
                +-----------------------+
```

## 7. 关键数据模型 (草案)

- `court` (联邦/州法院清单，来自 CourtListener /courts/)
- `docket` (案件；对应 CourtListener docket)
- `party` (原被告 / 律师；docket 下多 party)
- `docket_entry` (文书流水；后期做 RAG 用)
- `china_signal` (中国主体识别命中记录，含规则/LLM 双通道置信度)
- `risk_score` (每个 docket 一条风险画像)
- `alert` (触发的预警事件)
- `user` / `watchlist` / `notification_channel`
- `law_firm` / `case_lead` (律所与线索认领)
- `service_defect_checklist` (送达瑕疵抗辩检查清单)

## 8. 主要用户流程

### 8.1 企业法务
1. 注册 → 添加关注列表 (自家公司英文名/拼音/关联公司)
2. 系统每 6h 扫描增量案件 → 命中即触发预警
3. 收到邮件 → 打开看板 → 查看案件详情、风险评分、答辩期倒计时
4. 点击"预约律师" → 进入律所对接页

### 8.2 律所
1. 律所入驻 (含专长: IP / 商事 / 反垄断 / 承认执行)
2. 律所工作台按辖区/案由订阅案件线索
3. 认领线索 → 与客户匹配 → 使用抗辩清单生成器出初稿

## 9. 里程碑

**Sprint 1 (本轮 MVP)：**
- 项目脚手架 (backend + frontend + docker-compose)
- CourtListener 拉取 + 增量入库
- 中国主体识别 (规则 + 拼音；LLM 留占位)
- 风险评分 v1
- 前端看板 + 关注列表 + 邮件预警
- 送达瑕疵抗辩清单模板
- 端到端 e2e 演示：一个真实的 SDNY Schedule A 案件从抓取→识别→预警的完整走通

**Sprint 2 (人工待办到位后)：**
- 接 LLM (Claude) 二次判定
- 接 GSXT / 天眼查
- 接 RECAP Fetch (PACER 深挖)
- 接飞书 / 企业微信
- 部署到云端 (Vercel/Fly.io + Supabase Postgres)

## 10. 参考项目 & 资料
- Free Law Project — CourtListener API v4：https://www.courtlistener.com/help/api/rest/v4/
- Juriscraper：https://github.com/freelawproject/juriscraper
- RECAP Archive：https://www.courtlistener.com/recap/
- Big Local News court-scraper (县级)：https://github.com/biglocalnews/court-scraper
- Eyecite (法律引证抽取)：https://github.com/freelawproject/eyecite
- Harris Sliwoski — Serving Process on Chinese Defendants
- Kirkland — Rockefeller v. SinoType 分析
- IADC — Representing Chinese Companies in US Litigation (Stieglitz & Gao)
- MDPI 2023 / Springer 2024 — 中文 NER + 拼音嵌入相关论文

## 11. 风险与假设
- 假设 CourtListener 免费额度足够 MVP (5 req/min 匿名，token 后更高)。
- 假设律所愿意付费认领高质量线索 (商业模式验证放到 v0.2)。
- 中国工商反查大多需付费 API，MVP 用 mock。
- 中英文法律术语翻译 (案由映射) 需人工校对首批 50~100 条，之后靠 LLM。

## 12. 成功标准 (MVP 交付)
1. 一键 `docker-compose up` 或 `npm/py 脚本` 起本地系统。
2. 后端能拉取 CourtListener 最近 7 天新立案 ≥ 500 条。
3. 至少能识别出 5 起真实的中国被告案件 (从 SDNY / EDVA / CDCA 中随便挑一天的 Schedule A 案件基本能命中)。
4. 前端看板可筛选、可点击进入详情、可加入关注列表。
5. 预警邮件能真实发出 (Sprint 1 用 SMTP mock 或 Mailtrap)。
6. 抗辩清单可导出 PDF/Markdown。
