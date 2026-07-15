import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import type { AlertOut } from "../lib/types";
import { TierBadge } from "../components/TierBadge";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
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
      <header className="mb-6">
        <h1 className="font-serif text-3xl font-semibold text-ink-900">预警</h1>
        <p className="text-sm text-ink-500 mt-1">
          匹配到关注列表的案件；每 6 小时扫描一次
        </p>
      </header>
      <div className="space-y-3">
        {(data ?? []).map((a) => (
          <Card key={a.id} className={a.status === "read" ? "opacity-60" : ""}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <TierBadge tier={a.tier} />
                  <span className="text-xs text-ink-400">{formatDate(a.created_at)}</span>
                  {a.status === "new" && (
                    <Badge tone="danger" className="text-[10px] uppercase">NEW</Badge>
                  )}
                </div>
                <Link
                  to={`/app/dockets/${a.docket_id}`}
                  className="font-serif text-base font-medium text-ink-900 hover:text-ink-700 transition"
                >
                  {a.docket?.case_name ?? `Docket #${a.docket_id}`}
                </Link>
                <div className="text-xs text-ink-500 mt-1">{a.matched_snippet}</div>
              </div>
              {a.status !== "read" && (
                <Button size="sm" variant="secondary" onClick={() => markRead.mutate(a.id)}>
                  标记已读
                </Button>
              )}
            </div>
          </Card>
        ))}
        {data?.length === 0 && (
          <Card className="text-center text-ink-400 py-12 text-sm">
            暂无预警。在「关注列表」添加关键词后，下一轮扫描（每 6 小时）匹配到即会通知。
          </Card>
        )}
      </div>
    </div>
  );
}
