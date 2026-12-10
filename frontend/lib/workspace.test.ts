import { describe, expect, it, vi } from "vitest";
import { api, initials, tags, toggle } from "./workspace";

describe("workspace helpers", () => {
  it("normalizes fields entered as comma-separated tags", () => {
    expect(tags(" Python, Git, , Python ")).toEqual(["Python", "Git"]);
  });
  it("toggles persisted identifiers without mutating input", () => {
    const input = ["one"];
    expect(toggle(input, "two")).toEqual(["one", "two"]);
    expect(toggle(input, "one")).toEqual([]);
    expect(input).toEqual(["one"]);
  });
  it("generates initials from a name", () => {
    expect(initials("  Fresher   Flow AI ")).toBe("FF");
  });
});

it("shows a friendly message when the server sends a plain-text error", async () => {
  const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("Internal Server Error", { status: 500 }));
  try {
    await expect(api("test", "alerts")).rejects.toThrow("FresherFlow could not load this data.");
  } finally {
    fetchMock.mockRestore();
  }
});
