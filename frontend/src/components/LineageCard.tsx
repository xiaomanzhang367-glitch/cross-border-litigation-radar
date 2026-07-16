import { useQuery } from "@tanstack/react-query";
import { GitBranch, ExternalLink, Radio, Activity, Database, CheckCircle2, AlertCircle } from "lucide-react";
import { api } from "../lib/api";
import type { DocketLineage } from "../lib/types";
import { Card } from "./ui/Card";
import { Badge } from "./ui/Badge";

const SOURCE_META: Record<string, { icon: typeof Radio; tint: string; homepage: string }> = {
  courtlistener: {
    icon: Radio,
    tint: "text-blue-700",
    homepage: "https://www.courtlistener.com/api/rest/v4/",
  },
  juriscraper: {
    icon: Activity,
    tint: "text-emerald-700",
    homepage: "https://free.law/projects/juriscraper",
  },
  unknown: {
    icon: Database,
    tint: "text-ink-500",
    homepage: "",
  },
};

export function LineageCard({ docketId }: { docketId: number | string }) {
  const { data, isLoading, error } = useQuery<DocketLineage>({
    queryKey: ["lineage", docketId],
    queryFn: async () =>
      (await api.get<DocketLineage>(`/api/pipeline/lineage/${docketId}`)).data,
  });

  if (isLoading)
    return (
      <Card>
        <div className="text-sm text-ink-500">数据溯源加载中…</div>
      </Card>
    );
  if (error || !data) return null;

  const meta = SOURCE_META[data.source] ?? SOURCE_META.unknown;
  const Icon = meta.icon;
  const ingestedAt = new Date(data.ingested_at);

  return (
    <Card>
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-2">
          <GitBranch className="w-4 h-4 text-gold-600" />
          <h2 className="font-serif text-base font-semibold text-ink-900">
            数据溯源 · Provenance
          </h2>
        </div>
        <Badge tone="gold" soft className="text-[10px]">
          完全可追溯
        </Badge>
      </div>

      <ol className="relative border-l border-ink-200 ml-2 space-y-4">
        <li className="pl-4 relative">
          <div className="absolute -left-2 top-1 w-3 h-3 rounded-full bg-gold-300 border-2 border-white shadow" />
          <div className="flex items-center gap-2">
            <Icon className={`w-4 h-4 ${meta.tint}`} />
            <span className="font-medium text-sm text-ink-900">
              {data.source_display}
            </span>
            <Badge soft tone="neutral" className="text-[10px]">
              STEP 1 · 抓取
            </Badge>
          </div>
          <div className="mt-1 text-xs text-ink-500">
            {data.court_name && (
              <div>
                法院 · <span className="text-ink-700">{data.court_name}</span>
              </div>
            )}
            {data.docket_number && (
              <div className="font-mono text-[11px] mt-0.5">
                docket = {data.docket_number}
              </div>
            )}
            <div className="mt-0.5">
              入库时间 ·{" "}
              <span className="text-ink-700">
                {ingestedAt.toLocaleString("zh-CN", { hour12: false })}
              </span>
            </div>
            {data.absolute_url && (
              <a
                href={
                  data.source === "courtlistener"
                    ? `https://www.courtlistener.com${data.absolute_url}`
                    : data.absolute_url
                }
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 mt-1 text-ink-500 hover:text-gold-700"
              >
                原始文件 <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
        </li>

        <li className="pl-4 relative">
          <div className="absolute -left-2 top-1 w-3 h-3 rounded-full bg-gold-300 border-2 border-white shadow" />
          <div className="flex items-center gap-2">
            <span className="font-medium text-sm text-ink-900">中国被告识别</span>
            <Badge soft tone="neutral" className="text-[10px]">
              STEP 2 · 打标
            </Badge>
            {data.china_confidence !== null && (
              <span className="text-xs text-ink-500">
                置信度 {(data.china_confidence * 100).toFixed(0)}%
              </span>
            )}
          </div>
          {data.china_signal_reasons.length > 0 ? (
            <ul className="mt-1 text-xs text-ink-600 space-y-1">
              {data.china_signal_reasons.slice(0, 6).map((r, i) => (
                <li key={i} className="break-words">
                  <span className="text-ink-400">·</span> {r}
                </li>
              ))}
              {data.china_signal_reasons.length > 6 && (
                <li className="text-ink-400">
                  … 另 {data.china_signal_reasons.length - 6} 条
                </li>
              )}
            </ul>
          ) : (
            <div className="mt-1 text-xs text-ink-500">
              未触发中国被告规则 (地名 / 拼音密度 / SEC EDGAR / Schedule A 均未命中)
            </div>
          )}
        </li>

        <li className="pl-4 relative">
          <div className="absolute -left-2 top-1 w-3 h-3 rounded-full bg-gold-300 border-2 border-white shadow" />
          <div className="flex items-center gap-2">
            <span className="font-medium text-sm text-ink-900">工商反查</span>
            <Badge soft tone="neutral" className="text-[10px]">
              STEP 3 · 反查
            </Badge>
          </div>
          <ul className="mt-1 text-xs text-ink-600 space-y-1">
            {data.parties
              .filter((p) => p.is_matched_china)
              .map((p, i) => (
                <li key={i} className="flex items-start gap-1.5">
                  {p.uscc_matched ? (
                    <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 text-ok shrink-0" />
                  ) : (
                    <AlertCircle className="w-3.5 h-3.5 mt-0.5 text-warn shrink-0" />
                  )}
                  <div className="min-w-0">
                    <div className="text-ink-800">{p.name}</div>
                    <div className="text-[11px] text-ink-500">
                      {p.uscc_matched
                        ? `${p.uscc_provider} · USCC ${p.uscc ?? "—"}${
                            p.name_cn ? " · " + p.name_cn : ""
                          }${p.province ? " · " + p.province : ""}`
                        : `未命中 · 已生成 GSXT 手动核验链接`}
                      {!p.uscc_matched && p.manual_verify_url && (
                        <a
                          href={p.manual_verify_url}
                          target="_blank"
                          rel="noreferrer"
                          className="ml-1 inline-flex items-center gap-0.5 text-gold-700 hover:underline"
                        >
                          去 GSXT <ExternalLink className="w-2.5 h-2.5" />
                        </a>
                      )}
                    </div>
                  </div>
                </li>
              ))}
            {data.parties.filter((p) => p.is_matched_china).length === 0 && (
              <li className="text-ink-500">未识别到中国被告 · 跳过反查</li>
            )}
          </ul>
        </li>

        <li className="pl-4 relative">
          <div className="absolute -left-2 top-1 w-3 h-3 rounded-full bg-gold-400 border-2 border-white shadow" />
          <div className="flex items-center gap-2">
            <span className="font-medium text-sm text-ink-900">风险打分</span>
            <Badge soft tone="gold" className="text-[10px]">
              STEP 4 · 评级
            </Badge>
          </div>
          {data.risk_factors && data.risk_factors.length > 0 ? (
            <ul className="mt-1 text-xs space-y-1">
              {data.risk_factors.map((f, i) => (
                <li key={i} className="flex justify-between">
                  <span className="text-ink-700">{f.label}</span>
                  <span className="text-ink-400 font-mono">+{f.weight.toFixed(1)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <div className="mt-1 text-xs text-ink-500">未打分</div>
          )}
        </li>
      </ol>

      <div className="mt-5 pt-4 border-t border-ink-100 text-[11px] text-ink-500">
        本页所有信号均可追溯到上游开源数据源, 不作黑箱 AI 生成 · 详见{" "}
        <a
          href="/app/pipeline"
          className="text-gold-700 hover:underline inline-flex items-center gap-0.5"
        >
          数据引擎面板
        </a>
      </div>
    </Card>
  );
}
