import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import type { AlertOut } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import { formatDate } from "../lib/utils";

export default function AlertsPage() {
  const qc = useQueryClient();
  const { data } = useQuery<AlertOut[]>({
    queryKey: ["alerts"],
    queryFn: async () => (await api.get<AlertOut[]>("/api/alerts")).data,
  });

  const markRead = useMutation({
    mutationFn: async (id: number) => (await api.post(`/api/alerts/${id}/read`)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["alerts"] }),
  });

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <h1 className="text-2xl font-semibold text-slate-900 mb-6">预警</h1>
      <div className="space-y-3">
        {(data ?? []).map((a) => (
          <div
            key={a.id}
            className={`bg-white border border-slate-200 rounded-lg p-4 ${
              a.status === "read" ? "opacity-70" : ""
            }`}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <TierBadge tier={a.tier} />
                  <span className="text-xs text-slate-400">{formatDate(a.created_at)}</span>
                  {a.status === "new" && (
                    <span className="text-[10px] px-1.5 py-0.5 bg-red-500 text-white rounded">
                      NEW
                    </span>
                  )}
                </div>
                <Link
                  to={`/app/dockets/${a.docket_id}`}
                  className="text-sm font-medium text-slate-900 hover:text-brand-600"
                >
                  {a.docket?.case_name ?? `Docket #${a.docket_id}`}
                </Link>
                <div className="text-xs text-slate-500 mt-1">{a.matched_snippet}</div>
              </div>
              {a.status !== "read" && (
                <button
                  onClick={() => markRead.mutate(a.id)}
                  className="text-xs px-3 py-1.5 border border-slate-200 rounded-md text-slate-600 hover:bg-slate-50"
                >
                  标记已读
                </button>
              )}
            </div>
          </div>
        ))}
        {data?.length === 0 && (
          <div className="text-center text-slate-400 py-12 text-sm">
            暂无预警。在「关注列表」添加关键词后，下一轮扫描（每 6 小时）匹配到即会通知。
          </div>
        )}
      </div>
    </div>
  );
}
