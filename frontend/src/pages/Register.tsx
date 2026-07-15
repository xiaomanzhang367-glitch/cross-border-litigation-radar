import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { apiErrorMessage } from "../lib/api";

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
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-6">
      <form
        onSubmit={onSubmit}
        className="w-full max-w-md bg-white rounded-xl shadow-sm border border-slate-200 p-8 space-y-4"
      >
        <div>
          <h1 className="text-xl font-semibold text-slate-900">注册</h1>
          <p className="text-sm text-slate-500 mt-1">30 秒即可开始接收预警</p>
        </div>
        <input
          data-testid="reg-name"
          type="text"
          placeholder="显示名 (可选)"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
          className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm outline-none focus:ring-2 focus:ring-brand-500"
        />
        <input
          data-testid="reg-email"
          type="email"
          placeholder="邮箱"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm outline-none focus:ring-2 focus:ring-brand-500"
          required
        />
        <input
          data-testid="reg-password"
          type="password"
          placeholder="密码 (≥6 位)"
          value={password}
          minLength={6}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm outline-none focus:ring-2 focus:ring-brand-500"
          required
        />
        {err && (
          <div data-testid="reg-error" className="text-sm text-danger">
            {err}
          </div>
        )}
        <button
          data-testid="reg-submit"
          type="submit"
          disabled={busy}
          className="w-full bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white py-2 rounded-md text-sm font-medium"
        >
          {busy ? "注册中…" : "注册"}
        </button>
        <div className="text-xs text-slate-500 text-center">
          已有账号？
          <Link to="/login" className="text-brand-600 hover:text-brand-700 ml-1">
            返回登录
          </Link>
        </div>
      </form>
    </div>
  );
}
