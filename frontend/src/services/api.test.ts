import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";

describe("API client configuration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("uses relative /api/v1 by default for Vite proxy and same-origin deployments", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "");
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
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

    await api.health();

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/health",
      expect.objectContaining({ credentials: "include" }),
    );
  });

  it("uses configured VITE_API_BASE_URL when set for separate backend deployments", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "https://life-os-ijdy.vercel.app");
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

  it("normalizes bare hostnames from Render Blueprint fromService into HTTPS /api/v1 URLs", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "lifeos-api.onrender.com");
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
      "https://lifeos-api.onrender.com/api/v1/health",
      expect.objectContaining({ credentials: "include" }),
    );
  });
});
