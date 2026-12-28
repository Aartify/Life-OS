import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  ArrowRight,
  Check,
  Send,
  Sparkles,
  X,
} from "lucide-react";
import { api, ApiError } from "../services/api";
import type {
  ConversationDetail,
  CopilotActionProposal,
  CopilotStatusResponse,
  ScheduleProposal,
} from "../types/api";

const PROMPT_SUGGESTIONS = [
  "Plan my day based on my deadlines and focus window.",
  "I am exhausted today and need two hours of rest.",
  "Break down my career goal into milestones and tasks.",
  "What should I focus on today?",
];

function fmtTime(iso: string | null): string {
  if (!iso) return "";
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(iso));
}

export function CopilotWorkspace({
  conversationId,
  onConversationCreated,
  onToast,
  compact = false,
}: {
  conversationId: string | null;
  onConversationCreated?: (id: string) => void;
  onToast: (kind: "success" | "error", text: string) => void;
  compact?: boolean;
}) {
  const [statusInfo, setStatusInfo] = useState<CopilotStatusResponse | null>(null);
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    try {
      const st = await api.copilotStatus();
      setStatusInfo(st);
      if (conversationId) {
        const conv = await api.getConversation(conversationId);
        setDetail(conv);
      } else {
        setDetail(null);
      }
    } catch (err) {
      onToast("error", err instanceof ApiError ? err.detail : "Could not load Copilot.");
    } finally {
      setLoading(false);
    }
  }, [conversationId, onToast]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const sendMessageText = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setSendError(null);
    setSending(true);
    try {
      let activeId = conversationId;
      if (!activeId) {
        const created = await api.createConversation(trimmed.slice(0, 50));
        activeId = created.id;
        onConversationCreated?.(activeId);
      }
      await api.sendCopilotMessage(activeId, trimmed);
      setInput("");
      const refreshed = await api.getConversation(activeId);
      setDetail(refreshed);
    } catch (err) {
      setSendError(
        err instanceof ApiError ? err.detail : "Failed to send message to Copilot.",
      );
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    await sendMessageText(input);
  };

  const handleApproveAction = async (proposal: CopilotActionProposal) => {
    try {
      await api.approveActionProposal(proposal.id);
      onToast("success", `Applied '${proposal.title}'.`);
      await loadWorkspace();
    } catch (err) {
      onToast("error", err instanceof ApiError ? err.detail : "Could not approve action.");
    }
  };

  const handleRejectAction = async (proposal: CopilotActionProposal) => {
    try {
      await api.rejectActionProposal(proposal.id);
      onToast("success", "Suggestion rejected.");
      await loadWorkspace();
    } catch (err) {
      onToast("error", err instanceof ApiError ? err.detail : "Could not reject action.");
    }
  };

  const handleApproveSchedule = async (proposal: ScheduleProposal) => {
    try {
      await api.approveProposal(proposal.id);
      onToast("success", "Schedule changes applied.");
      await loadWorkspace();
    } catch (err) {
      onToast("error", err instanceof ApiError ? err.detail : "Could not apply schedule.");
    }
  };

  const handleRejectSchedule = async (proposal: ScheduleProposal) => {
    try {
      await api.rejectProposal(proposal.id, "Rejected from Copilot");
      onToast("success", "Schedule proposal rejected.");
      await loadWorkspace();
    } catch (err) {
      onToast("error", err instanceof ApiError ? err.detail : "Could not reject proposal.");
    }
  };

  if (loading) {
    return <div className="h-48 rounded-lg bg-surface-subtle animate-pulse" />;
  }

  return (
    <div className="flex flex-col h-full gap-4">
      {/* Unconfigured notice — honest, zero fake responses */}
      {statusInfo && !statusInfo.configured && (
        <div className="rounded-lg border border-warning/35 bg-warning-soft p-4 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-warning">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>External LLM key required to chat</span>
          </div>
          <p className="text-xs leading-relaxed text-ink-secondary">
            {statusInfo.message} Add{" "}
            <code className="font-mono bg-surface px-1 py-0.5 rounded">
              LLM_PROVIDER=gemini
            </code>{" "}
            (or <code className="font-mono bg-surface px-1 py-0.5 rounded">openai</code> /{" "}
            <code className="font-mono bg-surface px-1 py-0.5 rounded">anthropic</code>) and{" "}
            <code className="font-mono bg-surface px-1 py-0.5 rounded">LLM_API_KEY</code> to
            your root <code className="font-mono bg-surface px-1 py-0.5 rounded">.env</code>{" "}
            file and restart the backend. All other LifeOS modules and the Adaptive
            Planner work without an API key.
          </p>
        </div>
      )}

      {/* Messages area */}
      <div
        className={`flex-1 overflow-y-auto rounded-lg border border-border bg-surface p-4 sm:p-5 shadow-[var(--shadow-paper)] space-y-4 ${
          compact ? "min-h-[320px]" : "min-h-[420px]"
        }`}
      >
        {!detail || detail.messages.length === 0 ? (
          <div className="space-y-4 py-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2 text-accent">
                <Sparkles className="h-4 w-4" />
                <span className="font-mono text-[10px] uppercase tracking-[0.16em]">
                  Context-aware assistant
                </span>
              </div>
              <p className="text-sm text-ink-secondary">
                Ask about your priorities, break down a goal, or report a schedule
                disruption. Every change requires your approval before touching your data.
              </p>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {PROMPT_SUGGESTIONS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  disabled={!statusInfo?.configured || sending}
                  onClick={() => void sendMessageText(prompt)}
                  className="rounded-md border border-border bg-canvas/70 px-3 py-2.5 text-left text-xs text-ink-secondary hover:border-accent hover:text-ink disabled:opacity-50 transition-colors"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          detail.messages.map((msg) => (
            <div
              key={msg.id}
              className={`space-y-2.5 ${
                msg.role === "user" ? "ml-auto max-w-[85%]" : "mr-auto max-w-[95%]"
              }`}
            >
              <div
                className={`rounded-lg px-4 py-3 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-accent text-[#fffdf9]"
                    : "border border-border bg-canvas/80 text-ink"
                }`}
              >
                {msg.intent && msg.role === "assistant" && (
                  <p className="mb-1 font-mono text-[10px] uppercase tracking-[0.14em] text-signal">
                    {msg.intent.replace("_", " ")}
                  </p>
                )}
                <p className="whitespace-pre-wrap">{msg.content}</p>
              </div>

              {/* Action proposals (tasks / goal breakdowns) */}
              {msg.action_proposals.map((prop) => (
                <div
                  key={prop.id}
                  className="rounded-lg border border-accent/30 bg-surface p-4 space-y-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-accent">
                      {prop.action_type.replace("_", " ")}
                    </span>
                    <span className="font-mono text-[10px] uppercase text-ink-muted">
                      {prop.status}
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-ink">{prop.title}</p>

                  {prop.payload.milestones && prop.payload.milestones.length > 0 && (
                    <div className="text-xs text-ink-secondary">
                      <span className="font-medium text-ink">Milestones:</span>{" "}
                      {prop.payload.milestones.join(" → ")}
                    </div>
                  )}

                  {prop.payload.tasks && prop.payload.tasks.length > 0 && (
                    <ul className="space-y-1 text-xs text-ink-secondary">
                      {prop.payload.tasks.map((t, idx) => (
                        <li key={idx}>
                          • <span className="text-ink font-medium">{t.title}</span>{" "}
                          {t.estimated_duration_minutes
                            ? `(${t.estimated_duration_minutes}m)`
                            : ""}
                        </li>
                      ))}
                    </ul>
                  )}

                  {prop.status === "pending" && (
                    <div className="flex gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => void handleApproveAction(prop)}
                        className="inline-flex items-center gap-1 rounded bg-accent px-3 py-1.5 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
                      >
                        <Check className="h-3.5 w-3.5" />
                        <span>Approve &amp; create</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleRejectAction(prop)}
                        className="inline-flex items-center gap-1 rounded border border-danger/35 px-3 py-1.5 text-xs font-medium text-danger hover:bg-danger-soft"
                      >
                        <X className="h-3.5 w-3.5" />
                        <span>Reject</span>
                      </button>
                    </div>
                  )}
                </div>
              ))}

              {/* Linked Adaptive Engine schedule proposal */}
              {msg.schedule_proposal && (
                <div className="rounded-lg border border-signal/35 bg-surface p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-signal">
                      Adaptive Engine Proposal
                    </span>
                    <span className="font-mono text-[10px] uppercase text-ink-muted">
                      {msg.schedule_proposal.status}
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-ink">
                    {msg.schedule_proposal.summary}
                  </p>
                  <ul className="space-y-1.5 text-xs text-ink-secondary">
                    {msg.schedule_proposal.changes.map((c) => (
                      <li key={c.id} className="flex flex-wrap items-center gap-1.5">
                        <span className="font-medium text-ink">{c.title}:</span>
                        {c.original_start && (
                          <>
                            <span className="line-through text-ink-muted">
                              {fmtTime(c.original_start)}
                            </span>
                            <ArrowRight className="h-3 w-3" />
                          </>
                        )}
                        <span className="font-mono text-ink">
                          {c.proposed_start ? fmtTime(c.proposed_start) : "Deferred"}
                        </span>
                      </li>
                    ))}
                  </ul>
                  {msg.schedule_proposal.status === "pending" && (
                    <div className="flex gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => void handleApproveSchedule(msg.schedule_proposal!)}
                        className="inline-flex items-center gap-1 rounded bg-accent px-3 py-1.5 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
                      >
                        <Check className="h-3.5 w-3.5" />
                        <span>Approve schedule</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleRejectSchedule(msg.schedule_proposal!)}
                        className="inline-flex items-center gap-1 rounded border border-danger/35 px-3 py-1.5 text-xs font-medium text-danger hover:bg-danger-soft"
                      >
                        <X className="h-3.5 w-3.5" />
                        <span>Reject</span>
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {sendError && (
        <p className="rounded-md border border-danger/25 bg-danger-soft px-3 py-2 text-xs text-danger">
          {sendError}
        </p>
      )}

      {/* Composer */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={!statusInfo?.configured || sending}
          placeholder={
            statusInfo?.configured
              ? "Ask LifeOS Copilot anything..."
              : "Configure LLM_API_KEY in .env to enable chat"
          }
          className="flex-1 rounded-md border border-border-strong bg-surface px-3.5 py-2.5 text-sm text-ink outline-none focus:border-accent disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={!statusInfo?.configured || sending || !input.trim()}
          className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2.5 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          <span>{sending ? "Thinking..." : "Send"}</span>
        </button>
      </form>
    </div>
  );
}
