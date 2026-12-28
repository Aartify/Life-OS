import { useCallback, useEffect, useState } from "react";
import { MessageSquare, Plus, Trash2 } from "lucide-react";
import { CopilotWorkspace } from "../../components/CopilotWorkspace";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { api, ApiError } from "../../services/api";
import type { Conversation } from "../../types/api";

export function CopilotPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = useCallback((kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3500);
  }, []);

  const loadConversations = useCallback(async () => {
    try {
      const list = await api.listConversations();
      setConversations(list);
      setActiveId((prev) =>
        prev && list.some((c) => c.id === prev) ? prev : list[0]?.id ?? null,
      );
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Failed to load threads.");
    }
  }, [pushToast]);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  const handleNewChat = async () => {
    const created = await api.createConversation("New conversation");
    setActiveId(created.id);
    await loadConversations();
  };

  return (
    <div className="space-y-6">
      <header className="reveal reveal-1 border-b border-border pb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
            Context-grounded assistant
          </p>
          <h1 className="font-display text-4xl sm:text-5xl text-ink">
            AI <span className="italic">Copilot</span>
          </h1>
          <p className="text-[15px] text-ink-secondary">
            Natural-language planning, goal breakdowns, and adaptive replanning with explicit approval gates.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void handleNewChat()}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover"
        >
          <Plus className="h-4 w-4" />
          <span>New conversation</span>
        </button>
      </header>

      <div className="reveal reveal-2 grid gap-6 lg:grid-cols-12">
        <aside className="lg:col-span-4 rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden h-fit">
          <div className="border-b border-border px-4 py-3">
            <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
              Conversations ({conversations.length})
            </p>
          </div>
          {conversations.length === 0 ? (
            <p className="p-4 text-xs text-ink-muted">No conversations yet.</p>
          ) : (
            <ul className="divide-y divide-border/70">
              {conversations.map((conv) => (
                <li
                  key={conv.id}
                  className={`flex items-center justify-between gap-2 px-4 py-3 ${
                    conv.id === activeId ? "bg-accent-soft/75" : "hover:bg-canvas/70"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setActiveId(conv.id)}
                    className="flex items-center gap-2 text-left min-w-0 flex-1"
                  >
                    <MessageSquare className="h-3.5 w-3.5 text-ink-muted shrink-0" />
                    <span className="truncate text-sm font-medium text-ink">
                      {conv.title}
                    </span>
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await api.deleteConversation(conv.id);
                      await loadConversations();
                    }}
                    className="text-ink-muted hover:text-danger"
                    aria-label={`Delete ${conv.title}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>

        <div className="lg:col-span-8">
          <CopilotWorkspace
            conversationId={activeId}
            onConversationCreated={(id) => {
              setActiveId(id);
              void loadConversations();
            }}
            onToast={pushToast}
          />
        </div>
      </div>

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
