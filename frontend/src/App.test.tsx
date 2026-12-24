import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import App from "./App";

describe("LifeOS App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.history.pushState({}, "", "/");
  });

  it("redirects unauthenticated visitors to the login screen", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Authentication required." }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
    });
    expect(screen.getByText(/your system adapts/i)).toBeInTheDocument();
  });

  it("renders dashboard priorities and habits for an authenticated user", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url =
        typeof input === "string"
          ? input
          : input instanceof URL
            ? input.toString()
            : input.url;
      if (url.endsWith("/users/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "u1",
              email: "asha@example.com",
              full_name: "Asha Patel",
              is_active: true,
              created_at: "2026-12-24T00:00:00Z",
              updated_at: "2026-12-24T00:00:00Z",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          ),
        );
      }
      if (url.endsWith("/health")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "ok",
              service: "LifeOS",
              environment: "development",
              database: "connected",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          ),
        );
      }
      if (url.endsWith("/dashboard/summary")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              today_date: "2026-12-24",
              today_schedule: [],
              upcoming_events: [],
              top_priorities: [
                {
                  id: "t1",
                  user_id: "u1",
                  life_area_id: null,
                  project_id: null,
                  milestone_id: null,
                  title: "Practice Java streams",
                  description: null,
                  priority: "high",
                  status: "not_started",
                  start_date: null,
                  due_date: "2026-12-25",
                  estimated_duration_minutes: 60,
                  actual_duration_minutes: null,
                  scheduled_start: null,
                  scheduled_end: null,
                  recurrence_rule: "none",
                  postpone_count: 0,
                  completed_at: null,
                  created_at: "2026-12-24T00:00:00Z",
                  updated_at: "2026-12-24T00:00:00Z",
                  dependency_ids: [],
                  blocked_by_count: 0,
                },
              ],
              overdue_tasks: [],
              pending_tasks: [],
              goals: [],
              projects: [],
              habits: [],
              daily_progress: {
                tasks_completed_today: 1,
                tasks_due_today: 2,
                overdue_count: 0,
                pending_count: 1,
                scheduled_minutes_today: 90,
                habits_completed_today: 0,
                habits_total_active: 0,
              },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          ),
        );
      }
      if (url.includes("/life-areas")) {
        return Promise.resolve(
          new Response(JSON.stringify([]), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          }),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({}), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Practice Java streams")).toBeInTheDocument();
    });
    expect(
      screen.getByRole("heading", { level: 1, name: /asha/i }),
    ).toBeInTheDocument();
  });
});
