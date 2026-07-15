import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api, apiErrorMessage } from "../lib/api";
import type { WatchlistOut } from "../lib/types";
import { Trash2 } from "lucide-react";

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
      <h1 className="text-2xl font-semibold text-slate-900 mb-1">关注列表</h1>
      <p className="text-sm text-slate-500 mb-6">
        添加公司名 / 关键词 → 系统在下次扫描中匹配到即发出邮件预警
      </p>

      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          create.mutate();
        }}
        className="bg-white border border-slate-200 rounded-lg p-4 flex flex-wrap gap-2 mb-4"
      >
        <input
          data-testid="wl-label"
          type="text"
          placeholder="标签 (如: 本公司)"
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          required
          className="flex-1 min-w-40 px-3 py-2 text-sm border border-slate-200 rounded-md outline-none focus:ring-2 focus:ring-brand-500"
        />
        <input
          data-testid="wl-keyword"
          type="text"
          placeholder="关键词 (英文名/拼音)"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          required
          className="flex-1 min-w-40 px-3 py-2 text-sm border border-slate-200 rounded-md outline-none focus:ring-2 focus:ring-brand-500"
        />
        <button
          data-testid="wl-add"
          type="submit"
          disabled={create.isPending}
          className="px-4 py-2 bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-sm rounded-md"
        >
          {create.isPending ? "添加中…" : "添加"}
        </button>
        {err && <div data-testid="wl-error" className="text-xs text-danger w-full">{err}</div>}
      </form>

      <div className="space-y-2" data-testid="wl-list">
        {(data ?? []).map((w) => (
          <div
            key={w.id}
            className="bg-white border border-slate-200 rounded-md px-4 py-3 flex items-center justify-between"
          >
            <div>
              <div className="text-sm font-medium text-slate-800">{w.label}</div>
              <div className="text-xs text-slate-500">
                关键词 <code className="bg-slate-100 px-1 rounded">{w.keyword}</code> · {w.kind}
              </div>
            </div>
            <button
              data-testid={`wl-del-${w.id}`}
              onClick={() => remove.mutate(w.id)}
              className="text-slate-400 hover:text-danger p-1"
              title="删除"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
        {data?.length === 0 && (
          <div className="text-center text-slate-400 py-8 text-sm">尚未添加任何关注项</div>
        )}
      </div>
    </div>
  );
}
