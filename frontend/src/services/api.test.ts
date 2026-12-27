import { beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";

describe("API client configuration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("sends requests to the deployed LifeOS backend with cookie credentials", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "ok",
          service: "LifeOS",
          environment: "production",
          database: "connected",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    await api.health();

    expect(fetchMock).toHaveBeenCalledWith(
      "https://life-os-ijdy.vercel.app/api/v1/health",
      expect.objectContaining({ credentials: "include" }),
    );
  });
});
