"use client";

import { BookOpen, Download, FileText, ShieldCheck, Sparkles, Target } from "lucide-react";
import { useEffect, useState } from "react";
import { api, download, tags, toggle } from "../lib/workspace";
import type { Job, Profile, Workspace } from "../lib/workspace";
import { Button } from "./ui";
import { InterviewPractice } from "./interview-practice";
import { ResumeStorage } from "./resume-storage";

export function ProfileForm({ profile, busy, onSave, onBlacklist, onExport, onDelete, onSignOut }: {
  profile: Profile; busy: boolean; onSave: (profile: Profile) => void; onBlacklist: () => void;
  onExport: () => void; onDelete: () => void; onSignOut?: () => void;
}) {
  return <><form className="panel stack" onSubmit={(event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? "");
    onSave({
      ...profile, name: value("name"), education: value("education"), graduation: Number(value("graduation")) || null,
      skills: tags(value("skills")), locations: tags(value("locations")), annual_ctc: Number(value("annual")),
      stipend: Number(value("stipend")), interests: form.getAll("interest").map(String), placement: form.has("placement"),
    });
  }}>
    <h2>Education and preferences</h2>
    <div className="form-grid">
      <label>Name<input name="name" defaultValue={profile.name} maxLength={120} /></label>
      <label>Education<input name="education" defaultValue={profile.education} placeholder="Degree or program" maxLength={120} /></label>
      <label>Graduation year<input name="graduation" type="number" min="1950" max="2100" defaultValue={profile.graduation ?? ""} /></label>
      <label>Preferred locations<input name="locations" defaultValue={profile.locations.join(", ")} placeholder="Bengaluru, Pune, Remote" /></label>
      <label>Minimum annual CTC (₹)<input name="annual" type="number" min="0" max="100000000" defaultValue={profile.annual_ctc} /></label>
      <label>Minimum monthly internship stipend (₹)<input name="stipend" type="number" min="0" max="100000000" defaultValue={profile.stipend} /></label>
    </div>
    <label>Skills, separated by commas<input name="skills" defaultValue={profile.skills.join(", ")} placeholder="Python, SQL, Figma" /></label>
    <div className="actions">{["Full-time", "Internship"].map((interest) => <label className="check" key={interest}><input type="checkbox" name="interest" value={interest} defaultChecked={profile.interests.includes(interest)} />{interest}</label>)}
      <label className="check"><input type="checkbox" name="placement" defaultChecked={profile.placement} />Final-year placement preference</label></div>
    <Button className="primary" disabled={busy}>Save profile</Button>
  </form><section className="panel stack secondary-panel"><h2>Workspace controls</h2><div className="actions"><Button onClick={onBlacklist}>Blocked companies</Button><Button onClick={onExport}><Download size={16} /> Export data</Button><Button className="danger" onClick={onDelete}>Delete workspace data</Button>{onSignOut && <Button onClick={onSignOut}>Sign out</Button>}</div></section></>;
}

const tools = [
  { id: "skills", title: "Skill gap", icon: Target },
  { id: "resume", title: "Resume studio", icon: FileText },
  { id: "assistant", title: "AI assistant", icon: Sparkles },
  { id: "interview", title: "Interview practice", icon: BookOpen },
  { id: "risk", title: "Link risk", icon: ShieldCheck },
] as const;

export function Career({ token, jobs, workspace, busy, onSave }: {
  token: string; jobs: Job[]; workspace: Workspace; busy: boolean;
  onSave: (workspace: Workspace, success?: string) => void;
}) {
  const [tool, setTool] = useState<(typeof tools)[number]["id"]>("skills");
  const [chosen, setChosen] = useState("");
  const [resume, setResume] = useState(workspace.profile.resume);
  const [output, setOutput] = useState("");
  const [pending, setPending] = useState(false);
  const job = jobs.find((item) => item.id === chosen) ?? jobs[0];

  async function run(path: string, payload: unknown) {
    setPending(true); setOutput("");
    try {
      const result = await api<{ text?: string; flags?: string[]; scope?: string; skills?: string[]; headings?: string[] }>(token, path, { method: "POST", body: JSON.stringify(payload) });
      if (result.skills && result.headings) {
        setOutput(`Skills found: ${result.skills.join(", ") || "None"}
Sections found: ${result.headings.join(", ") || "None"}`);
        return;
      }
      setOutput(result.text ?? [result.flags?.length ? result.flags.join("\n") : "No listed URL risk indicators found.", result.scope].filter(Boolean).join("\n\n"));
    } catch (error) { setOutput((error as Error).message); }
    finally { setPending(false); }
  }

  return <><nav className="tool-nav" aria-label="Career toolkit">{tools.map(({ id, title, icon: Icon }) => <Button key={id} aria-pressed={tool === id} onClick={() => { setTool(id); setOutput(""); }} disabled={pending}><Icon size={17} />{title}</Button>)}</nav>
    <section className="panel stack">
      {(tool === "skills" || tool === "assistant") && <label>Target role<select value={job?.id ?? ""} onChange={(event) => setChosen(event.target.value)}>
        {!jobs.length && <option value="">No roles available</option>}{jobs.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>}
      {tool === "skills" && <><h2>Skills and learning plan</h2>{job ? <>
        <p className="muted">Matched skills: {job.match.matched.join(", ") || "Add skills in your profile to compare."}</p>
        {job.match.missing.length ? <ol className="roadmap">{job.match.missing.map((skill) => {
          const key = `${job.id}:${skill}`;
          return <li key={key}><label className="check"><input type="checkbox" checked={workspace.progress.includes(key)} disabled={busy} onChange={() => onSave({ ...workspace, progress: toggle(workspace.progress, key) })} /><span><strong>Practice {skill}</strong><br /><small>Complete an introductory lesson and create a small example you can explain in an interview.</small></span></label></li>;
        })}</ol> : <p>All listed role skills are in your profile.</p>}</> : <p>No role is available to compare.</p>}</>}
      {tool === "resume" && <><h2>Resume studio</h2><label>Resume text<textarea rows={12} maxLength={12000} value={resume} onChange={(event) => setResume(event.target.value)} placeholder={"Education\nProjects\nExperience\nSkills"} /></label><div className="actions">
        <Button className="primary" disabled={busy} onClick={() => onSave({ ...workspace, profile: { ...workspace.profile, resume } })}>Save resume</Button>
        <Button disabled={!resume.trim() || pending} onClick={() => run("resume/analyze", { text: resume })}>Analyze text</Button>
        <Button disabled={!resume.trim()} onClick={() => download("resume.txt", resume)}><Download size={16} /> Export text</Button>
        <Button disabled={!resume.trim()} onClick={() => window.print()}>Print / Save PDF</Button>
        <Button disabled={!resume.trim() || pending} onClick={() => run("ai", { action: "resume", prompt: resume.slice(0, 4000) })}>Suggest improvements</Button></div><article className="print-resume">{resume}</article><ResumeStorage /></>}
      {tool === "interview" && <InterviewPractice />}
      {(tool === "assistant" || tool === "interview") && <form className="stack" onSubmit={(event) => {
        event.preventDefault(); const form = new FormData(event.currentTarget);
        void run("ai", { action: form.get("action"), prompt: [form.get("category"), form.get("prompt")].filter(Boolean).join(": "), job_id: job?.id });
      }}>
        <h2>{tool === "assistant" ? "Career assistant" : "Text interview practice"}</h2>
        <label>Task<select name="action" key={tool}>{tool === "assistant" ? <><option value="career">Career advice</option><option value="cover">Job-specific cover letter</option></> : <><option value="interview">Generate a question</option><option value="feedback">Evaluate my answer</option></>}</select></label>
        {tool === "interview" && <label>Interview category<select name="category">{["Technical", "HR", "Aptitude", "Coding"].map((type) => <option key={type}>{type}</option>)}</select></label>}
        <label>{tool === "assistant" ? "What would you like help with?" : "Topic or answer"}<textarea name="prompt" maxLength={3900} rows={5} /></label>
        <p className="muted">Generating sends the relevant profile text and your request to the configured model provider.</p><Button className="primary" disabled={pending}><Sparkles size={16} /> Generate</Button>
      </form>}
      {tool === "risk" && <form className="stack" onSubmit={(event) => {
        event.preventDefault(); void run("link-risk", { url: new FormData(event.currentTarget).get("url") });
      }}><h2>Analyze an application link</h2><p className="muted">Checks the URL structure without visiting the destination.</p><label>Application URL<input name="url" type="url" maxLength={2083} required placeholder="https://careers.example.com/role" /></label><Button className="primary" disabled={pending}>Check link</Button></form>}
      {pending && <p role="status">Working…</p>}
      {output && <div className="tool-output" role="status">{output}</div>}
    </section></>;
}

type InsightData = { total: number; trends: { week: string; count: number }[]; skills: { skill: string; count: number }[]; compensation: { kind: string; average: number; sample: number }[] };

export function Insights({ token, demo }: { token: string; demo: boolean }) {
  const [data, setData] = useState<InsightData>();
  const [message, setMessage] = useState("");
  const [selected, setSelected] = useState<string>();
  useEffect(() => {
    let active = true;
    api<InsightData>(token, "insights").then((value) => { if (active) setData(value); })
      .catch((error: Error) => { if (active) setMessage(error.message); });
    return () => { active = false; };
  }, [token]);
  return <div className="insights-grid">
    <section className="panel stack"><h2>Skills in current listings</h2><p className="muted">{demo ? "Sample workspace data." : "Current indexed listings."} {data?.total ?? 0} postings included.</p>
      {message && <p role="alert">{message}</p>}{!data && !message && <p>Loading insights…</p>}
      {data?.skills.map(({ skill, count }) => <button className="chart-row" key={skill} onClick={() => setSelected(skill)} aria-pressed={selected === skill}><span>{skill}</span><progress max={data.skills[0].count} value={count} /><strong>{count}</strong></button>)}
      {data && !data.skills.length && <p>No skills data available.</p>}{selected && <p role="status">{selected} appears in {data?.skills.find((item) => item.skill === selected)?.count} listings.</p>}
    </section><section className="panel stack"><h2>Published pay</h2><p className="muted">Average advertised INR amounts by employment type.</p>{data?.compensation.length ? data.compensation.map(({ kind, average, sample }) => <div key={kind}><strong>{kind} · ₹{average.toLocaleString("en-IN")}</strong><p className="muted">{sample} listings with reported pay</p></div>) : <p>No sourced compensation available.</p>}</section>
    <section className="panel stack"><h2>Newly indexed jobs by week</h2>
      <p className="muted">Counts reflect when FresherFlow first found a listing. The current week is still in progress.</p>
      {data?.trends.length ? data.trends.map(({ week, count }) => <div className="chart-row" key={week}>
        <span>{week}</span><progress aria-label={`New jobs for week of ${week}`} max={Math.max(1, ...data.trends.map((entry) => entry.count))} value={count} /><strong>{count}</strong>
      </div>) : <p>{demo ? "Historical data is unavailable in the sample workspace." : "No historical discovery data yet."}</p>}
    </section>
  </div>;
}


export function EmailAlerts({ token, demo }: { token: string; demo: boolean }) {
  const [settings, setSettings] = useState<{ cadence: string; available: boolean }>();
  const [draft, setDraft] = useState("off");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    let active = true;
    api<{ cadence: string; available: boolean }>(token, "alerts").then((value) => {
      if (active) { setSettings(value); setDraft(value.cadence); }
    }).catch((error: Error) => { if (active) setMessage(error.message); });
    return () => { active = false; };
  }, [token]);
  return <form className="stack" onSubmit={async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      const value = await api<{ cadence: string; available: boolean }>(token, "alerts", {
        method: "PUT", body: JSON.stringify({ cadence: draft }),
      });
      setSettings(value);
      setMessage(value.available || value.cadence === "off"
        ? "Email preferences saved."
        : "Email preferences saved. Delivery will start once email alerts are configured.");
    } catch (error) { setMessage((error as Error).message); }
    finally { setSaving(false); }
  }}>
    <p className="muted">Get matches sent to your sign-in email based on your skills, location and pay preferences.</p>
    {settings && <><label>Delivery frequency<select value={draft} onChange={(event) => setDraft(event.target.value)} disabled={saving || demo}>
      <option value="off">Off</option><option value="instant">As matches are discovered</option>
      <option value="daily">Daily</option><option value="weekly">Weekly</option>
    </select></label>
    {!settings.available && <p className="muted">{demo
      ? "Email delivery is unavailable in this workspace."
      : "Email delivery isn’t configured yet. You can save a frequency now and receive alerts once delivery is enabled."}</p>}
    <Button className="primary" disabled={demo || saving || draft === settings.cadence}>Save preferences</Button></>}
    {!settings && !message && <p>Loading preferences…</p>}
    {message && <p role="status">{message}</p>}
  </form>;
}

type MessagingChannel = { channel: "telegram" | "whatsapp"; available: boolean; connected: boolean };

export function MessageAlerts({ token }: { token: string }) {
  const [channels, setChannels] = useState<MessagingChannel[]>([]);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [link, setLink] = useState<{ url: string; channel: string }>();
  useEffect(() => {
    let current = true;
    api<MessagingChannel[]>(token, "message-alerts")
      .then((value) => { if (current) setChannels(value); })
      .catch((error: Error) => { if (current) setMessage(error.message); });
    return () => { current = false; };
  }, [token]);

  async function act(channel: MessagingChannel) {
    setPending(true);
    setMessage("");
    setLink(undefined);
    try {
      if (channel.connected) {
        await api(token, `message-alerts/${channel.channel}`, { method: "DELETE" });
        setChannels(await api<MessagingChannel[]>(token, "message-alerts"));
      } else {
        const result = await api<{ url: string }>(token, `message-alerts/${channel.channel}/link`, { method: "POST" });
        setLink({ url: result.url, channel: channel.channel });
      }
    } catch (error) { setMessage((error as Error).message); }
    finally { setPending(false); }
  }

  async function checkConnection() {
    if (!link) return;
    setPending(true);
    setMessage("");
    try {
      const next = await api<MessagingChannel[]>(token, "message-alerts");
      setChannels(next);
      if (next.some((item) => item.channel === link.channel && item.connected)) {
        setLink(undefined);
        setMessage("Messaging alerts connected.");
      } else {
        setMessage("Still waiting for confirmation. Send the full command to the bot, then check again.");
      }
    } catch (error) { setMessage((error as Error).message); }
    finally { setPending(false); }
  }

  const telegramCode = link?.channel === "telegram" ? new URL(link.url).searchParams.get("start") : null;
  const telegramCommand = telegramCode ? `/start ${telegramCode}` : "";
  return <section className="stack messaging-alerts">
    <h3>Messaging alerts</h3>
    <p className="muted">Link a messaging account to receive a daily digest when new jobs match your profile.</p>
    {channels.map((item) => {
      const name = item.channel === "telegram" ? "Telegram" : "WhatsApp";
      const linking = link?.channel === item.channel ? link : null;
      return <div className="message-channel" key={item.channel}>
        <div className="message-channel-heading">
          <div><strong>{name}</strong><p className="muted">{item.connected ? "Connected" : item.available ? "Ready to link" : "Unavailable in this workspace"}</p></div>
          {(item.available || item.connected) && <Button type="button" disabled={pending} onClick={() => act(item)}>
            {item.connected ? "Disconnect" : linking ? "New link" : "Link account"}
          </Button>}
        </div>
        {linking && <div className="stack message-linking">
          <p>{item.channel === "telegram"
            ? "Open Telegram and press Start. If Telegram sends only /start, copy and send the full command below."
            : "Open WhatsApp and send the prefilled message to confirm."}</p>
          <div className="actions">
            <a href={linking.url} target="_blank" rel="noreferrer" className="button">Open {name}</a>
            <Button type="button" disabled={pending} onClick={checkConnection}>Check connection</Button>
          </div>
          {item.channel === "telegram" && telegramCommand && <label>Telegram linking command
            <input className="message-command" value={telegramCommand} readOnly onFocus={(event) => event.currentTarget.select()} />
          </label>}
          {item.channel === "telegram" && telegramCommand && <Button type="button" onClick={async () => {
            try {
              await navigator.clipboard.writeText(telegramCommand);
              setMessage("Command copied. Paste it into your Telegram bot chat and send it.");
            } catch {
              setMessage("Select the full command and copy it manually.");
            }
          }}>Copy command</Button>}
          <p className="muted">This link expires in 10 minutes.</p>
          {message && <p role="status">{message}</p>}
        </div>}
      </div>;
    })}
    {!link && message && <p role="status">{message}</p>}
  </section>;
}
