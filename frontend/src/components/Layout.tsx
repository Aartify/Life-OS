import { useCallback, useEffect, useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Calendar,
  CheckSquare,
  FolderKanban,
  Compass,
  BarChart3,
  Sparkles,
  Settings,
  SlidersHorizontal,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { api } from "../services/api";
import type { HealthResponse } from "../types/api";
import { CopilotWorkspace } from "./CopilotWorkspace";
import { ToastStack, type ToastMessage } from "./Toast";

const primaryNav = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/calendar", label: "Calendar", icon: Calendar },
  { to: "/tasks", label: "Tasks", icon: CheckSquare },
  { to: "/projects", label: "Projects", icon: FolderKanban },
  { to: "/life-areas", label: "Life Areas", icon: Compass },
  { to: "/adaptive", label: "Adaptive Planner", icon: SlidersHorizontal },
  { to: "/insights", label: "Insights", icon: BarChart3 },
  { to: "/copilot", label: "AI Copilot", icon: Sparkles },
];

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [copilotDrawerOpen, setCopilotDrawerOpen] = useState(false);
  const [drawerConvId, setDrawerConvId] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = useCallback((kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3500);
  }, []);

  useEffect(() => {
    let active = true;
    api
      .health()
      .then((res) => {
        if (active) setHealth(res);
      })
      .catch(() => {
        if (active) setHealth(null);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const initials = (user?.full_name ?? "U")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-surface border-r border-border">
      <div>
        <div className="flex items-center justify-between px-5 pt-6 pb-5 border-b border-border/80">
          <NavLink
            to="/"
            onClick={() => setMobileOpen(false)}
            className="flex items-center gap-2.5 group"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-sm bg-accent text-[#fffdf9] font-display text-lg italic transition-transform group-hover:scale-[1.03]">
              L
            </span>
            <div className="leading-none">
              <span className="block font-display text-[22px] tracking-tight text-ink">
                LifeOS
              </span>
              <span className="block font-mono text-[9px] uppercase tracking-[0.16em] text-ink-muted mt-0.5">
                Adaptive OS
              </span>
            </div>
          </NavLink>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden rounded p-1 text-ink-muted hover:text-ink"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="px-3 py-5 space-y-1" aria-label="Main navigation">
          <p className="px-3 pb-2 font-mono text-[10px] uppercase tracking-[0.18em] text-ink-muted">
            Modules
          </p>
          {primaryNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `group flex items-center justify-between rounded-md px-3 py-2 text-[14px] font-medium transition-colors ${
                    isActive
                      ? "bg-accent-soft text-accent"
                      : "text-ink-secondary hover:bg-surface-subtle hover:text-ink"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <span className="flex items-center gap-2.5">
                      <Icon
                        className={`h-4 w-4 ${
                          isActive ? "text-accent" : "text-ink-muted group-hover:text-ink"
                        }`}
                        strokeWidth={isActive ? 2.1 : 1.75}
                      />
                      <span>{item.label}</span>
                    </span>
                    {isActive && (
                      <span className="h-1.5 w-1.5 rounded-full bg-signal" />
                    )}
                  </>
                )}
              </NavLink>
            );
          })}

          <div className="pt-4 mt-4 border-t border-border/80">
            <p className="px-3 pb-2 font-mono text-[10px] uppercase tracking-[0.18em] text-ink-muted">
              System
            </p>
            <NavLink
              to="/settings"
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `group flex items-center justify-between rounded-md px-3 py-2 text-[14px] font-medium transition-colors ${
                  isActive
                    ? "bg-accent-soft text-accent"
                    : "text-ink-secondary hover:bg-surface-subtle hover:text-ink"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span className="flex items-center gap-2.5">
                    <Settings
                      className={`h-4 w-4 ${
                        isActive ? "text-accent" : "text-ink-muted group-hover:text-ink"
                      }`}
                      strokeWidth={isActive ? 2.1 : 1.75}
                    />
                    <span>Settings</span>
                  </span>
                  {isActive && <span className="h-1.5 w-1.5 rounded-full bg-signal" />}
                </>
              )}
            </NavLink>
          </div>
        </nav>
      </div>

      <div className="border-t border-border/80 p-4 space-y-3">
        <div className="flex items-center gap-2 px-1">
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              health?.database === "connected"
                ? "bg-success"
                : health
                  ? "bg-warning"
                  : "bg-danger"
            }`}
          />
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-ink-muted">
            {health?.database === "connected"
              ? "API · DB Connected"
              : health
                ? "API Up · DB Offline"
                : "API Unreachable"}
          </span>
        </div>

        <div className="flex items-center justify-between gap-2 rounded-md border border-border/90 bg-canvas/80 px-2.5 py-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-sm bg-accent-soft font-mono text-[11px] font-medium text-accent">
              {initials}
            </span>
            <div className="min-w-0 leading-tight">
              <p className="truncate text-[13px] font-medium text-ink">
                {user?.full_name}
              </p>
              <p className="truncate text-[11px] text-ink-muted">{user?.email}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded p-1.5 text-ink-muted hover:bg-surface-subtle hover:text-danger transition-colors"
            title="Sign out"
            aria-label="Sign out"
          >
            <LogOut className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="paper-atmosphere flex min-h-screen">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-ink/30 backdrop-blur-[1px]"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-50 w-72 max-w-[85vw] h-full shadow-[var(--shadow-panel)]">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main workspace */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-border bg-canvas/85 backdrop-blur-md px-4 py-3 lg:hidden">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="flex items-center gap-2 text-ink"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
            <span className="font-display text-xl">LifeOS</span>
          </button>
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-ink-muted">
            Phase 1
          </span>
        </header>

        <main className="flex-1 px-5 py-8 sm:px-8 lg:px-12 lg:py-10 max-w-6xl w-full mx-auto">
          {children}
        </main>
      </div>

      {/* Global quick-access Copilot button & slide-over drawer */}
      <button
        type="button"
        onClick={() => setCopilotDrawerOpen(true)}
        className="fixed right-5 bottom-5 z-30 inline-flex items-center gap-2 rounded-full border border-accent/30 bg-accent px-4 py-2.5 text-xs font-medium text-[#fffdf9] shadow-[var(--shadow-panel)] hover:bg-accent-hover transition-colors"
        aria-label="Open AI Copilot drawer"
      >
        <Sparkles className="h-3.5 w-3.5" />
        <span>Ask Copilot</span>
      </button>

      {copilotDrawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div
            className="fixed inset-0 bg-ink/30 backdrop-blur-[1px]"
            onClick={() => setCopilotDrawerOpen(false)}
          />
          <aside className="relative z-50 flex h-full w-full max-w-lg flex-col border-l border-border bg-canvas p-5 shadow-[var(--shadow-panel)]">
            <div className="flex items-center justify-between border-b border-border pb-3 mb-4">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-signal" />
                <h2 className="font-display text-2xl text-ink">LifeOS Copilot</h2>
              </div>
              <button
                type="button"
                onClick={() => setCopilotDrawerOpen(false)}
                className="rounded p-1 text-ink-muted hover:text-ink"
                aria-label="Close Copilot drawer"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 min-h-0">
              <CopilotWorkspace
                conversationId={drawerConvId}
                onConversationCreated={setDrawerConvId}
                onToast={pushToast}
                compact
              />
            </div>
          </aside>
        </div>
      )}

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
