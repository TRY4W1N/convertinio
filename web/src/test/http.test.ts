import { describe, expect, it, vi, afterEach } from "vitest";

import { APIError, request } from "@/shared/api/http";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("http request error parsing", () => {
  it("reads backend error code from json responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ code: "invalid_credentials" }), {
          headers: {
            "Content-Type": "application/json",
          },
          status: 401,
          statusText: "Unauthorized",
        }),
      ),
    );

    await expect(request("/api/user/web/login")).rejects.toEqual(
      new APIError(401, "invalid_credentials"),
    );
  });

  it("falls back to legacy detail in json responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "legacy_error" }), {
          headers: {
            "Content-Type": "application/json",
          },
          status: 400,
          statusText: "Bad Request",
        }),
      ),
    );

    await expect(request("/api/legacy")).rejects.toEqual(
      new APIError(400, "legacy_error"),
    );
  });

  it("falls back to status text for non-json responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("boom", {
          headers: {
            "Content-Type": "text/plain",
          },
          status: 503,
          statusText: "Service Unavailable",
        }),
      ),
    );

    await expect(request("/api/down")).rejects.toEqual(
      new APIError(503, "Service Unavailable"),
    );
  });
});
