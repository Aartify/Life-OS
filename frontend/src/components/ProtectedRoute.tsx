import { Navigate, useLocation, Link } from "react-router-dom";
import type { ReactNode } from "react";
import { AlertCircle } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, loading, authError, refreshUser } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="paper-atmosphere flex min-h-screen items-center justify-center">
        <div className="flex flex-col items-center gap-3 text-center">
          <div className="h-2 w-2 rounded-full bg-accent animate-pulse" />
          <p className="font-mono text-xs uppercase tracking-[0.18em] text-ink-muted">
            Loading LifeOS
          </p>
        </div>
      </div>
    );
  }

  if (authError && !user) {
    return (
      <div className="paper-atmosphere flex min-h-screen items-center justify-center px-4">
        <div className="w-full max-w-md rounded-lg border border-danger/30 bg-surface p-6 shadow-[var(--shadow-paper)] space-y-4">
          <div className="flex items-center gap-2 text-danger">
            <AlertCircle className="h-5 w-5 shrink-0" />
            <h2 className="font-display text-2xl text-ink">
              Backend connection error
            </h2>
          </div>
          <p className="text-sm text-ink-secondary">{authError}</p>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => void refreshUser()}
              className="rounded-md bg-accent px-4 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
            >
              Retry connection
            </button>
            <Link
              to="/login"
              className="rounded-md border border-border-strong px-4 py-2 text-xs font-medium text-ink-secondary hover:text-ink"
            >
              Go to sign in
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <>{children}</>;
}
