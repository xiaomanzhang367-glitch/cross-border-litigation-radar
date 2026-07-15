import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api, apiErrorMessage } from "../lib/api";
import type { CaseLeadOut, LawFirmOut } from "../lib/types";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Badge } from "../components/ui/Badge";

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
    <div className="p-8 max-w-6xl mx-auto">
      <header className="mb-6">
        <h1 className="font-serif text-3xl font-semibold text-ink-900">律所工作台</h1>
        <p className="text-sm text-ink-500 mt-1">
          入驻律所 → 从案件详情认领线索 → 在此查看线索列表
        </p>
      </header>
      <div className="grid md:grid-cols-[1fr_1.4fr] gap-6">
        <div>
          <Card className="mb-4">
            <h2 className="font-serif text-base font-semibold text-ink-900 mb-3">
              入驻新律所
            </h2>
            <form
              onSubmit={(e: FormEvent) => {
                e.preventDefault();
                create.mutate();
              }}
              className="space-y-2"
            >
              <Input
                data-testid="lf-name"
                type="text"
                placeholder="律所名称"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                className="w-full"
              />
              <div className="flex gap-2">
                <select
                  value={region}
                  onChange={(e) => setRegion(e.target.value)}
                  className="h-10 px-3 rounded-md border border-ink-200 bg-white text-sm text-ink-900 focus:border-ink-500 focus:outline-none"
                >
                  <option value="US">US</option>
                  <option value="CN">CN</option>
                  <option value="BOTH">BOTH</option>
                </select>
                <Input
                  data-testid="lf-specs"
                  type="text"
                  placeholder="专长 (逗号分隔)"
                  value={specs}
                  onChange={(e) => setSpecs(e.target.value)}
                  className="flex-1"
                />
              </div>
              <Button data-testid="lf-add" type="submit" className="w-full">
                添加
              </Button>
              {err && <div className="text-xs text-danger">{err}</div>}
            </form>
          </Card>

          <div className="space-y-2" data-testid="lf-list">
            {(firms ?? []).map((f) => (
              <button
                key={f.id}
                onClick={() => setSelectedId(f.id)}
                className={`w-full text-left transition ${
                  selectedId === f.id
                    ? "outline-none ring-2 ring-ink-500 rounded-xl"
                    : ""
                }`}
              >
                <Card hover>
                  <div className="flex items-center gap-2">
                    <div className="text-sm font-medium text-ink-900">{f.name}</div>
                    <Badge soft tone="neutral" className="text-[10px]">
                      {f.region}
                    </Badge>
                  </div>
                  <div className="text-xs text-ink-500 mt-1">
                    {(f.specialties ?? []).join(" / ")}
                  </div>
                </Card>
              </button>
            ))}
          </div>
        </div>

        <div>
          <Card>
            <h2 className="font-serif text-base font-semibold text-ink-900 mb-3">
              案件线索 {selectedId ? `(律所 #${selectedId})` : ""}
            </h2>
            {!selectedId && (
              <div className="text-sm text-ink-400">← 从左侧选择一家律所</div>
            )}
            {selectedId && leads && leads.length === 0 && (
              <div className="text-sm text-ink-400">
                该律所暂无线索。到案件详情页点击"请该所应诉"即可分配。
              </div>
            )}
            <ul className="space-y-2">
              {leads?.map((l) => (
                <li
                  key={l.id}
                  className="border border-ink-100 rounded-md px-3 py-2 text-sm flex items-center justify-between hover:border-ink-200 transition"
                >
                  <span>
                    Docket{" "}
                    <code className="bg-ink-50 text-ink-800 px-1.5 py-0.5 rounded font-mono">
                      #{l.docket_id}
                    </code>
                  </span>
                  <Badge soft tone={l.status === "claimed" ? "gold" : "neutral"}>
                    {l.status}
                  </Badge>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
