export type Profile = {
  name: string; education: string; graduation: number | null; locations: string[];
  skills: string[]; annual_ctc: number; stipend: number; interests: string[]; placement: boolean; resume: string;
};
export type Search = { query: string; location: string; kind: string; mode: string; recommended: boolean; category: string };
export type Application = { job_id: string; stage: string; notes: string };
export type Workspace = {
  profile: Profile; saved: string[]; searches: Search[]; applications: Application[];
  blacklist: string[]; progress: string[];
};
export type Job = {
  id: string; title: string; company: string; location: string; mode: string; kind: string;
  source: string; url: string; posted: string | null; verified: string; description: string; skills: string[];
  salary: number | null; currency: string | null; period: string | null; eligibility: string;
  category: string; demo: boolean; active: boolean; deadline: string | null;
  match: { score: number | null; reasons: string[]; matched: string[]; missing: string[] };
};
export const emptySearch: Search = { query: "", location: "", kind: "", mode: "", recommended: false, category: "" };
export const emptyProfile: Profile = {
  name: "", education: "", graduation: null, locations: [], skills: [], annual_ctc: 0,
  stipend: 0, interests: [], placement: false, resume: "",
};
export function tags(value: string) {
  return [...new Set(value.split(",").map((item) => item.trim()).filter(Boolean))];
}
export function toggle<T>(values: T[], value: T) {
  return values.includes(value) ? values.filter((item) => item !== value) : [...values, value];
}
export function initials(value: string) {
  return value.trim().split(/\s+/).slice(0, 2).map((part) => part[0] ?? "").join("").toUpperCase();
}
export async function api<T>(token: string, path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, {
    ...options,
    headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json", ...options.headers },
  });
  if (response.status === 204) return undefined as T;
  if (!response.ok) {
    if (response.status >= 500 && response.status !== 503) {
      throw new Error("FresherFlow could not load this data. Try again in a moment.");
    }
    const error = await response.json().catch(() => null);
    throw new Error(typeof error?.detail === "string" ? error.detail : "The request could not be completed. Try again.");
  }
  return response.json();
}
export function download(name: string, content: string, type = "text/plain") {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
