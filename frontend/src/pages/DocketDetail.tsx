import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { useState } from "react";
import { api } from "../lib/api";
import type { DocketDetail, LawFirmOut, ServiceDefectChecklist } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import { daysUntil, formatDate } from "../lib/utils";
import { ArrowLeft, Download, ScrollText } from "lucide-react";

const SEVERITY_STYLE: Record<string, string> = {
  critical: "border-red-300 bg-red-50 text-red-800",
  warn: "border-amber-300 bg-amber-50 text-amber-800",
  info: "border-sky-300 bg-sky-50 text-sky-800",
};

export default function DocketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [showChecklist, setShowChecklist] = useState(false);

  const { data, isLoading } = useQuery<DocketDetail>({
    queryKey: ["docket", id],
    queryFn: async () => (await api.get<DocketDetail>(`/api/dockets/${id}`)).data,
    enabled: !!id,
  });

  const { data: checklist } = useQuery<ServiceDefectChecklist>({
    queryKey: ["checklist", id],
    queryFn: async () =>
      (await api.get<ServiceDefectChecklist>(`/api/dockets/${id}/service-defect-checklist`)).data,
    enabled: !!id && showChecklist,
  });

  const { data: firms } = useQuery<LawFirmOut[]>({
    queryKey: ["law-firms"],
    queryFn: async () => (await api.get<LawFirmOut[]>("/api/law-firms")).data,
  });

  const claim = useMutation({
    mutationFn: async (firmId: number) =>
      (await api.post(`/api/law-firms/${firmId}/claim/${id}`)).data,
  });

  if (isLoading || !data) return <div className="p-8 text-slate-500">加载中…</div>;

  const dl = daysUntil(data.risk_score?.answer_deadline ?? null);

  function downloadChecklist() {
    if (!checklist) return;
    const blob = new Blob([checklist.markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `service-defect-${id}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-4">
      <Link to="/app" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-brand-600">
        <ArrowLeft className="w-4 h-4" /> 返回案件看板
      </Link>

      <header className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="flex items-center gap-2 mb-2">
          <TierBadge tier={data.risk_score?.tier ?? null} score={data.risk_score?.score} />
          <span className="text-xs text-slate-500">
            {data.court?.full_name ?? data.court?.courtlistener_id}
          </span>
        </div>
        <h1 className="text-xl font-semibold text-slate-900">{data.case_name}</h1>
        <div className="mt-2 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs text-slate-500">
          <div>
            <div className="text-slate-400">Docket</div>
            <div className="text-slate-800 font-medium">{data.docket_number ?? "—"}</div>
          </div>
          <div>
            <div className="text-slate-400">立案日期</div>
            <div className="text-slate-800 font-medium">{formatDate(data.date_filed)}</div>
          </div>
          <div>
            <div className="text-slate-400">案由</div>
            <div className="text-slate-800 font-medium">{data.nature_of_suit ?? "—"}</div>
          </div>
          <div>
            <div className="text-slate-400">主审法官</div>
            <div className="text-slate-800 font-medium">{data.assigned_to_str ?? "—"}</div>
          </div>
        </div>
        {dl !== null && (
          <div
            className={`mt-4 text-sm ${
              dl <= 7 ? "text-danger" : dl <= 14 ? "text-warn" : "text-slate-500"
            }`}
          >
            答辩截止约 <b>{formatDate(data.risk_score?.answer_deadline ?? null)}</b> · 剩 {dl} 天
          </div>
        )}
      </header>

      <section className="grid md:grid-cols-2 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">当事人 ({data.parties.length})</h2>
          <ul className="space-y-2 text-sm">
            {data.parties.map((p) => (
              <li key={p.id} className="flex items-center gap-2">
                <span
                  className={`text-[10px] uppercase px-1.5 py-0.5 rounded ${
                    p.party_type?.startsWith("defendant")
                      ? "bg-red-50 text-red-600"
                      : "bg-slate-100 text-slate-500"
                  }`}
                >
                  {p.party_type ?? "party"}
                </span>
                <span className="text-slate-800">{p.name}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">风险画像</h2>
          {data.china_signal && (
            <div className="mb-4 pb-3 border-b border-slate-100">
              <div className="text-xs text-slate-500 mb-1">中国被告识别</div>
              <div className="text-sm">
                {data.china_signal.is_china ? (
                  <span className="text-red-600 font-medium">
                    YES · 置信度 {(data.china_signal.confidence * 100).toFixed(0)}%
                  </span>
                ) : (
                  <span className="text-slate-500">NO</span>
                )}
              </div>
              {data.china_signal.matched_parties?.map((mp, i) => (
                <div key={i} className="text-xs text-slate-500 mt-1">
                  · {mp.name} — {mp.reasons.slice(0, 2).join("; ")}
                </div>
              ))}
            </div>
          )}
          {data.risk_score?.factors && (
            <div>
              <div className="text-xs text-slate-500 mb-1">评分因子</div>
              <ul className="text-xs space-y-1">
                {data.risk_score.factors.map((f, i) => (
                  <li key={i} className="flex justify-between">
                    <span className="text-slate-700">{f.label}</span>
                    <span className="text-slate-400">+{f.weight.toFixed(1)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
            <ScrollText className="w-4 h-4" /> 送达瑕疵抗辩清单
          </h2>
          <div className="flex gap-2">
            <button
              data-testid="btn-toggle-checklist"
              onClick={() => setShowChecklist((v) => !v)}
              className="text-xs px-3 py-1.5 border border-slate-200 rounded-md text-slate-700 hover:bg-slate-50"
            >
              {showChecklist ? "隐藏" : "生成清单"}
            </button>
            {showChecklist && checklist && (
              <button
                data-testid="btn-download-md"
                onClick={downloadChecklist}
                className="text-xs px-3 py-1.5 bg-brand-600 hover:bg-brand-700 text-white rounded-md flex items-center gap-1"
              >
                <Download className="w-3.5 h-3.5" /> 下载 .md
              </button>
            )}
          </div>
        </div>
        {showChecklist && checklist ? (
          <ul className="space-y-2" data-testid="checklist-items">
            {checklist.items
              .filter((i) => i.applies)
              .map((i) => (
                <li
                  key={i.key}
                  className={`p-3 border rounded-md ${SEVERITY_STYLE[i.severity] ?? "border-slate-200"}`}
                >
                  <div className="text-sm font-medium">{i.title}</div>
                  <div className="text-xs mt-1 opacity-80">{i.description}</div>
                </li>
              ))}
          </ul>
        ) : (
          <div className="text-xs text-slate-400">
            点击"生成清单"查看基于本案情形的抗辩要点（Hague / 中央机关 / 翻译 / 缺席风险等）。
          </div>
        )}
      </section>

      {data.china_signal?.is_china && (
        <section className="bg-white rounded-xl border border-slate-200 p-6">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">预约合作律所</h2>
          <div className="grid md:grid-cols-2 gap-3">
            {(firms ?? []).map((f) => (
              <div
                key={f.id}
                className="border border-slate-200 rounded-lg p-3 flex items-start justify-between gap-2"
              >
                <div className="min-w-0">
                  <div className="text-sm font-medium text-slate-800">{f.name}</div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {f.region} · {(f.specialties ?? []).join(" / ")}
                  </div>
                </div>
                <button
                  data-testid={`claim-btn-${f.id}`}
                  onClick={() => claim.mutate(f.id)}
                  disabled={claim.isPending}
                  className="text-xs px-3 py-1.5 border border-brand-600 text-brand-700 hover:bg-brand-50 rounded-md whitespace-nowrap"
                >
                  {claim.isSuccess && claim.variables === f.id ? "已发送" : "请该所应诉"}
                </button>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
