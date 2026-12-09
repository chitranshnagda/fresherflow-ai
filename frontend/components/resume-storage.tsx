"use client";

import { useState } from "react";
import { auth } from "./signin";
import { Button } from "./ui";

export function ResumeStorage() {
  const [message, setMessage] = useState("");
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  if (!auth) return null;

  async function run(action: "upload" | "open" | "delete", file?: File) {
    setBusy(true);
    setMessage("");
    setUrl("");
    try {
      if (!auth) return;
      const { data } = await auth.auth.getSession();
      const user = data.session?.user;
      if (!user) throw new Error("Sign in to access private résumé storage.");
      const path = `${user.id}/resume.pdf`;
      const bucket = auth.storage.from("fresherflow-resumes");
      if (action === "upload") {
        if (!file || file.type !== "application/pdf" || file.size > 5 * 1024 * 1024 ||
            await file.slice(0, 5).text() !== "%PDF-") {
          throw new Error("Select a PDF file no larger than 5 MB.");
        }
        const result = await bucket.upload(path, file, { upsert: true, contentType: "application/pdf" });
        if (result.error) throw result.error;
        setMessage("Private résumé PDF saved.");
      } else if (action === "open") {
        const result = await bucket.createSignedUrl(path, 60, { download: "resume.pdf" });
        if (result.error) throw result.error;
        setUrl(result.data.signedUrl);
      } else {
        const result = await bucket.remove([path]);
        if (result.error) throw result.error;
        setMessage("Private résumé PDF removed.");
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Private résumé storage is unavailable.");
    } finally {
      setBusy(false);
    }
  }

  return <section className="stack">
    <h3>Private résumé PDF</h3>
    <p className="muted">Upload a PDF up to 5 MB. It is stored in your account and is separate from the text used for analysis.</p>
    <form className="actions" onSubmit={(event) => {
      event.preventDefault();
      const data = new FormData(event.currentTarget).get("pdf");
      if (data instanceof File) void run("upload", data);
    }}>
      <label>Résumé PDF<input type="file" name="pdf" accept="application/pdf,.pdf" required /></label>
      <Button type="submit" disabled={busy}>Save or replace PDF</Button>
    </form>
    <div className="actions">
      <Button type="button" disabled={busy} onClick={() => run("open")}>Create download link</Button>
      <Button type="button" disabled={busy} onClick={() => {
        if (window.confirm("Permanently remove your uploaded résumé PDF?")) void run("delete");
      }}>Remove PDF</Button>
    </div>
    {url && <a className="text-button" href={url} rel="noreferrer">Download PDF (link valid for 60 seconds)</a>}
    {message && <p role="status">{message}</p>}
  </section>;
}
