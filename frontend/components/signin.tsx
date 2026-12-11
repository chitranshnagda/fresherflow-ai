"use client";

import { createClient } from "@supabase/supabase-js";
import { Sprout } from "lucide-react";
import { useState } from "react";
import { Button } from "./ui";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
export const auth = url && key ? createClient(url, key) : null;

export function loginStage(token: string): "google" | "authenticator" | "ready" {
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    const methods = (payload.amr ?? []).map((entry: { method: string }) => entry.method);
    if (!methods.includes("oauth") || !payload.app_metadata?.providers?.includes("google")) return "google";
    return payload.aal === "aal2" && (methods.includes("totp") || methods.includes("mfa/totp")) ? "ready" : "authenticator";
  } catch { return "google"; }
}

export function SignIn() {
  const [message, setMessage] = useState("");
  return <main className="signin"><section className="panel sign-card">
    <div className="brand-mark"><Sprout size={23} /></div><h1>Start your career journey.</h1>
    <p>Sign in with Google, then verify with your authenticator app.</p>
    <Button className="primary" disabled={!auth} onClick={async () => {
      const { error } = await auth!.auth.signInWithOAuth({ provider: "google", options: { redirectTo: window.location.origin } });
      if (error) setMessage(error.message);
    }}>Continue with Google</Button>
    {message && <p role="alert">{message}</p>}
  </section></main>;
}

export function Authenticator() {
  const [factor, setFactor] = useState("");
  const [setup, setSetup] = useState<{ qr_code: string; secret: string }>();
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function submit(checkReset = false) {
    if (!auth || busy) return;
    setBusy(true);
    setMessage("");
    try {
      const mfa = auth.auth.mfa;
      if (!factor || checkReset) {
        const factors = await mfa.listFactors();
        if (factors.error) throw factors.error;
        const existing = factors.data.totp[0];
        if (existing) {
          setFactor(existing.id);
          if (checkReset) setMessage("Your previous authenticator is still linked. Ask the workspace administrator to reset it after verifying your identity.");
          return;
        }
        const enrolled = await mfa.enroll({ factorType: "totp", issuer: "FresherFlow" });
        if (enrolled.error) throw enrolled.error;
        setCode("");
        setSetup(enrolled.data.totp);
        setFactor(enrolled.data.id);
      } else {
        const verified = await mfa.challengeAndVerify({ factorId: factor, code });
        if (verified.error) throw verified.error;
      }
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }
  return <main className="signin"><section className="panel sign-card">
    <h1>Verify your sign-in</h1>
    {setup && <><p>Scan this QR code in your authenticator app, or enter the setup key manually.</p>
      {/* Supabase supplies a local SVG data URI. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={setup.qr_code} width={200} height={200} alt="Authenticator setup QR code" />
      <details><summary>Show setup key</summary><code>{setup.secret}</code></details></>}
    <form onSubmit={event => { event.preventDefault(); void submit(); }}>
      {factor && <label>Six-digit authenticator code<input autoFocus inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={event => setCode(event.target.value)} required /></label>}
      <Button className="primary" disabled={busy}>{factor ? "Verify code" : "Continue with authenticator"}</Button>
      <Button type="button" disabled={busy} onClick={() => auth?.auth.signOut()}>Sign out</Button>
    </form>
    {!setup && <details>
      <summary>Add my authenticator again</summary>
      <p>If you saved your setup key, enter it in your authenticator app and use the new code. If you lost the key, ask the workspace administrator to verify your identity and reset your authenticator.</p>
      <p>After the reset, select the button below to get a new QR code.</p>
      <Button type="button" disabled={busy} onClick={() => void submit(true)}>Check reset and add authenticator</Button>
    </details>}
    {message && <p role="alert">{message}</p>}
  </section></main>;
}
