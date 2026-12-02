import { describe, expect, it } from "vitest";
import { resolveApiBase } from "../lib/api";

describe("resolveApiBase", () => {
  it("normalizes full URLs and bare Render service hostnames", () => {
    expect(resolveApiBase("")).toBe("/api/v1");
    expect(resolveApiBase("https://my-api.onrender.com")).toBe("https://my-api.onrender.com/api/v1");
    expect(resolveApiBase("https://my-api.onrender.com/api/v1")).toBe("https://my-api.onrender.com/api/v1");
    expect(resolveApiBase("ai-career-copilot-api")).toBe("https://ai-career-copilot-api.onrender.com/api/v1");
    expect(resolveApiBase("ai-career-copilot-api:10000")).toBe("https://ai-career-copilot-api.onrender.com/api/v1");
  });
});
