"use client";

import { createClient } from "@supabase/supabase-js";
import { ArrowRight, Sprout } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "./ui";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
export const auth = url && key ? createClient(url, key) : null;

export function SignIn() {
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [sent, setSent] = useState(false);
  const [cooldown, setCooldown] = useState(false);
  useEffect(() => {
    if (!cooldown) return;
    const timer = window.setTimeout(() => setCooldown(false), 60_000);
    return () => window.clearTimeout(timer);
  }, [cooldown]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function send() {
    if (!auth || busy || cooldown) return;
    setBusy(true);
    try {
      const { error } = await auth.auth.signInWithOtp({ email: email.trim() });
      if (error) throw error;
      setOtp("");
      setSent(true);
      setCooldown(true);
      setMessage("Check your email for the verification code.");
    } catch (error) {
      setMessage((error as Error).message);
    } finally { setBusy(false); }
  }
  return <main className="signin"><section className="panel sign-card">
    <div className="brand-mark"><Sprout size={23} /></div><h1>Start your career journey.</h1>
    <p className="muted">Discover early-career roles and build a plan for your first job.</p>
    {auth ? <form onSubmit={async (event) => {
      event.preventDefault();
      if (busy) return;
      if (!sent) { await send(); return; }
      setBusy(true);
      try {
        const { error } = await auth!.auth.verifyOtp({ email: email.trim(), token: otp, type: "email" });
        if (error) throw error;
      } catch (error) { setMessage((error as Error).message); }
      finally { setBusy(false); }
    }}>
      <label>Email<input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required disabled={sent} /></label>
      {sent && <label>Verification code<input inputMode="numeric" pattern="[0-9]{6,10}" autoComplete="one-time-code" autoFocus value={otp} onChange={(event) => setOtp(event.target.value.replace(/[^0-9]/g, "").slice(0, 10))} required /></label>}
      <Button className="primary" disabled={busy || (!sent && cooldown)}>{sent ? "Verify code" : "Send email code"}<ArrowRight size={16} /></Button>
      {sent && <Button type="button" disabled={busy || cooldown} onClick={send}>Resend code</Button>}
      {sent && <Button type="button" disabled={busy} onClick={() => {
        setSent(false);
        setOtp("");
        setMessage("");
      }}>Change email</Button>}
      <Button type="button" disabled={busy} onClick={async () => {
        const { error } = await auth!.auth.signInWithOAuth({ provider: "google", options: { redirectTo: window.location.origin } });
        if (error) setMessage(error.message);
      }}>Continue with Google</Button>
    </form> : <p role="status">Sign-in requires a configured Supabase project.</p>}
    {message && <p role="status">{message}</p>}
  </section></main>;
}
