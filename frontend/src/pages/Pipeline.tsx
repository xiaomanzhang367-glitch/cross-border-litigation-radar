import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Database,
  ExternalLink,
  Radio,
  RefreshCw,
  Terminal,
} from "lucide-react";
import { api, API_BASE } from "../lib/api";
import type { PipelineStatus, RunSummary } from "../lib/types";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";

const KIND_LABEL: Record<string, string> = {
  api: "REST API",
  scraper: "网页抓取",
  registry: "登记信息库",
};

const OPEN_SOURCE = [
  {
    name: "CourtListener / RECAP",
    author: "Free Law Project",
    url: "https://github.com/freelawproject/courtlistener",
    role: "PACER 联邦立案聚合",
  },
  {
    name: "Juriscraper",
    author: "Free Law Project",
    url: "https://github.com/freelawproject/juriscraper",
    role: "美国州法院判决抓取器",
  },
  {
    name: "SEC EDGAR",
    author: "美国证券交易委员会",
    url: "https://www.sec.gov/edgar",
    role: "中概股 / VIE 注册信息",
  },
  {
    name: "国家企业信用信息公示系统 (GSXT)",
    author: "国家市场监督管理总局",
    url: "https://www.gsxt.gov.cn/",
    role: "统一社会信用代码 / 工商登记",
  },
];

function fmtTime(iso: string | null | undefined) {
  if (!iso) return "—";
  const d = new Date(iso);
  const diff = Date.now() - d.getTime();
  if (diff < 60_000) return "刚刚";
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`;
  return d.toLocaleString("zh-CN", { hour12: false });
}

function TimelineBar({ runs }: { runs: RunSummary[] }) {
  if (!runs.length)
    return <div className="text-sm text-ink-500">尚无 24 小时内的 pipeline 记录。</div>;
  const now = Date.now();
  const start = now - 24 * 3600_000;
  return (
    <div className="mt-2 space-y-3">
      <div className="relative h-14 bg-ink-50 rounded-md overflow-hidden border border-ink-100">
        {runs.map((r) => {
          const t = new Date(r.started_at).getTime();
          const pct = Math.max(0, Math.min(100, ((t - start) / (24 * 3600_000)) * 100));
          const width =
            r.duration_seconds && r.duration_seconds > 60
              ? Math.min(4, (r.duration_seconds / 60) * 0.1) + 0.6
              : 0.6;
          const color =
            r.status === "success"
              ? "bg-ok"
              : r.status === "failed"
              ? "bg-danger"
              : "bg-gold-400";
          return (
            <div
              key={r.id}
              className={`absolute top-2 bottom-2 rounded-sm ${color} opacity-80 hover:opacity-100 transition`}
              style={{ left: `${pct}%`, width: `${width}%` }}
              title={`#${r.id} ${r.trigger} ${r.status} · ${fmtTime(
                r.started_at
              )}${r.duration_seconds ? ` · ${r.duration_seconds}s` : ""}`}
            />
          );
        })}
        <div className="absolute inset-x-0 bottom-0 flex justify-between text-[10px] text-ink-400 px-2 pointer-events-none">
          <span>24h 前</span>
          <span>12h</span>
          <span>现在</span>
        </div>
      </div>
    </div>
  );
}

function LiveLogPane() {
  const [lines, setLines] = useState<string[]>([]);
  const boxRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const es = new EventSource(`${API_BASE}/api/pipeline/logs?tail=40`);
    es.onmessage = (e) =>
      setLines((prev) => {
        const next = [...prev, e.data];
        return next.length > 200 ? next.slice(-200) : next;
      });
    es.addEventListener("info", () =>
      setLines((prev) => [...prev, "· 后端未配置日志文件, 无实时流.  设置 RADAR_LOG_FILE 后可用."])
    );
    es.onerror = () => es.close();
    return () => es.close();
  }, []);
  useEffect(() => {
    if (boxRef.current) boxRef.current.scrollTop = boxRef.current.scrollHeight;
  }, [lines]);
  return (
    <div className="bg-ink-950 rounded-md">
      <div className="flex items-center gap-2 px-3 py-2 border-b border-ink-800 text-xs text-ink-300">
        <Terminal className="w-3.5 h-3.5" />
        <span>抓取日志 · Server-Sent Events</span>
        <span className="ml-auto flex items-center gap-1 text-ok">
          <span className="w-1.5 h-1.5 bg-ok rounded-full animate-pulse" /> live
        </span>
      </div>
      <div
        ref={boxRef}
        className="font-mono text-[11px] leading-relaxed text-ink-100 p-3 max-h-72 overflow-y-auto whitespace-pre-wrap"
      >
        {lines.length === 0 ? (
          <div className="text-ink-500">连接中…</div>
        ) : (
          lines.map((l, i) => (
            <div key={i} className={l.includes("ERROR") || l.includes("Error") ? "text-danger" : ""}>
              {l}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default function Pipeline() {
  const statusQ = useQuery<PipelineStatus>({
    queryKey: ["pipeline-status"],
    queryFn: async () => (await api.get<PipelineStatus>("/api/pipeline/status")).data,
    refetchInterval: 10_000,
  });
  const runsQ = useQuery<{ total: number; runs: RunSummary[] }>({
    queryKey: ["pipeline-runs"],
    queryFn: async () =>
      (await api.get<{ total: number; runs: RunSummary[] }>("/api/pipeline/runs?hours=24&limit=100"))
        .data,
    refetchInterval: 10_000,
  });

  const status = statusQ.data;
  const runs = runsQ.data?.runs ?? [];
  const successRate = useMemo(() => {
    if (!runs.length) return null;
    return Math.round((runs.filter((r) => r.status === "success").length / runs.length) * 100);
  }, [runs]);

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      <header className="flex items-start justify-between">
        <div>
          <h1 className="font-serif text-3xl font-semibold text-ink-900">数据引擎面板</h1>
          <p className="text-sm text-ink-500 mt-1">
            实时展示 4 个数据源健康度、24 小时抓取时间线、开源项目致谢。
          </p>
        </div>
        <Button onClick={() => statusQ.refetch()} className="gap-1.5" variant="ghost">
          <RefreshCw className="w-4 h-4" />
          刷新
        </Button>
      </header>

      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {(status?.sources ?? []).map((s) => {
          const hasError = !!s.last_error;
          const isActive = s.is_live && !s.uses_samples;
          const tone: "ok" | "warn" | "danger" | "neutral" = hasError
            ? "danger"
            : s.uses_samples
            ? "warn"
            : isActive
            ? "ok"
            : "neutral";
          const Icon = s.kind === "api" ? Radio : s.kind === "scraper" ? Activity : Database;
          return (
            <Card key={s.source} className="relative">
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2 text-ink-500">
                  <Icon className="w-4 h-4" />
                  <span className="text-xs uppercase tracking-widest">
                    {KIND_LABEL[s.kind] || s.kind}
                  </span>
                </div>
                <Badge tone={tone} soft>
                  {hasError ? "错误" : s.uses_samples ? "样本" : isActive ? "在线" : "空闲"}
                </Badge>
              </div>
              <h3 className="font-serif text-base font-semibold text-ink-900 leading-snug">
                {s.display_name}
              </h3>
              <div className="mt-4 space-y-1.5 text-xs text-ink-600">
                <div className="flex justify-between">
                  <span className="text-ink-400">上次成功</span>
                  <span>{fmtTime(s.last_success_at)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-ink-400">本地记录</span>
                  <span className="font-medium text-ink-900">
                    {s.total_records.toLocaleString()}
                  </span>
                </div>
                {s.last_stats && Object.keys(s.last_stats).length > 0 && (
                  <div className="pt-2 border-t border-ink-100 text-[11px] text-ink-500 font-mono break-all">
                    {Object.entries(s.last_stats)
                      .filter(([, v]) => typeof v === "number" || typeof v === "string")
                      .slice(0, 4)
                      .map(([k, v]) => `${k}=${v}`)
                      .join("  ")}
                  </div>
                )}
                {hasError && (
                  <div className="pt-2 flex items-start gap-1.5 text-danger text-[11px]">
                    <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span className="line-clamp-3">{s.last_error}</span>
                  </div>
                )}
                {s.homepage && (
                  <a
                    href={s.homepage}
                    target="_blank"
                    rel="noreferrer"
                    className="pt-2 flex items-center gap-1 text-ink-500 hover:text-gold-600 text-[11px]"
                  >
                    数据源官网 <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>
            </Card>
          );
        })}
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>24 小时 pipeline 时间线</CardTitle>
                <CardDescription>
                  {runs.length} 次运行, 成功率{" "}
                  {successRate !== null ? `${successRate}%` : "—"}
                </CardDescription>
              </div>
              {status?.latest_run && (
                <div className="text-right text-xs text-ink-500">
                  <div>最近一次 · #{status.latest_run.id}</div>
                  <div className="text-ink-900 font-medium">
                    {status.latest_run.status === "success" ? (
                      <span className="flex items-center gap-1 justify-end">
                        <CheckCircle2 className="w-3.5 h-3.5 text-ok" />
                        {fmtTime(status.latest_run.finished_at)}
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 justify-end text-danger">
                        <AlertCircle className="w-3.5 h-3.5" />
                        {status.latest_run.status}
                      </span>
                    )}
                  </div>
                  {status.latest_run.duration_seconds && (
                    <div className="text-ink-400">
                      耗时 {status.latest_run.duration_seconds}s
                    </div>
                  )}
                </div>
              )}
            </div>
          </CardHeader>
          <TimelineBar runs={runs} />
          {runs.length > 0 && (
            <div className="mt-6">
              <div className="text-xs text-ink-500 mb-2">最近 8 次运行</div>
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left text-ink-400 border-b border-ink-100">
                    <th className="pb-1.5 font-medium">开始</th>
                    <th className="pb-1.5 font-medium">触发</th>
                    <th className="pb-1.5 font-medium">状态</th>
                    <th className="pb-1.5 font-medium text-right">耗时</th>
                    <th className="pb-1.5 font-medium text-right">案件 / 反查命中</th>
                  </tr>
                </thead>
                <tbody>
                  {runs.slice(0, 8).map((r) => {
                    const c = (r.counts as Record<string, Record<string, unknown>>) || {};
                    const fed = (c.ingest_federal as Record<string, unknown>) || {};
                    const enrich = (c.enrich as Record<string, unknown>) || {};
                    return (
                      <tr key={r.id} className="border-b border-ink-50 last:border-0">
                        <td className="py-2 text-ink-700">{fmtTime(r.started_at)}</td>
                        <td className="py-2 text-ink-500">{r.trigger}</td>
                        <td className="py-2">
                          <Badge
                            tone={
                              r.status === "success"
                                ? "ok"
                                : r.status === "failed"
                                ? "danger"
                                : "warn"
                            }
                            soft
                          >
                            {r.status}
                          </Badge>
                        </td>
                        <td className="py-2 text-right text-ink-600">
                          {r.duration_seconds ? `${r.duration_seconds}s` : "—"}
                        </td>
                        <td className="py-2 text-right text-ink-700">
                          {(fed.dockets as number) ?? 0} /{" "}
                          <span className="text-gold-600 font-medium">
                            {(enrich.uscc_hits as number) ?? 0}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>抓取日志</CardTitle>
            <CardDescription>后端 uvicorn 日志尾部, SSE 推送</CardDescription>
          </CardHeader>
          <LiveLogPane />
        </Card>
      </section>

      <section>
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-ink-600" />
              <CardTitle>开源与数据来源致谢</CardTitle>
            </div>
            <CardDescription>
              本平台不做闭源黑箱, 所有底层能力均基于以下开源工程 / 官方公开数据.
            </CardDescription>
          </CardHeader>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {OPEN_SOURCE.map((o) => (
              <a
                key={o.name}
                href={o.url}
                target="_blank"
                rel="noreferrer"
                className="border border-ink-100 rounded-lg p-4 hover:border-gold-300 hover:bg-gold-50/40 transition group"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="font-serif font-semibold text-ink-900 group-hover:text-gold-700">
                      {o.name}
                    </div>
                    <div className="text-xs text-ink-500 mt-0.5">{o.author}</div>
                  </div>
                  <ExternalLink className="w-4 h-4 text-ink-400 group-hover:text-gold-600" />
                </div>
                <div className="mt-3 text-xs text-ink-600">{o.role}</div>
              </a>
            ))}
          </div>
        </Card>
      </section>
    </div>
  );
}
