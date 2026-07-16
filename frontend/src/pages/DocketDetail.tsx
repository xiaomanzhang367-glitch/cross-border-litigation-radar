import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { useState } from "react";
import { ArrowLeft, Download, ExternalLink, ScrollText, Scale, Sparkles, CheckCircle2, AlertCircle } from "lucide-react";
import { api } from "../lib/api";
import type { DocketDetail, LawFirmOut, ServiceDefectChecklist } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import { LineageCard } from "../components/LineageCard";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { daysUntil, formatDate } from "../lib/utils";

const SEVERITY: Record<
  string,
  { label: string; className: string }
> = {
  critical: { label: "关键抗辩点", className: "border-danger/40 bg-danger-soft/60" },
  warn: { label: "建议核查", className: "border-warn/40 bg-warn-soft/60" },
  info: { label: "参考信息", className: "border-ink-200 bg-ink-50" },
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

  if (isLoading || !data) return <div className="p-8 text-ink-500">加载中…</div>;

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

  const clUrl = data.absolute_url
    ? `https://www.courtlistener.com${data.absolute_url}`
    : null;

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-4">
      <Link
        to="/app"
        className="inline-flex items-center gap-1 text-sm text-ink-500 hover:text-ink-800 transition"
      >
        <ArrowLeft className="w-4 h-4" /> 返回案件看板
      </Link>

      {/* header card */}
      <Card padded={false}>
        <div className="p-6 border-b border-ink-100">
          <div className="flex items-center gap-2 flex-wrap mb-3">
            <TierBadge tier={data.risk_score?.tier ?? null} score={data.risk_score?.score} />
            <Badge soft tone="neutral" className="font-mono text-[10px]">
              {data.court?.citation_string ?? data.court?.courtlistener_id}
            </Badge>
            {data.china_signal?.is_china && (
              <Badge soft tone="danger" className="text-[10px]">
                CN 被告识别 · {(data.china_signal.confidence * 100).toFixed(0)}%
              </Badge>
            )}
            {clUrl && (
              <a
                href={clUrl}
                target="_blank"
                rel="noreferrer"
                className="ml-auto inline-flex items-center gap-1 text-xs text-ink-600 hover:text-ink-900"
              >
                CourtListener 原始 docket <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
          <h1 className="font-serif text-2xl font-semibold text-ink-900 leading-snug">
            {data.case_name}
          </h1>
          <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4">
            <Meta label="Docket" v={data.docket_number ?? "—"} mono />
            <Meta label="立案日期" v={formatDate(data.date_filed)} />
            <Meta label="案由" v={data.nature_of_suit ?? "—"} />
            <Meta label="主审法官" v={data.assigned_to_str ?? "—"} />
          </div>
        </div>
        {dl !== null && (
          <div
            className={`px-6 py-3 flex items-center gap-2 text-sm ${
              dl <= 7
                ? "bg-danger-soft text-danger"
                : dl <= 14
                ? "bg-warn-soft text-warn"
                : "bg-ink-50 text-ink-600"
            }`}
          >
            <Scale className="w-4 h-4" />
            答辩截止约{" "}
            <span className="font-semibold">
              {formatDate(data.risk_score?.answer_deadline ?? null)}
            </span>
            <span className="opacity-70">· 剩 {dl} 天</span>
            {dl <= 7 && (
              <span className="ml-auto text-[11px] uppercase tracking-widest">
                URGENT
              </span>
            )}
          </div>
        )}
      </Card>

      <div className="grid md:grid-cols-2 gap-4">
        {/* parties + USCC */}
        <Card>
          <h2 className="font-serif text-base font-semibold text-ink-900 mb-3">
            当事人 · {data.parties.length}
          </h2>
          <ul className="space-y-3 text-sm">
            {data.parties.map((p) => (
              <li key={p.id}>
                <div className="flex items-center gap-2">
                  <Badge
                    tone={p.party_type?.startsWith("defendant") ? "danger" : "neutral"}
                    soft
                    className="text-[10px] uppercase"
                  >
                    {p.party_type ?? "party"}
                  </Badge>
                  <span className="text-ink-800">{p.name}</span>
                </div>
                {p.uscc_record && (
                  <div className="ml-6 mt-1 text-xs">
                    {p.uscc_record.matched ? (
                      <div className="text-ok flex items-start gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                        <div className="text-ink-700">
                          <span className="text-ok font-medium">工商反查命中</span>
                          <span className="text-ink-400"> · {p.uscc_record.provider}</span>
                          <div className="mt-0.5">
                            {p.uscc_record.name_cn && (
                              <span className="font-medium text-ink-900">
                                {p.uscc_record.name_cn}
                              </span>
                            )}
                            {p.uscc_record.uscc && (
                              <div className="text-ink-500 font-mono text-[11px] mt-0.5">
                                USCC {p.uscc_record.uscc}
                              </div>
                            )}
                            {(p.uscc_record.province || p.uscc_record.city) && (
                              <div className="text-ink-500 text-[11px]">
                                {[p.uscc_record.province, p.uscc_record.city].filter(Boolean).join(" · ")}
                                {p.uscc_record.company_type && ` · ${p.uscc_record.company_type}`}
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    ) : (
                      p.uscc_record.manual_verify_url && (
                        <a
                          href={p.uscc_record.manual_verify_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-ink-500 hover:text-ink-800"
                        >
                          <AlertCircle className="w-3.5 h-3.5" />
                          未反查到 · 手动到 GSXT 核验
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      )
                    )}
                  </div>
                )}
              </li>
            ))}
          </ul>
        </Card>

        {/* risk */}
        <Card>
          <h2 className="font-serif text-base font-semibold text-ink-900 mb-3 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-gold-400" /> 风险画像
          </h2>
          {data.china_signal && (
            <div className="mb-4 pb-3 border-b border-ink-100">
              <div className="text-xs text-ink-500 mb-1">中国被告识别</div>
              <div className="text-sm">
                {data.china_signal.is_china ? (
                  <span className="text-danger font-medium">
                    YES · 置信度 {(data.china_signal.confidence * 100).toFixed(0)}%
                  </span>
                ) : (
                  <span className="text-ink-500">NO</span>
                )}
              </div>
              {data.china_signal.matched_parties?.slice(0, 3).map((mp, i) => (
                <div key={i} className="text-xs text-ink-500 mt-1">
                  · {mp.name} — {mp.reasons.slice(0, 2).join("; ")}
                </div>
              ))}
            </div>
          )}
          {data.risk_score?.factors && (
            <div>
              <div className="text-xs text-ink-500 mb-1">评分因子</div>
              <ul className="text-xs space-y-1">
                {data.risk_score.factors.map((f, i) => (
                  <li key={i} className="flex justify-between">
                    <span className="text-ink-700">{f.label}</span>
                    <span className="text-ink-400 font-mono">+{f.weight.toFixed(1)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      </div>

      {/* lineage */}
      <LineageCard docketId={data.id} />

      {/* checklist */}
      <Card>
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-serif text-base font-semibold text-ink-900 flex items-center gap-2">
            <ScrollText className="w-4 h-4" /> 送达瑕疵抗辩清单 (Hague)
          </h2>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="secondary"
              data-testid="btn-toggle-checklist"
              onClick={() => setShowChecklist((v) => !v)}
            >
              {showChecklist ? "隐藏" : "生成清单"}
            </Button>
            {showChecklist && checklist && (
              <Button size="sm" data-testid="btn-download-md" onClick={downloadChecklist}>
                <Download className="w-3.5 h-3.5" /> 下载 .md
              </Button>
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
                  className={`p-3 border rounded-md ${SEVERITY[i.severity]?.className ?? "border-ink-200"}`}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] uppercase tracking-widest text-ink-700 opacity-70">
                      {SEVERITY[i.severity]?.label ?? i.severity}
                    </span>
                  </div>
                  <div className="text-sm font-medium text-ink-900">{i.title}</div>
                  <div className="text-xs mt-1 text-ink-700 leading-relaxed">
                    {i.description}
                  </div>
                </li>
              ))}
          </ul>
        ) : (
          <div className="text-xs text-ink-400">
            点击"生成清单"查看基于本案情形的抗辩要点（Hague / 中央机关 / 翻译 / 缺席风险等）。
          </div>
        )}
      </Card>

      {data.china_signal?.is_china && (
        <Card>
          <h2 className="font-serif text-base font-semibold text-ink-900 mb-3">
            预约合作律所
          </h2>
          <div className="grid md:grid-cols-2 gap-3">
            {(firms ?? []).map((f) => (
              <div
                key={f.id}
                className="border border-ink-100 rounded-lg p-3 flex items-start justify-between gap-2 hover:border-ink-300 transition"
              >
                <div className="min-w-0">
                  <div className="text-sm font-medium text-ink-900">{f.name}</div>
                  <div className="text-xs text-ink-500 mt-0.5">
                    {f.region} · {(f.specialties ?? []).join(" / ")}
                  </div>
                </div>
                <Button
                  size="sm"
                  variant={claim.isSuccess && claim.variables === f.id ? "gold" : "secondary"}
                  data-testid={`claim-btn-${f.id}`}
                  onClick={() => claim.mutate(f.id)}
                  disabled={claim.isPending}
                >
                  {claim.isSuccess && claim.variables === f.id ? "已发送" : "请该所应诉"}
                </Button>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

function Meta({ label, v, mono }: { label: string; v: string; mono?: boolean }) {
  return (
    <div>
      <div className="text-[11px] text-ink-500 uppercase tracking-widest">{label}</div>
      <div className={`mt-1 text-sm text-ink-900 ${mono ? "font-mono" : ""}`}>{v}</div>
    </div>
  );
}
