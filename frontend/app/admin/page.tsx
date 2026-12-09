"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { auth } from "../../components/signin";
import { api } from "../../lib/workspace";

type Status = Record<string, string | boolean | number | null>;
const labels: Record<string, string> = {
  database: "Database", workers_configured: "Worker broker configured", active_jobs: "Active jobs",
  inactive_jobs: "Inactive jobs", workspaces: "Workspaces", audit_events: "Audit events",
  last_job_verification: "Last successful job verification",
};
export default function AdminPage() {
  const [status, setStatus] = useState<Status>();
  const [message, setMessage] = useState("Checking session…");
  useEffect(() => {
    let current = true;
    async function load() {
      const session = (await auth?.auth.getSession())?.data.session;
      if (!session) throw new Error("Sign in with an administrator account using MFA.");
      const result = await api<Status>(session.access_token, "admin/status");
      if (current) { setStatus(result); setMessage(""); }
    }
    load().catch((error: Error) => { if (current) setMessage(error.message); });
    return () => { current = false; };
  }, []);
  return <main className="signin"><section className="panel stack sign-card">
    <Link className="text-button" href="/">Back to workspace</Link><h1>Administration</h1>
    {message && <p role="status">{message}</p>}
    {status && <dl className="stack">{Object.entries(status).map(([key, value]) =>
      <div className="row" key={key}><dt>{labels[key]}</dt><dd>{value === null ? "Unavailable" : typeof value === "boolean" ? (value ? "Yes" : "No") : value}</dd></div>)}</dl>}
  </section></main>;
}
