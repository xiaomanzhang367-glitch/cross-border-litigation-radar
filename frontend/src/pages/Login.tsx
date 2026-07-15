import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ScaleIcon } from "lucide-react";
import { useAuth } from "../lib/auth";
import { apiErrorMessage } from "../lib/api";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("demo@example.com");
  const [password, setPassword] = useState("demo1234");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      await login(email, password);
      navigate("/app");
    } catch (e) {
      setErr(apiErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      {/* Left hero (dark) */}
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
            "被起诉时，<br />你已在场。"
          </h2>
          <p className="text-ink-200 leading-relaxed max-w-md text-sm">
            AI 每 6 小时扫描 3,358 家美国法院，识别中国被告主体，24 小时内送达预警邮件。
            为跨境企业和律所构建<span className="text-gold-300">应诉 + 承认执行抗辩</span>全链条能力。
          </p>
        </div>
        <div className="text-xs text-ink-400">
          Powered by CourtListener · Juriscraper · Free Law Project (BSD)
        </div>
      </div>

      {/* Right form */}
      <div className="bg-paper flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <Link
            to="/"
            className="inline-flex items-center gap-1 text-xs text-ink-500 hover:text-ink-800 mb-6"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> 回首页
          </Link>
          <h1 className="font-serif text-2xl font-semibold text-ink-900">登录</h1>
          <p className="text-sm text-ink-500 mt-1 mb-6">
            demo 账号已预填，直接点登录即可
          </p>
          <form onSubmit={onSubmit} className="space-y-4">
            <Input
              data-testid="login-email"
              type="email"
              placeholder="邮箱"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full"
            />
            <Input
              data-testid="login-password"
              type="password"
              placeholder="密码"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full"
            />
            {err && (
              <div data-testid="login-error" className="text-sm text-danger">
                {err}
              </div>
            )}
            <Button
              data-testid="login-submit"
              type="submit"
              disabled={busy}
              className="w-full"
              size="lg"
            >
              {busy ? "登录中…" : "登录"}
            </Button>
          </form>
          <div className="text-xs text-ink-500 text-center mt-5">
            没有账号？
            <Link to="/register" className="text-ink-800 font-medium hover:text-ink-900 ml-1">
              立即注册
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
