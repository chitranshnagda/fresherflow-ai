import { describe, expect, it } from "vitest";
import { initials, tags, toggle } from "./workspace";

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
