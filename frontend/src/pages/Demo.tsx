import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../lib/api";
import type { DocketDetail, DocketListResponse, ServiceDefectChecklist } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import { formatDate, daysUntil } from "../lib/utils";
import { ArrowLeft, ArrowRight, HelpCircle, ExternalLink } from "lucide-react";

/**
 * Read-only Demo playground. Uses the same public /api/dockets endpoints as the
 * dashboard; no login required. Every field has a hover tooltip so a first-time
 * visitor understands what "CRITICAL 85.9" or "confidence 0.93" means without
 * ever reading a doc page.
 */
export default function Demo() {
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const { data, isLoading } = useQuery<DocketListResponse>({
    queryKey: ["demo-dockets"],
    queryFn: async () => (await api.get<DocketListResponse>("/api/dockets")).data,
  });

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <nav className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between border-b border-slate-800">
        <Link to="/" className="flex items-center gap-2 text-sm text-slate-400 hover:text-white">
          <ArrowLeft className="w-4 h-4" /> 回首页
        </Link>
        <div className="text-xs text-slate-400">
          Demo 沙盒 · 用真实 sample 案件演示 · 无需注册
        </div>
        <Link
          to="/login"
          className="text-sm px-4 py-1.5 bg-brand-600 hover:bg-brand-700 rounded-md"
        >
          创建你的账号 →
        </Link>
      </nav>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="mb-6">
          <h1 className="text-3xl font-bold">Demo 沙盒</h1>
          <p className="text-slate-400 mt-2 text-sm max-w-3xl">
            这里展示的是雷达系统对 5 起真实结构案件的分析结果。鼠标 hover
            <span className="mx-1 inline-flex items-center gap-1 text-brand-300">
              <HelpCircle className="w-3.5 h-3.5" /> 图标
            </span>
            可以看到每个字段背后的算法解释。点任意案件卡片查看抗辩清单。
          </p>
        </div>

        {isLoading && <div className="text-slate-500">加载中…</div>}

        <div className="grid lg:grid-cols-2 gap-4">
          {(data?.items ?? []).map((d) => {
            const dl = daysUntil(d.risk_score?.answer_deadline ?? null);
            return (
              <motion.button
                key={d.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                onClick={() => setSelectedId(d.id)}
                className="text-left bg-slate-900/60 border border-slate-800 hover:border-brand-500/60 rounded-xl p-5 transition"
              >
                <div className="flex items-center gap-2 mb-3">
                  <TierBadge tier={d.risk_score?.tier ?? null} score={d.risk_score?.score} />
                  <Tooltip text="风险等级由 6 个因子加权得出：案由/中国被告置信度/Schedule A 特征/法院活跃度/被告数/答辩期紧迫。81+ CRITICAL，56-80 HIGH，31-55 MID，<31 LOW。">
                    <HelpCircle className="w-3.5 h-3.5 text-slate-500" />
                  </Tooltip>
                  <span className="text-xs text-slate-400 ml-1">
                    {d.court?.citation_string ?? d.court?.courtlistener_id}
                  </span>
                  {d.china_signal?.is_china && (
                    <div className="ml-auto flex items-center gap-1">
                      <span className="text-[10px] px-1.5 py-0.5 bg-red-500/20 text-red-300 border border-red-500/40 rounded">
                        CN · {(d.china_signal.confidence * 100).toFixed(0)}%
                      </span>
                      <Tooltip text={"AI 判定中国被告的置信度。信号：\n1. 中国地名词典命中（Shenzhen/Guangzhou 等）\n2. 中式公司后缀（Co Ltd/Trading）\n3. 拼音音节密度\n4. Schedule A 案件强关联"}>
                        <HelpCircle className="w-3 h-3 text-slate-500" />
                      </Tooltip>
                    </div>
                  )}
                </div>
                <h3 className="text-sm font-medium text-slate-100 mb-2 line-clamp-2">
                  {d.case_name}
                </h3>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span>{d.docket_number ?? "—"}</span>
                  <span>·</span>
                  <span>{formatDate(d.date_filed)}</span>
                  <span>·</span>
                  <span>{d.nature_of_suit ?? "—"}</span>
                  <span>·</span>
                  <span>{d.defendant_count} 被告</span>
                </div>
                {dl !== null && (
                  <div className="mt-3 pt-3 border-t border-slate-800 flex items-center gap-2">
                    <span className={`text-xs ${dl <= 7 ? "text-red-400" : dl <= 14 ? "text-amber-400" : "text-slate-400"}`}>
                      答辩窗口剩 {dl} 天
                    </span>
                    <Tooltip text="按 FRCP Rule 12(a) 21 天答辩期估算的截止日。若送达存在瑕疵，抗辩窗口可延长；见抗辩清单。">
                      <HelpCircle className="w-3 h-3 text-slate-500" />
                    </Tooltip>
                  </div>
                )}
              </motion.button>
            );
          })}
        </div>

        {/* 卖点行 - 下方紧跟对比说明 */}
        <div className="mt-12 grid md:grid-cols-3 gap-4 text-xs">
          <InfoCard title="为什么标红？">
            上面 2 起 CRITICAL 案件都是{" "}
            <span className="text-brand-300">Schedule A 打假案</span> — 原告是知名 IP
            持有人，一次性打包告 100+ 个中国跨境电商卖家。这种案件默认判决率高，是我们优先预警的类型。
          </InfoCard>
          <InfoCard title="Broadcom 为什么 MID？">
            Broadcom 是美国公司，中国被告置信度为 0，风险分只有 41 分。这条负样本证明我们的 CN 识别不会误报。
          </InfoCard>
          <InfoCard title="数据从哪来？">
            所有案件均来自{" "}
            <a
              href="https://www.courtlistener.com/"
              target="_blank"
              rel="noreferrer"
              className="text-brand-300 underline inline-flex items-center gap-0.5"
            >
              CourtListener <ExternalLink className="w-3 h-3" />
            </a>{" "}
            + 各州法院官网。开源、免费、可复现。
          </InfoCard>
        </div>

        <div className="mt-12 text-center">
          <Link
            to="/register"
            className="inline-flex items-center gap-2 px-6 py-3 bg-brand-600 hover:bg-brand-700 rounded-md font-medium"
          >
            创建账号 · 监控你的公司 <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Detail drawer */}
      <AnimatePresence>
        {selectedId && (
          <DetailDrawer id={selectedId} onClose={() => setSelectedId(null)} />
        )}
      </AnimatePresence>
    </div>
  );
}

function Tooltip({ text, children }: { text: string; children: React.ReactNode }) {
  const [show, setShow] = useState(false);
  return (
    <span
      className="relative inline-flex"
      onMouseEnter={() => setShow(true)}
      onMouseLeave={() => setShow(false)}
    >
      {children}
      {show && (
        <span className="absolute bottom-full mb-1 left-1/2 -translate-x-1/2 z-50 whitespace-pre-line text-[11px] leading-snug bg-slate-800 text-slate-100 border border-slate-700 rounded-md px-2.5 py-1.5 w-64 shadow-xl">
          {text}
        </span>
      )}
    </span>
  );
}

function InfoCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
      <div className="text-slate-100 font-medium mb-1">{title}</div>
      <div className="text-slate-400 leading-relaxed">{children}</div>
    </div>
  );
}

function DetailDrawer({ id, onClose }: { id: number; onClose: () => void }) {
  const { data: d } = useQuery<DocketDetail>({
    queryKey: ["demo-docket", id],
    queryFn: async () => (await api.get<DocketDetail>(`/api/dockets/${id}`)).data,
  });
  const { data: cl } = useQuery<ServiceDefectChecklist>({
    queryKey: ["demo-checklist", id],
    queryFn: async () =>
      (await api.get<ServiceDefectChecklist>(`/api/dockets/${id}/service-defect-checklist`)).data,
  });

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onClose}
      className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-stretch justify-end"
    >
      <motion.div
        initial={{ x: "100%" }}
        animate={{ x: 0 }}
        exit={{ x: "100%" }}
        transition={{ type: "tween", duration: 0.25 }}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-2xl bg-slate-900 border-l border-slate-800 overflow-y-auto p-8"
      >
        {!d ? (
          <div className="text-slate-500">加载中…</div>
        ) : (
          <>
            <div className="flex items-center gap-2 mb-3">
              <TierBadge tier={d.risk_score?.tier ?? null} score={d.risk_score?.score} />
              <span className="text-xs text-slate-400">{d.court?.full_name}</span>
              <button onClick={onClose} className="ml-auto text-slate-400 hover:text-white text-2xl leading-none">
                ×
              </button>
            </div>
            <h2 className="text-xl font-semibold mb-4">{d.case_name}</h2>
            <div className="grid grid-cols-2 gap-4 text-xs text-slate-400 mb-6">
              <Field label="Docket" v={d.docket_number ?? "—"} />
              <Field label="立案日期" v={formatDate(d.date_filed)} />
              <Field label="案由" v={d.nature_of_suit ?? "—"} />
              <Field label="主审法官" v={d.assigned_to_str ?? "—"} />
            </div>

            <h3 className="text-sm font-semibold text-slate-200 mb-2">当事人 · {d.parties.length}</h3>
            <div className="space-y-1 text-xs mb-6">
              {d.parties.map((p) => (
                <div key={p.id} className="flex gap-2">
                  <span
                    className={`text-[10px] uppercase px-1.5 py-0.5 rounded ${
                      p.party_type?.startsWith("defendant")
                        ? "bg-red-500/20 text-red-300"
                        : "bg-slate-700 text-slate-300"
                    }`}
                  >
                    {p.party_type ?? "party"}
                  </span>
                  <span>{p.name}</span>
                </div>
              ))}
            </div>

            {d.china_signal && d.china_signal.is_china && (
              <div className="bg-red-500/5 border border-red-500/30 rounded-lg p-4 mb-6">
                <div className="text-sm font-medium text-red-300 mb-2">
                  AI 判定 · CN 被告置信度 {(d.china_signal.confidence * 100).toFixed(0)}%
                </div>
                <ul className="text-xs text-slate-400 space-y-1">
                  {d.china_signal.matched_parties?.map((mp, i) => (
                    <li key={i}>
                      · <span className="text-slate-200">{mp.name}</span> — {mp.reasons.slice(0, 2).join("; ")}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {d.risk_score?.factors && (
              <div className="bg-slate-800/40 rounded-lg p-4 mb-6">
                <div className="text-sm font-medium text-slate-200 mb-2">评分因子</div>
                <ul className="text-xs space-y-1">
                  {d.risk_score.factors.map((f, i) => (
                    <li key={i} className="flex justify-between text-slate-400">
                      <span>{f.label}</span>
                      <span className="text-brand-300">+{f.weight.toFixed(1)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {cl && (
              <div>
                <h3 className="text-sm font-semibold text-slate-200 mb-2">
                  Hague 送达瑕疵抗辩清单 · {cl.items.filter((i) => i.applies).length} 项
                </h3>
                <div className="space-y-2">
                  {cl.items
                    .filter((i) => i.applies)
                    .map((i) => (
                      <div key={i.key} className="border border-slate-700 rounded p-3 text-xs">
                        <div className="font-medium text-slate-100 mb-1">{i.title}</div>
                        <div className="text-slate-400 leading-relaxed">{i.description}</div>
                      </div>
                    ))}
                </div>
              </div>
            )}
          </>
        )}
      </motion.div>
    </motion.div>
  );
}

function Field({ label, v }: { label: string; v: string }) {
  return (
    <div>
      <div className="text-slate-500">{label}</div>
      <div className="text-slate-200 mt-0.5">{v}</div>
    </div>
  );
}
