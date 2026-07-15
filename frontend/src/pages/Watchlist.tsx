import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Trash2 } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import type { WatchlistOut } from "../lib/types";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";

export default function WatchlistPage() {
  const qc = useQueryClient();
  const [label, setLabel] = useState("");
  const [keyword, setKeyword] = useState("");
  const [err, setErr] = useState<string | null>(null);

  const { data } = useQuery<WatchlistOut[]>({
    queryKey: ["watchlists"],
    queryFn: async () => (await api.get<WatchlistOut[]>("/api/watchlists")).data,
  });

  const create = useMutation({
    mutationFn: async () =>
      (await api.post<WatchlistOut>("/api/watchlists", { label, keyword })).data,
    onSuccess: () => {
      setLabel("");
      setKeyword("");
      setErr(null);
      qc.invalidateQueries({ queryKey: ["watchlists"] });
    },
    onError: (e) => setErr(apiErrorMessage(e)),
  });

  const remove = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/api/watchlists/${id}`)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["watchlists"] }),
  });

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <header className="mb-6">
        <h1 className="font-serif text-3xl font-semibold text-ink-900 mb-1">关注列表</h1>
        <p className="text-sm text-ink-500">
          添加公司名 / 关键词 → 系统在下次扫描中匹配到即发出邮件预警
        </p>
      </header>

      <Card className="mb-4">
        <form
          onSubmit={(e: FormEvent) => {
            e.preventDefault();
            create.mutate();
          }}
          className="flex flex-wrap gap-2"
        >
          <Input
            data-testid="wl-label"
            type="text"
            placeholder="标签 (如: 本公司)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            required
            className="flex-1 min-w-40"
          />
          <Input
            data-testid="wl-keyword"
            type="text"
            placeholder="关键词 (英文名/拼音)"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            required
            className="flex-1 min-w-40"
          />
          <Button data-testid="wl-add" type="submit" disabled={create.isPending}>
            {create.isPending ? "添加中…" : "添加"}
          </Button>
          {err && (
            <div data-testid="wl-error" className="text-xs text-danger w-full">
              {err}
            </div>
          )}
        </form>
      </Card>

      <div className="space-y-2" data-testid="wl-list">
        {(data ?? []).map((w) => (
          <Card key={w.id} className="flex items-center justify-between">
            <div>
              <div className="text-sm font-medium text-ink-900">{w.label}</div>
              <div className="text-xs text-ink-500">
                关键词 <code className="bg-ink-50 text-ink-800 px-1.5 py-0.5 rounded font-mono">{w.keyword}</code>{" "}
                · {w.kind}
              </div>
            </div>
            <button
              data-testid={`wl-del-${w.id}`}
              onClick={() => remove.mutate(w.id)}
              className="text-ink-400 hover:text-danger p-1.5 rounded hover:bg-red-50 transition"
              title="删除"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </Card>
        ))}
        {data?.length === 0 && (
          <Card className="text-center text-sm text-ink-400 py-10">
            尚未添加任何关注项
          </Card>
        )}
      </div>
    </div>
  );
}
