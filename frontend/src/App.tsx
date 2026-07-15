import { useEffect, useState } from "react";

interface HealthStatus {
  status: string;
  app: string;
  env: string;
}

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("http://localhost:8000/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch((e) => setError(String(e)));
  }, []);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-6">
      <div className="max-w-2xl w-full bg-white shadow-sm rounded-xl border border-slate-200 p-8">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-3 h-3 rounded-full bg-brand-500" />
          <span className="text-xs uppercase tracking-widest text-slate-500">
            Cross-Border Litigation Radar
          </span>
        </div>
        <h1 className="text-3xl font-semibold text-slate-900 mb-2">
          美国法院跨境司法风险 AI 预警
        </h1>
        <p className="text-slate-600 leading-relaxed">
          自动抓取美国联邦及各州法院案件数据，AI 识别中国被告主体，提前预警跨境诉讼风险，对接律所完成
          <span className="font-medium text-slate-800">
            "美方应诉 + 国内执行抗辩"
          </span>
          全链条服务。
        </p>

        <div className="mt-8 border-t border-slate-100 pt-6">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">
            后端连接状态
          </h2>
          {health ? (
            <div className="flex items-center gap-2 text-sm text-ok">
              <span className="w-2 h-2 rounded-full bg-ok" />
              backend {health.app} ({health.env}) is {health.status}
            </div>
          ) : error ? (
            <div className="text-danger text-sm">连接失败：{error}</div>
          ) : (
            <div className="text-slate-400 text-sm">正在连接…</div>
          )}
        </div>

        <div className="mt-8 text-xs text-slate-400">v0.1 · MVP scaffolding</div>
      </div>
    </div>
  );
}
