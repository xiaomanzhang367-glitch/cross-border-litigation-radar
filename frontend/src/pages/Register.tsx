import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ScaleIcon } from "lucide-react";
import { useAuth } from "../lib/auth";
import { apiErrorMessage } from "../lib/api";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      await register(email, password, displayName || undefined);
      navigate("/app");
    } catch (e) {
      setErr(apiErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      <div className="hidden lg:flex bg-hero-linen text-ink-50 flex-col justify-between p-12">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-ink-800 rounded-md flex items-center justify-center border border-ink-700">
            <ScaleIcon className="w-5 h-5 text-gold-300" />
          </div>
          <div>
            <div className="font-serif text-lg font-semibold">跨境司法风险预警</div>
            <div className="text-xs text-ink-300">Cross-Border Litigation Radar</div>
          </div>
        </div>
        <div>
          <h2 className="font-serif text-4xl font-semibold leading-tight mb-3">
            30 秒接入 · 24 小时看到第一条预警
          </h2>
          <p className="text-ink-200 leading-relaxed max-w-md text-sm">
            创建账号 → 添加关注公司 → 系统每 6 小时扫描一次美国联邦及州法院立案。
            命中即发邮件；可一键推送到飞书 / 企业微信。
          </p>
        </div>
        <div className="text-xs text-ink-400">100% 公开数据源 · 开源 · 中英双语</div>
      </div>

      <div className="bg-paper flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <Link
            to="/"
            className="inline-flex items-center gap-1 text-xs text-ink-500 hover:text-ink-800 mb-6"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> 回首页
          </Link>
          <h1 className="font-serif text-2xl font-semibold text-ink-900">注册</h1>
          <p className="text-sm text-ink-500 mt-1 mb-6">30 秒即可开始接收预警</p>
          <form onSubmit={onSubmit} className="space-y-4">
            <Input
              data-testid="reg-name"
              type="text"
              placeholder="显示名 (可选)"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full"
            />
            <Input
              data-testid="reg-email"
              type="email"
              placeholder="邮箱"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full"
            />
            <Input
              data-testid="reg-password"
              type="password"
              placeholder="密码 (≥6 位)"
              value={password}
              minLength={6}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full"
            />
            {err && (
              <div data-testid="reg-error" className="text-sm text-danger">
                {err}
              </div>
            )}
            <Button
              data-testid="reg-submit"
              type="submit"
              disabled={busy}
              className="w-full"
              size="lg"
            >
              {busy ? "注册中…" : "注册"}
            </Button>
          </form>
          <div className="text-xs text-ink-500 text-center mt-5">
            已有账号？
            <Link to="/login" className="text-ink-800 font-medium hover:text-ink-900 ml-1">
              返回登录
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
