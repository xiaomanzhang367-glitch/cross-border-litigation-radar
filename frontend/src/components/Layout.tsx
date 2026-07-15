import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { AlertTriangle, Bell, Building2, LayoutDashboard, LogOut, ShieldAlert } from "lucide-react";

const nav = [
  { to: "/app", label: "案件看板", icon: LayoutDashboard, end: true },
  { to: "/app/watchlist", label: "关注列表", icon: Bell, end: false },
  { to: "/app/alerts", label: "预警", icon: AlertTriangle, end: false },
  { to: "/app/law-firm", label: "律所工作台", icon: Building2, end: false },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-60 shrink-0 bg-white border-r border-slate-200 flex flex-col">
        <div className="px-5 py-5 border-b border-slate-100">
          <Link to="/app" className="flex items-center gap-2">
            <ShieldAlert className="w-6 h-6 text-brand-600" />
            <div className="leading-tight">
              <div className="font-semibold text-slate-900 text-sm">
                跨境司法风险预警
              </div>
              <div className="text-[10px] uppercase tracking-widest text-slate-400">
                Litigation Radar
              </div>
            </div>
          </Link>
        </div>
        <nav className="flex-1 py-3">
          {nav.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-5 py-2.5 text-sm ${
                  isActive
                    ? "text-brand-700 bg-brand-50 border-r-2 border-brand-600 font-medium"
                    : "text-slate-600 hover:bg-slate-50"
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-slate-100 p-4 text-xs text-slate-500 space-y-2">
          {user && (
            <>
              <div className="text-slate-700 font-medium">
                {user.display_name || user.email}
              </div>
              <div className="text-slate-400 truncate">{user.email}</div>
              <button
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                className="flex items-center gap-1.5 mt-2 text-slate-500 hover:text-danger"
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
