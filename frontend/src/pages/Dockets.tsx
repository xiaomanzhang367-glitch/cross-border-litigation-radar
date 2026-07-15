import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useState } from "react";
import { api } from "../lib/api";
import type { DocketListResponse } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import { daysUntil, formatDate } from "../lib/utils";

const TIER_OPTIONS = ["ALL", "CRITICAL", "HIGH", "MID", "LOW"] as const;
type TierOpt = (typeof TIER_OPTIONS)[number];

export default function Dockets() {
  const [tier, setTier] = useState<TierOpt>("ALL");
  const [chinaOnly, setChinaOnly] = useState(true);
  const [q, setQ] = useState("");

  const { data, isLoading, error } = useQuery<DocketListResponse>({
    queryKey: ["dockets", tier, chinaOnly, q],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (tier !== "ALL") params.set("tier", tier);
      if (chinaOnly) params.set("china_only", "true");
      if (q) params.set("q", q);
      const r = await api.get<DocketListResponse>(`/api/dockets?${params.toString()}`);
      return r.data;
    },
  });

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="flex items-baseline justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">案件看板</h1>
          <p className="text-sm text-slate-500 mt-1">
            美国联邦及州法院新立案 · AI 识别中国被告 · 实时风险分级
          </p>
        </div>
        <div className="text-sm text-slate-500">
          共 <span className="font-semibold text-slate-800">{data?.total ?? "—"}</span> 条案件
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg border border-slate-200 p-4 mb-4 flex flex-wrap gap-3 items-center">
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500">风险等级：</span>
          {TIER_OPTIONS.map((t) => (
            <button
              key={t}
              data-testid={`filter-tier-${t}`}
              onClick={() => setTier(t)}
              className={`px-2.5 py-1 text-xs rounded-md border ${
                tier === t
                  ? "bg-brand-600 text-white border-brand-600"
                  : "bg-white text-slate-600 border-slate-200 hover:border-slate-300"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-1.5 text-xs text-slate-600 cursor-pointer">
          <input
            data-testid="filter-china-only"
            type="checkbox"
            checked={chinaOnly}
            onChange={(e) => setChinaOnly(e.target.checked)}
            className="accent-brand-600"
          />
          仅显示中国被告
        </label>
        <input
          data-testid="filter-q"
          type="text"
          placeholder="搜索案件名…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="ml-auto px-3 py-1.5 text-sm border border-slate-200 rounded-md outline-none focus:ring-2 focus:ring-brand-500 w-64"
        />
      </div>

      {isLoading && <div className="text-slate-500 text-sm">加载中…</div>}
      {error && <div className="text-danger text-sm">加载失败：{String(error)}</div>}

      <div className="space-y-3" data-testid="dockets-list">
        {(data?.items ?? []).map((d) => {
          const dl = daysUntil(d.risk_score?.answer_deadline ?? null);
          return (
            <Link
              key={d.id}
              to={`/dockets/${d.id}`}
              data-testid={`docket-row-${d.id}`}
              className="block bg-white rounded-lg border border-slate-200 p-4 hover:shadow-sm hover:border-brand-300"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <TierBadge tier={d.risk_score?.tier ?? null} score={d.risk_score?.score} />
                    <span className="text-xs text-slate-500">
                      {d.court?.citation_string ?? d.court?.courtlistener_id ?? "—"}
                    </span>
                    {d.china_signal?.is_china && (
                      <span className="text-[10px] px-1.5 py-0.5 bg-red-50 text-red-600 border border-red-200 rounded">
                        CN defendant · {(d.china_signal.confidence * 100).toFixed(0)}%
                      </span>
                    )}
                  </div>
                  <h3 className="text-sm font-medium text-slate-900 truncate">
                    {d.case_name}
                  </h3>
                  <div className="mt-1 text-xs text-slate-500 space-x-3">
                    <span>Docket: {d.docket_number ?? "—"}</span>
                    <span>立案: {formatDate(d.date_filed)}</span>
                    <span>{d.nature_of_suit ?? "—"}</span>
                    <span>{d.defendant_count} 被告</span>
                  </div>
                </div>
                <div className="text-right text-xs">
                  {dl !== null && (
                    <div
                      className={
                        dl <= 7
                          ? "text-danger font-medium"
                          : dl <= 14
                          ? "text-warn"
                          : "text-slate-500"
                      }
                    >
                      答辩剩 {dl} 天
                    </div>
                  )}
                </div>
              </div>
            </Link>
          );
        })}
        {data && data.items.length === 0 && (
          <div className="text-center py-12 text-sm text-slate-400">
            当前筛选条件下无匹配案件。
          </div>
        )}
      </div>
    </div>
  );
}
