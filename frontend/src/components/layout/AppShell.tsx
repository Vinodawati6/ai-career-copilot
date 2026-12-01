import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Briefcase,
  Compass,
  FileSearch,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareText,
  Mic,
  Settings,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/resume-analyzer", label: "Resume Analyzer", icon: FileSearch },
  { to: "/job-matcher", label: "Job Matcher", icon: Target },
  { to: "/career-chat", label: "AI Career Mentor", icon: MessageSquareText },
  { to: "/skill-gap", label: "Skill Gap & Roadmap", icon: Compass },
  { to: "/resume-builder", label: "Resume Builder", icon: FileText },
  { to: "/mock-interview", label: "Mock Interview", icon: Mic },
  { to: "/applications", label: "Applications", icon: Briefcase },
  { to: "/settings", label: "Profile & AI Setup", icon: Settings },
];

export const AppShell: React.FC = () => {
  const { user, aiSettings, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-6 flex items-center gap-3 px-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-blue-600 shadow-glow">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="font-display text-sm font-bold tracking-tight text-white">AI Career Copilot</div>
            <div className="text-[11px] text-slate-400">Career Intelligence OS</div>
          </div>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-gradient-to-r from-violet-600/25 to-blue-600/20 text-white border border-violet-500/30 shadow-sm"
                    : "text-slate-400 hover:bg-white/5 hover:text-slate-200 border border-transparent"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="space-y-3 border-t border-white/10 pt-4">
        {aiSettings && (
          <div className="rounded-xl border border-white/10 bg-slate-950/70 p-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">AI Engine</span>
              <span
                className={`rounded-full px-2 py-0.5 font-medium ${
                  aiSettings.is_demo_mode
                    ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                    : "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                }`}
              >
                {aiSettings.is_demo_mode ? "Demo Mode" : aiSettings.active_provider.toUpperCase()}
              </span>
            </div>
            {aiSettings.is_demo_mode && (
              <button
                onClick={() => {
                  setMobileOpen(false);
                  navigate("/settings");
                }}
                className="mt-1.5 text-[11px] text-violet-400 hover:text-violet-300"
              >
                Connect Gemini / OpenAI key →
              </button>
            )}
          </div>
        )}

        <div className="flex items-center justify-between px-2">
          <div className="min-w-0">
            <div className="truncate text-sm font-medium text-white">{user?.full_name}</div>
            <div className="truncate text-xs text-slate-400">{user?.email}</div>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="rounded-lg p-2 text-slate-400 transition hover:bg-white/10 hover:text-rose-300"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-white/10 bg-slate-950/75 backdrop-blur-xl lg:block">
        <div className="sticky top-0 h-screen overflow-y-auto">{SidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/70 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-72 border-r border-white/10 bg-slate-950">{SidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-white/10 bg-[#050814]/80 px-4 py-3 backdrop-blur-xl lg:hidden">
          <div className="flex items-center gap-2.5">
            <Sparkles className="h-5 w-5 text-violet-400" />
            <span className="font-display text-sm font-bold text-white">AI Career Copilot</span>
          </div>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="rounded-lg border border-white/10 p-2 text-slate-300"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
