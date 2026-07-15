import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api, apiErrorMessage } from "../lib/api";
import type { CaseLeadOut, LawFirmOut } from "../lib/types";

export default function LawFirmPage() {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [region, setRegion] = useState("BOTH");
  const [specs, setSpecs] = useState("IP,承认执行");
  const [err, setErr] = useState<string | null>(null);

  const { data: firms } = useQuery<LawFirmOut[]>({
    queryKey: ["law-firms"],
    queryFn: async () => (await api.get<LawFirmOut[]>("/api/law-firms")).data,
  });

  const create = useMutation({
    mutationFn: async () =>
      (
        await api.post<LawFirmOut>("/api/law-firms", {
          name,
          region,
          specialties: specs.split(",").map((s) => s.trim()).filter(Boolean),
        })
      ).data,
    onSuccess: () => {
      setName("");
      setErr(null);
      qc.invalidateQueries({ queryKey: ["law-firms"] });
    },
    onError: (e) => setErr(apiErrorMessage(e)),
  });

  const { data: leads } = useQuery<CaseLeadOut[]>({
    queryKey: ["leads", selectedId],
    queryFn: async () =>
      (await api.get<CaseLeadOut[]>(`/api/law-firms/${selectedId}/leads`)).data,
    enabled: !!selectedId,
  });

  return (
    <div className="p-8 max-w-6xl mx-auto grid md:grid-cols-[1fr_1.4fr] gap-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900 mb-1">律所工作台</h1>
        <p className="text-sm text-slate-500 mb-4">
          入驻律所 → 从案件详情认领线索 → 在此查看线索列表
        </p>

        <form
          onSubmit={(e: FormEvent) => {
            e.preventDefault();
            create.mutate();
          }}
          className="bg-white border border-slate-200 rounded-lg p-4 space-y-2 mb-4"
        >
          <h2 className="text-sm font-semibold text-slate-700">入驻新律所</h2>
          <input
            data-testid="lf-name"
            type="text"
            placeholder="律所名称"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            className="w-full px-3 py-2 text-sm border border-slate-200 rounded-md outline-none focus:ring-2 focus:ring-brand-500"
          />
          <div className="flex gap-2">
            <select
              value={region}
              onChange={(e) => setRegion(e.target.value)}
              className="px-3 py-2 text-sm border border-slate-200 rounded-md"
            >
              <option value="US">US</option>
              <option value="CN">CN</option>
              <option value="BOTH">BOTH</option>
            </select>
            <input
              data-testid="lf-specs"
              type="text"
              placeholder="专长 (逗号分隔)"
              value={specs}
              onChange={(e) => setSpecs(e.target.value)}
              className="flex-1 px-3 py-2 text-sm border border-slate-200 rounded-md outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <button
            data-testid="lf-add"
            type="submit"
            className="w-full px-3 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm rounded-md"
          >
            添加
          </button>
          {err && <div className="text-xs text-danger">{err}</div>}
        </form>

        <div className="space-y-2" data-testid="lf-list">
          {(firms ?? []).map((f) => (
            <button
              key={f.id}
              onClick={() => setSelectedId(f.id)}
              className={`w-full text-left bg-white border rounded-md px-4 py-3 hover:border-brand-400 ${
                selectedId === f.id ? "border-brand-500 ring-1 ring-brand-500" : "border-slate-200"
              }`}
            >
              <div className="text-sm font-medium text-slate-800">{f.name}</div>
              <div className="text-xs text-slate-500 mt-0.5">
                {f.region} · {(f.specialties ?? []).join(" / ")}
              </div>
            </button>
          ))}
        </div>
      </div>

      <div>
        <div className="bg-white border border-slate-200 rounded-lg p-6">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">
            案件线索 {selectedId ? `(律所 #${selectedId})` : ""}
          </h2>
          {!selectedId && (
            <div className="text-sm text-slate-400">← 从左侧选择一家律所</div>
          )}
          {selectedId && leads && leads.length === 0 && (
            <div className="text-sm text-slate-400">
              该律所暂无线索。到案件详情页点击"请该所应诉"即可分配。
            </div>
          )}
          <ul className="space-y-2">
            {leads?.map((l) => (
              <li
                key={l.id}
                className="border border-slate-200 rounded-md px-3 py-2 text-sm flex items-center justify-between"
              >
                <span>
                  Docket <code className="bg-slate-100 px-1 rounded">#{l.docket_id}</code>
                </span>
                <span className="text-xs text-slate-500">{l.status}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
