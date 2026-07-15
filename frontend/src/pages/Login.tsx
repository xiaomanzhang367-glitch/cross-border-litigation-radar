import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { apiErrorMessage } from "../lib/api";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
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
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-6">
      <form
        onSubmit={onSubmit}
        className="w-full max-w-md bg-white rounded-xl shadow-sm border border-slate-200 p-8 space-y-4"
      >
        <div>
          <h1 className="text-xl font-semibold text-slate-900">登录</h1>
          <p className="text-sm text-slate-500 mt-1">
            跨境司法风险预警 · Cross-Border Litigation Radar
          </p>
        </div>
        <input
          data-testid="login-email"
          type="email"
          placeholder="邮箱"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm focus:ring-2 focus:ring-brand-500 focus:border-brand-500 outline-none"
          required
        />
        <input
          data-testid="login-password"
          type="password"
          placeholder="密码"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm focus:ring-2 focus:ring-brand-500 focus:border-brand-500 outline-none"
          required
        />
        {err && (
          <div data-testid="login-error" className="text-sm text-danger">
            {err}
          </div>
        )}
        <button
          data-testid="login-submit"
          type="submit"
          disabled={busy}
          className="w-full bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white py-2 rounded-md text-sm font-medium"
        >
          {busy ? "登录中…" : "登录"}
        </button>
        <div className="text-xs text-slate-500 text-center">
          没有账号？
          <Link to="/register" className="text-brand-600 hover:text-brand-700 ml-1">
            立即注册
          </Link>
        </div>
      </form>
    </div>
  );
}
