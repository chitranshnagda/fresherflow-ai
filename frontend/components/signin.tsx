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

export function Authenticator({ backup = false }: { backup?: boolean }) {
  const [choices, setChoices] = useState<{ id: string; friendly_name?: string }[]>([]);
  const [recovering, setRecovering] = useState(false);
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
        if (existing && !backup) {
          setChoices(factors.data.totp);
          setRecovering(checkReset);
          setFactor(existing.id);

          return;
        }
        const enrolled = await mfa.enroll({ factorType: "totp", issuer: "FresherFlow", ...(backup ? { friendlyName: "Backup " + new Date().toISOString() } : {}) });
        if (enrolled.error) throw enrolled.error;
        setCode("");
        setSetup(enrolled.data.totp);
        setFactor(enrolled.data.id);
      } else {
        const verified = await mfa.challengeAndVerify({ factorId: factor, code });
        if (verified.error) throw verified.error;
        if (backup) {
          setSetup(undefined);
          setFactor("");
          setCode("");
          setMessage("Backup authenticator verified. You can choose it at your next sign-in.");
        }
      }
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }
  const Container = backup ? "section" : "main";
  return <Container className={backup ? "panel stack" : "signin"}><section className="panel sign-card">
    <h2>{backup ? "Backup authenticator" : "Verify your sign-in"}</h2>
    {backup && !setup && <p>Link a second authenticator on another device or in a password manager. You can use it if you lose your primary authenticator.</p>}
    {recovering && <p>Choose a linked backup below if you have one. If you saved your setup key, open Google Authenticator, tap + → Enter a setup key, select Time based, then enter its six-digit code here. If another browser is still signed in and verified, open My profile there to link a backup authenticator.</p>}
    {setup && <><p>Scan this QR code in your authenticator app, or enter the setup key manually.</p>
      {/* Supabase supplies a local SVG data URI. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={setup.qr_code} width={200} height={200} alt="Authenticator setup QR code" />
      <p>Save the setup key in your password manager so you can restore this entry yourself.</p><details><summary>Show setup key</summary><code>{setup.secret}</code></details></>}
    <form onSubmit={event => { event.preventDefault(); void submit(); }}>
      {choices.length > 1 && <label>Authenticator<select value={factor} onChange={event => { setFactor(event.target.value); setCode(""); }}>
        {choices.map((item, index) => <option key={item.id} value={item.id}>{item.friendly_name || ("Authenticator " + (index + 1))}</option>)}
      </select></label>}
      {factor && <label>Six-digit authenticator code<input autoFocus inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={event => setCode(event.target.value)} required /></label>}
      <Button className="primary" disabled={busy}>{factor ? "Verify code" : backup ? "Add backup authenticator" : "Continue with authenticator"}</Button>
      {!backup && !setup && <Button type="button" disabled={busy} onClick={() => void submit(true)}>Add authenticator again</Button>}
      {!backup && <Button type="button" disabled={busy} onClick={() => auth?.auth.signOut()}>Sign out</Button>}
    </form>
    {message && <p role="alert">{message}</p>}
  </section></Container>;
}
