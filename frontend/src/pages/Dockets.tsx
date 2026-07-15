import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useState } from "react";
import { AlertTriangle, Clock, Flag, HelpCircle, Landmark } from "lucide-react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip as ReTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import type { DocketListResponse } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import Tour from "../components/Tour";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Input } from "../components/ui/Input";
import { Tooltip } from "../components/ui/Tooltip";
import { daysUntil, formatDate } from "../lib/utils";

const TIER_OPTIONS = ["ALL", "CRITICAL", "HIGH", "MID", "LOW"] as const;
type TierOpt = (typeof TIER_OPTIONS)[number];

interface Stats {
  total: number;
  china: number;
  critical: number;
  high: number;
  filed_today: number;
  avg_days_to_answer: number | null;
  tiers: { tier: string; count: number }[];
  nature_of_suit: { label: string; count: number }[];
}

const TIER_COLOR: Record<string, string> = {
  CRITICAL: "#b91c1c",
  HIGH: "#b45309",
  MID: "#c99a29",
  LOW: "#047857",
};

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

  const { data: stats } = useQuery<Stats>({
    queryKey: ["dockets-stats"],
    queryFn: async () => (await api.get<Stats>("/api/dockets/stats")).data,
  });

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <Tour />

      <header className="mb-8">
        <div className="flex items-center gap-2">
          <h1 className="font-serif text-3xl font-semibold text-ink-900">案件看板</h1>
          <Tooltip text={"红色 CRITICAL 是高危 + 最紧迫的，优先处理。\n· 点任一卡片进入详情 + 抗辩清单\n· 顶部筛选器组合使用效果最好"}>
            <HelpCircle className="w-4 h-4 text-ink-400 hover:text-ink-600" />
          </Tooltip>
        </div>
        <p className="text-sm text-ink-500 mt-1">
          美国联邦及州法院新立案 · AI 识别中国被告 · 实时风险分级
        </p>
      </header>

      {/* KPI cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <KpiCard
          icon={<Landmark className="w-4 h-4 text-ink-600" />}
          label="监控案件总数"
          value={stats?.total ?? "—"}
          hint="所有已入库 dockets"
        />
        <KpiCard
          icon={<Flag className="w-4 h-4 text-danger" />}
          label="中国被告案件"
          value={stats?.china ?? "—"}
          hint={stats ? `占 ${((stats.china / Math.max(stats.total, 1)) * 100).toFixed(0)}%` : ""}
          accent="danger"
        />
        <KpiCard
          icon={<AlertTriangle className="w-4 h-4 text-warn" />}
          label="CRITICAL + HIGH"
          value={stats ? stats.critical + stats.high : "—"}
          hint={stats ? `CRITICAL ${stats.critical} · HIGH ${stats.high}` : ""}
          accent="warn"
        />
        <KpiCard
          icon={<Clock className="w-4 h-4 text-ink-600" />}
          label="平均答辩剩余天数"
          value={stats?.avg_days_to_answer ?? "—"}
          hint="FRCP Rule 12(a) 21 天基线"
        />
      </div>

      {/* Charts */}
      <div className="grid md:grid-cols-3 gap-4 mb-6">
        <Card>
          <div className="flex items-center gap-2 mb-3">
            <h3 className="font-serif text-base font-semibold text-ink-900">风险等级分布</h3>
            <Tooltip text="按风险打分结果分档。">
              <HelpCircle className="w-3.5 h-3.5 text-ink-400" />
            </Tooltip>
          </div>
          <div className="h-40">
            {stats && stats.tiers.length > 0 && (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.tiers}
                    dataKey="count"
                    nameKey="tier"
                    innerRadius={40}
                    outerRadius={65}
                    paddingAngle={2}
                  >
                    {stats.tiers.map((t) => (
                      <Cell key={t.tier} fill={TIER_COLOR[t.tier] ?? "#7089b6"} />
                    ))}
                  </Pie>
                  <ReTooltip
                    contentStyle={{
                      background: "#0f1c34",
                      border: "1px solid #182848",
                      borderRadius: 6,
                      fontSize: 12,
                      color: "#e7ecf5",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          <div className="flex flex-wrap gap-2 justify-center text-xs">
            {stats?.tiers.map((t) => (
              <span key={t.tier} className="flex items-center gap-1 text-ink-600">
                <span className="w-2 h-2 rounded-full" style={{ background: TIER_COLOR[t.tier] }} />
                {t.tier} · {t.count}
              </span>
            ))}
          </div>
        </Card>

        <Card className="md:col-span-2">
          <h3 className="font-serif text-base font-semibold text-ink-900 mb-3">案由 Top 6</h3>
          <div className="h-40">
            {stats && stats.nature_of_suit.length > 0 && (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.nature_of_suit} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
                  <XAxis
                    dataKey="label"
                    tick={{ fontSize: 10, fill: "#4a648e" }}
                    interval={0}
                    tickFormatter={(v) => v.slice(0, 14)}
                  />
                  <YAxis tick={{ fontSize: 10, fill: "#4a648e" }} allowDecimals={false} />
                  <ReTooltip
                    contentStyle={{
                      background: "#0f1c34",
                      border: "1px solid #182848",
                      borderRadius: 6,
                      fontSize: 12,
                      color: "#e7ecf5",
                    }}
                  />
                  <Bar dataKey="count" fill="#334c74" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>
      </div>

      {/* Filters */}
      <Card className="mb-4 flex flex-wrap items-center gap-3" padded>
        <div className="flex items-center gap-1.5">
          <span className="text-xs text-ink-500 inline-flex items-center gap-1">
            风险等级
            <Tooltip text={"6 因子加权评分：\n· 案由类别 (25)\n· 中国被告置信度 (至多 30)\n· Schedule A (15)\n· 高活跃法院 (10)\n· 被告数 (至多 10)\n· 答辩期紧迫 (至多 10)\n阈值 81+ CRITICAL / 56-80 HIGH / 31-55 MID / <31 LOW"}>
              <HelpCircle className="w-3 h-3 text-ink-400" />
            </Tooltip>
          </span>
          {TIER_OPTIONS.map((t) => (
            <button
              key={t}
              data-testid={`filter-tier-${t}`}
              onClick={() => setTier(t)}
              className={`px-2.5 py-1 text-xs rounded-md border transition ${
                tier === t
                  ? "bg-ink-800 text-white border-ink-800"
                  : "bg-white text-ink-600 border-ink-200 hover:border-ink-400"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-1.5 text-xs text-ink-600 cursor-pointer">
          <input
            data-testid="filter-china-only"
            type="checkbox"
            checked={chinaOnly}
            onChange={(e) => setChinaOnly(e.target.checked)}
            className="accent-ink-800"
          />
          仅中国被告
        </label>
        <Input
          data-testid="filter-q"
          type="text"
          placeholder="搜索案件名…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="ml-auto w-64"
        />
      </Card>

      {isLoading && <div className="text-ink-500 text-sm">加载中…</div>}
      {error && <div className="text-danger text-sm">加载失败：{String(error)}</div>}

      <div className="space-y-3" data-testid="dockets-list">
        {(data?.items ?? []).map((d) => {
          const dl = daysUntil(d.risk_score?.answer_deadline ?? null);
          return (
            <Link
              key={d.id}
              to={`/app/dockets/${d.id}`}
              data-testid={`docket-row-${d.id}`}
            >
              <Card hover className="block">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 mb-2 flex-wrap">
                      <TierBadge tier={d.risk_score?.tier ?? null} score={d.risk_score?.score} />
                      <Badge soft tone="neutral" className="font-mono text-[10px]">
                        {d.court?.citation_string ?? d.court?.courtlistener_id ?? "—"}
                      </Badge>
                      {d.china_signal?.is_china && (
                        <Badge soft tone="danger" className="text-[10px]">
                          CN · {(d.china_signal.confidence * 100).toFixed(0)}%
                        </Badge>
                      )}
                    </div>
                    <h3 className="font-serif text-base font-medium text-ink-900 line-clamp-1">
                      {d.case_name}
                    </h3>
                    <div className="mt-1 text-xs text-ink-500 space-x-3">
                      <span className="font-mono">{d.docket_number ?? "—"}</span>
                      <span>立案 {formatDate(d.date_filed)}</span>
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
                            : "text-ink-500"
                        }
                      >
                        答辩剩 {dl} 天
                      </div>
                    )}
                  </div>
                </div>
              </Card>
            </Link>
          );
        })}
        {data && data.items.length === 0 && (
          <Card className="text-center text-sm text-ink-400">
            当前筛选条件下无匹配案件。
          </Card>
        )}
      </div>
    </div>
  );
}

function KpiCard({
  icon,
  label,
  value,
  hint,
  accent,
}: {
  icon: React.ReactNode;
  label: string;
  value: number | string;
  hint?: string;
  accent?: "danger" | "warn";
}) {
  const accentClass =
    accent === "danger"
      ? "text-danger"
      : accent === "warn"
      ? "text-warn"
      : "text-ink-900";
  return (
    <Card>
      <div className="flex items-center gap-2 mb-1">
        {icon}
        <span className="text-xs text-ink-500">{label}</span>
      </div>
      <div className={`font-serif text-3xl font-semibold ${accentClass}`}>{value}</div>
      {hint && <div className="text-[11px] text-ink-400 mt-1">{hint}</div>}
    </Card>
  );
}
