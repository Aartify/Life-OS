import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, AlertCircle } from "lucide-react";
import { AuthBrandPanel } from "../../components/AuthBrandPanel";
import { useAuth } from "../../hooks/useAuth";
import { ApiError } from "../../services/api";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.detail
          : "Unable to sign in right now. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-canvas">
      <AuthBrandPanel />

      <main className="paper-atmosphere flex flex-1 flex-col items-center justify-center px-6 py-12">
        <div className="w-full max-w-[400px] space-y-8">
          <div className="flex items-center gap-2.5 lg:hidden">
            <span className="flex h-8 w-8 items-center justify-center rounded-sm bg-accent font-display text-lg italic text-[#fffdf9]">
              L
            </span>
            <span className="font-display text-2xl text-ink">LifeOS</span>
          </div>

          <div className="reveal reveal-1 space-y-2">
            <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
              Welcome back
            </p>
            <h2 className="font-display text-4xl leading-tight text-ink">
              Sign in to your <span className="italic">desk</span>
            </h2>
            <p className="text-sm text-ink-secondary">
              Pick up where your schedule and goals left off.
            </p>
          </div>

          <form
            onSubmit={handleSubmit}
            className="reveal reveal-2 rounded-lg border border-border bg-surface p-6 sm:p-7 shadow-[var(--shadow-paper)] space-y-4"
          >
            {error && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-md border border-danger/25 bg-danger-soft px-3 py-2.5 text-sm text-danger"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div className="space-y-1.5">
              <label
                htmlFor="login-email"
                className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
              >
                Email
              </label>
              <input
                id="login-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted/70 outline-none focus:border-accent focus:ring-2 focus:ring-accent/15 transition"
              />
            </div>

            <div className="space-y-1.5">
              <label
                htmlFor="login-password"
                className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
              >
                Password
              </label>
              <input
                id="login-password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted/70 outline-none focus:border-accent focus:ring-2 focus:ring-accent/15 transition"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="mt-2 flex w-full items-center justify-center gap-2 rounded-md bg-accent px-4 py-2.5 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60 transition-colors"
            >
              <span>{submitting ? "Signing in..." : "Sign in"}</span>
              {!submitting && <ArrowRight className="h-4 w-4" />}
            </button>
          </form>

          <p className="reveal reveal-3 text-center text-sm text-ink-secondary">
            New to LifeOS?{" "}
            <Link
              to="/register"
              className="font-medium text-accent underline decoration-accent/30 underline-offset-4 hover:decoration-accent"
            >
              Create an account
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
