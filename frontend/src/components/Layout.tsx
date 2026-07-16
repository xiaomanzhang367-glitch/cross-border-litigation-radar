import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { Activity, AlertTriangle, Bell, Building2, LayoutDashboard, LogOut, ScaleIcon, ShieldAlert } from "lucide-react";

const nav = [
  { to: "/app", label: "案件看板", icon: LayoutDashboard, end: true },
  { to: "/app/watchlist", label: "关注列表", icon: Bell, end: false },
  { to: "/app/alerts", label: "预警", icon: AlertTriangle, end: false },
  { to: "/app/law-firm", label: "律所工作台", icon: Building2, end: false },
  { to: "/app/pipeline", label: "数据引擎", icon: Activity, end: false },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex bg-paper">
      <aside className="w-64 shrink-0 bg-white border-r border-ink-100 flex flex-col">
        <div className="px-6 py-6 border-b border-ink-100">
          <Link to="/app" className="flex items-center gap-3">
            <div className="relative">
              <div className="w-9 h-9 bg-ink-800 rounded-md flex items-center justify-center">
                <ScaleIcon className="w-5 h-5 text-gold-300" />
              </div>
              <div className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 bg-gold-400 rounded-full border-2 border-white" />
            </div>
            <div className="leading-tight">
              <div className="font-serif text-base font-semibold text-ink-900">
                跨境司法风险
              </div>
              <div className="text-[10px] uppercase tracking-widest text-ink-500">
                Litigation Radar
              </div>
            </div>
          </Link>
        </div>
        <nav className="flex-1 py-4">
          {nav.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `group flex items-center gap-3 px-6 py-2.5 text-sm transition ${
                  isActive
                    ? "text-ink-900 bg-gold-50 border-r-2 border-gold-400 font-medium"
                    : "text-ink-600 hover:bg-ink-50 hover:text-ink-900"
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-ink-100 p-5 text-xs text-ink-500 space-y-2">
          {user && (
            <>
              <div className="text-ink-900 font-medium">
                {user.display_name || user.email}
              </div>
              <div className="text-ink-400 truncate text-[11px]">{user.email}</div>
              <button
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                className="flex items-center gap-1.5 mt-3 text-ink-500 hover:text-danger transition"
              >
                <LogOut className="w-3.5 h-3.5" />
                退出登录
              </button>
            </>
          )}
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}
