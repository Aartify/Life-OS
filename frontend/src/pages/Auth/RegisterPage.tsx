import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, AlertCircle } from "lucide-react";
import { AuthBrandPanel } from "../../components/AuthBrandPanel";
import { useAuth } from "../../hooks/useAuth";
import { ApiError } from "../../services/api";

function detectTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [timezone] = useState<string>(detectTimezone);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: fullName,
        email,
        password,
        timezone,
      });
      navigate("/", { replace: true });
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.detail
          : "Unable to create your account right now. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-canvas">
      <AuthBrandPanel />

      <main className="paper-atmosphere flex flex-1 flex-col items-center justify-center px-6 py-12">
        <div className="w-full max-w-[420px] space-y-8">
          <div className="flex items-center gap-2.5 lg:hidden">
            <span className="flex h-8 w-8 items-center justify-center rounded-sm bg-accent font-display text-lg italic text-[#fffdf9]">
              L
            </span>
            <span className="font-display text-2xl text-ink">LifeOS</span>
          </div>

          <div className="reveal reveal-1 space-y-2">
            <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
              Start fresh
            </p>
            <h2 className="font-display text-4xl leading-tight text-ink">
              Build your personal <span className="italic">system</span>
            </h2>
            <p className="text-sm text-ink-secondary">
              Your workspace is private and scoped exclusively to your account.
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
                htmlFor="reg-name"
                className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
              >
                Full name
              </label>
              <input
                id="reg-name"
                type="text"
                required
                autoComplete="name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Asha Patel"
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted/70 outline-none focus:border-accent focus:ring-2 focus:ring-accent/15 transition"
              />
            </div>

            <div className="space-y-1.5">
              <label
                htmlFor="reg-email"
                className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
              >
                Email
              </label>
              <input
                id="reg-email"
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
                htmlFor="reg-password"
                className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
              >
                Password
              </label>
              <input
                id="reg-password"
                type="password"
                required
                minLength={8}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters"
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted/70 outline-none focus:border-accent focus:ring-2 focus:ring-accent/15 transition"
              />
            </div>

            <div className="flex items-center justify-between rounded-md bg-surface-subtle/80 px-3 py-2 text-xs text-ink-secondary">
              <span>Detected timezone</span>
              <span className="font-mono text-[11px] text-ink">{timezone}</span>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="mt-2 flex w-full items-center justify-center gap-2 rounded-md bg-accent px-4 py-2.5 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60 transition-colors"
            >
              <span>{submitting ? "Creating account..." : "Create account"}</span>
              {!submitting && <ArrowRight className="h-4 w-4" />}
            </button>
          </form>

          <p className="reveal reveal-3 text-center text-sm text-ink-secondary">
            Already have an account?{" "}
            <Link
              to="/login"
              className="font-medium text-accent underline decoration-accent/30 underline-offset-4 hover:decoration-accent"
            >
              Sign in
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
