"use client";

import {
  ArrowDown, ArrowRight, ArrowUpRight, Bell, Bookmark, BriefcaseBusiness, ChartNoAxesCombined,
  ChevronDown, ChevronLeft, CircleHelp, Compass, GraduationCap, Layers3, MapPin, Menu, Moon,
  Plus, Search as SearchIcon, SlidersHorizontal, Sparkles, Sprout, Sun, Target, X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { auth, SignIn, Authenticator } from "../components/signin";
import { Button, Modal } from "../components/ui";
import { Career, EmailAlerts, Insights, MessageAlerts, ProfileForm } from "../components/tools";
import { api, download, emptySearch, initials, toggle } from "../lib/workspace";
import type { Job, Search, Workspace } from "../lib/workspace";

type Section = "Discover jobs" | "Saved jobs" | "Applications" | "Career toolkit" | "Market insights" | "My profile";
const navigation = [
  { label: "Discover jobs", slug: "jobs", icon: Compass, hindi: "नौकरियाँ खोजें" },
  { label: "Saved jobs", slug: "saved", icon: Bookmark, hindi: "सहेजी गई नौकरियाँ" },
  { label: "Applications", slug: "applications", icon: Layers3, hindi: "आवेदन" },
  { label: "Career toolkit", slug: "career", icon: Sparkles, hindi: "करियर टूलकिट" },
  { label: "Market insights", slug: "insights", icon: ChartNoAxesCombined, hindi: "बाज़ार के रुझान" },
  { label: "My profile", slug: "profile", icon: GraduationCap, hindi: "मेरी प्रोफ़ाइल" },
] as const;
const tabs = ["All opportunities", "Full-time", "Internships", "Remote"] as const;
const stages = ["Preparing", "Applied", "Interview", "Offer", "Closed"];
const colors = ["lilac", "peach", "mint", "blue"];

function JobCard({ job, saved, onSave, onView }: { job: Job; saved: boolean; onSave: () => void; onView: () => void }) {
  const color = colors[(job.company.charCodeAt(0) + job.company.length) % colors.length];
  return <article className="job-card">
    <div className="job-top"><div className={`company-logo ${color}`}>{initials(job.company)}</div>
      <Button className={`icon save ${saved ? "is-saved" : ""}`} onClick={onSave}
        aria-label={saved ? `Unsave ${job.title}` : `Save ${job.title}`} aria-pressed={saved}><Bookmark size={19} /></Button></div>
    <h3>{job.title}</h3><p className="company-name">{job.company}{job.source === "jobicy" ? " · Source: Jobicy" : job.source === "jsearch:job-board" ? " · Third-party job board" : ""}</p>
    <div className="job-location"><MapPin size={15} />{job.location}{job.location !== job.mode && <><span>·</span>{job.mode}</>}</div>
    <div className="pills"><span>{job.kind}</span>{job.category !== "Jobs" && <span>{job.category}</span>}{job.demo && <span className="sample">Sample listing</span>}
      {job.match.score !== null && <span className="match">{job.match.score}% match</span>}</div>
    <div className="job-bottom"><span>{job.posted ? new Date(job.posted).toLocaleDateString("en-IN", { month: "short", day: "numeric" }) : job.demo ? "Development fixture" : "Date unavailable"}</span>
      <button className="text-button" onClick={onView}>View details <ArrowUpRight size={15} /></button></div>
  </article>;
}

function sectionFromUrl(): Section {
  if (typeof window === "undefined") return "Discover jobs";
  const slug = new URLSearchParams(window.location.search).get("section");
  return navigation.find((item) => item.slug === slug)?.label ?? "Discover jobs";
}

const THEME_KEY = "fresherflow-theme";

export default function Dashboard() {
  const [session, setSession] = useState<{ token: string; demo: boolean; stage?: "checking" | "authenticator" | "ready" | "error"; userId?: string } | null | undefined>();
  const [loginError, setLoginError] = useState("");
  const [workspace, setWorkspace] = useState<{ revision: number; data: Workspace }>();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [savedJobs, setSavedJobs] = useState<Job[]>([]);
  const [section, setSection] = useState<Section>(sectionFromUrl);
  const [draft, setDraft] = useState<Search>(emptySearch);
  const [filters, setFilters] = useState<Search>(emptySearch);
  const [activeTab, setActiveTab] = useState<(typeof tabs)[number]>("All opportunities");
  const [detail, setDetail] = useState<Job>();
  const [filterOpen, setFilterOpen] = useState(false);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [blackOpen, setBlackOpen] = useState(false);
  const [notesId, setNotesId] = useState<string>();
  const [semantic, setSemantic] = useState(false);
  const [compact, setCompact] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [dark, setDark] = useState(() => {
    if (typeof window === "undefined") return false;
    try {
      return window.localStorage.getItem(THEME_KEY) === "dark";
    } catch {
      return false;
    }
  });
  const [hindi, setHindi] = useState(false);
  const [loading, setLoading] = useState(true);
  const [workspaceFailed, setWorkspaceFailed] = useState(false);
  const [jobsFailed, setJobsFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [saving, setSaving] = useState(false);
  const [sort, setSort] = useState("match");
  const [message, setMessage] = useState("");
  const token = session?.demo || session?.stage === "ready" ? session.token : undefined;
  const data = workspace?.data;

  useEffect(() => {
    if (!auth) {
      fetch("/api/preview").then(async (response) => response.ok ? { token: (await response.json()).token, demo: true } : null)
        .then(setSession).catch(() => setSession(null));
      return;
    }
    let current = true;
    const { data: listener } = auth.auth.onAuthStateChange((_event, value) => {
      if (!value) { setSession(null); return; }
      const token = value.access_token;
      setSession({ token, demo: false, stage: "checking", userId: value.user.id });
      fetch("/api/v1/workspace", { headers: { Authorization: `Bearer ${token}` } }).then(response => {
        if (!current) return;
        if (response.ok) setSession({ token, demo: false, stage: "ready", userId: value.user.id });
        else if (response.status === 403) setSession({ token, demo: false, stage: "authenticator", userId: value.user.id });
        else { setLoginError("Could not check your account. Try refreshing the page."); setSession({ token, demo: false, stage: "error", userId: value.user.id }); }
      }).catch(() => {
        if (current) { setLoginError("Could not check your account. Try refreshing the page."); setSession({ token, demo: false, stage: "error", userId: value.user.id }); }
      });
    });
    return () => { current = false; listener.subscription.unsubscribe(); };
  }, []);
  useEffect(() => {
    function restoreSection() {
      setSection(sectionFromUrl());
      setMobileOpen(false);
    }
    window.addEventListener("popstate", restoreSection);
    return () => window.removeEventListener("popstate", restoreSection);
  }, []);

  useEffect(() => { document.documentElement.lang = hindi ? "hi" : "en"; }, [hindi]);
  useEffect(() => {
    if (!token) return;
    let current = true;
    api<{ revision: number; data: Workspace }>(token, "workspace").then((value) => {
      if (current) {
        setWorkspace(value);
        setWorkspaceFailed(false);
      }
    }).catch(() => { if (current) setWorkspaceFailed(true); });
    return () => { current = false; };
  }, [token, loadAttempt]);

  useEffect(() => {
    if (!token) return;
    let current = true;
    const params = new URLSearchParams(Object.fromEntries(Object.entries(filters).map(([key, value]) => [key, String(value)])));
    const request = semantic
      ? api<Job[]>(token, "semantic-search", { method: "POST", body: JSON.stringify({ query: filters.query }) })
      : api<Job[]>(token, `jobs?${params}`);
    request.then((value) => {
      if (current) {
        setJobs(value);
        setJobsFailed(false);
      }
    }).catch(() => { if (current) { setJobs([]); setJobsFailed(true); } })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [token, filters, semantic, workspace?.revision, loadAttempt]);

  useEffect(() => {
    if (!token || !data || !["Saved jobs", "Applications"].includes(section)) return;
    let current = true;
    const ids = section === "Saved jobs" ? data.saved : data.applications.map((application) => application.job_id);
    Promise.all(ids.map((id) => api<Job>(token, `jobs/${id}`).catch(() => null))).then((results) => {
      if (current) setSavedJobs(results.filter((job): job is Job => Boolean(job)));
    });
    return () => { current = false; };
  }, [token, data, section]);

  const save = useCallback(async (next: Workspace, success = "Changes saved") => {
    if (!workspace || !token || saving) return;
    setSaving(true);
    try {
      const result = await api<{ revision: number; data: Workspace }>(token, "workspace", {
        method: "PUT", headers: { "If-Match": String(workspace.revision) }, body: JSON.stringify(next),
      });
      setWorkspace(result);
      setMessage(success);
    } catch (error) { setMessage((error as Error).message); }
    finally { setSaving(false); }
  }, [token, workspace, saving]);

  function go(next: Section) {
    const url = new URL(window.location.href);
    if (next === "Discover jobs") {
      url.searchParams.delete("section");
    } else {
      const item = navigation.find((item) => item.label === next);
      if (item) url.searchParams.set("section", item.slug);
    }
    if (url.href !== window.location.href) window.history.pushState(null, "", url);
    if (next !== section) setSavedJobs([]);
    setSection(next);
    setMobileOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  function retryLoad() {
    setWorkspaceFailed(false);
    setJobsFailed(false);
    setLoading(true);
    setLoadAttempt((attempt) => attempt + 1);
  }

  function apply(next: Search, byMeaning = false) { setLoading(true); setSemantic(byMeaning); setFilters({ ...next }); }
  function tab(value: (typeof tabs)[number]) {
    setActiveTab(value);
    const next = { ...draft, kind: value === "Full-time" ? "Full-time" : value === "Internships" ? "Internship" : "", mode: value === "Remote" ? "Remote" : "" };
    setDraft(next); apply(next);
  }
  function toggleTheme() {
    const next = !dark;
    setDark(next);
    try {
      window.localStorage.setItem(THEME_KEY, next ? "dark" : "light");
    } catch {
      // The toggle still works when this browser blocks storage.
    }
  }

  function saveJob(job: Job) {
    if (data) void save({ ...data, saved: toggle(data.saved, job.id) }, data.saved.includes(job.id) ? "Job removed from saved" : "Job saved");
  }
  const ranked = sort === "newest" ? [...jobs].sort((a, b) => (b.posted ?? "").localeCompare(a.posted ?? "")) : jobs;

  if (session === null || session?.stage === "error") return session?.stage === "error" ? <main className="signin"><section className="panel sign-card"><p role="alert">{loginError}</p><Button onClick={() => window.location.reload()}>Try again</Button></section></main> : <SignIn />;
  if (session?.stage === "authenticator") return <Authenticator key={session.userId} />;
  if (!session) return <div className="boot"><div className="brand-mark"><Sprout size={25} /></div><span>Loading FresherFlow</span></div>;

  return <div className={`shell ${dark ? "dark" : ""} ${compact ? "compact" : ""}`}>
    {mobileOpen && <button className="scrim" onClick={() => setMobileOpen(false)} aria-label="Close navigation" />}
    <aside className={`sidebar ${mobileOpen ? "open" : ""}`} aria-label="Sidebar">
      <button className="brand" onClick={() => go("Discover jobs")} aria-label="FresherFlow home">
        <span className="brand-mark"><Sprout size={23} strokeWidth={2.2} /></span>
        <span className="brand-type">FresherFlow <em>AI</em></span>
      </button>
      <div className="sidebar-content">
        <p className="nav-label">{hindi ? "कार्यस्थल" : "WORKSPACE"}</p>
        <nav aria-label="Workspace">{navigation.slice(0, 3).map(({ label, icon: Icon, hindi: hi }) => <button key={label}
          title={label} className={`nav-item ${section === label ? "selected" : ""}`} aria-current={section === label ? "page" : undefined} onClick={() => go(label)}>
          <Icon size={19} /><span>{hindi ? hi : label}</span>{section === label && <i />}
        </button>)}</nav>
        <p className="nav-label tools-label">{hindi ? "करियर के साधन" : "CAREER TOOLS"}</p>
        <nav aria-label="Career tools">{navigation.slice(3).map(({ label, icon: Icon, hindi: hi }) => <button key={label}
          title={label} className={`nav-item ${section === label ? "selected" : ""}`} aria-current={section === label ? "page" : undefined} onClick={() => go(label)}>
          <Icon size={19} /><span>{hindi ? hi : label}</span>{section === label && <i />}
        </button>)}</nav>
      </div>
      <div className="sidebar-bottom">
        <div className="profile-prompt"><div className="prompt-icon"><Target size={16} /></div>
          <strong>{data?.profile.name ? "Your career profile" : "Make it your own"}</strong>
          <p>Add your skills and preferences to find more relevant roles.</p>
          <button onClick={() => go("My profile")}>{data?.profile.name ? "Edit profile" : "Complete profile"} <ArrowRight size={14} /></button>
        </div>
        <button className="nav-item help" onClick={() => setHelpOpen(true)} title="Help & support"><CircleHelp size={18} /><span>Help & support</span></button>
      </div>
    </aside>
    <div className="page">
      <header className="topbar">
        <div className="breadcrumb">
          <Button className="icon desktop-menu" aria-label={compact ? "Expand sidebar" : "Collapse sidebar"} onClick={() => setCompact(!compact)}>{compact ? <Menu size={19} /> : <ChevronLeft size={19} />}</Button>
          <Button className="icon mobile-menu" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={21} /></Button>
          <span className="crumb-root">Workspace</span><span className="divider">/</span><strong>{hindi ? navigation.find((item) => item.label === section)?.hindi : section}</strong>
        </div>
        <div className="header-actions">
          <Button className="icon language" onClick={() => setHindi(!hindi)} aria-label={hindi ? "Switch to English" : "Switch to Hindi"}>{hindi ? "हि" : "EN"}</Button>
          <Button className="icon" aria-label={dark ? "Use light mode" : "Use dark mode"} onClick={toggleTheme}>{dark ? <Sun size={18} /> : <Moon size={18} />}</Button>
          <Button className="icon bell" aria-label="Email alerts" onClick={() => setNoticeOpen(true)}><Bell size={18} /></Button>
          <button className="avatar" aria-label="My profile" onClick={() => go("My profile")}>{initials(data?.profile.name || "Guest")}</button>
        </div>
      </header>
      <main className="content">
        {section === "Discover jobs" ? <>
          <section className="hero">
            <div className="hero-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" />
              <div className="trajectory"><ArrowUpRight size={176} strokeWidth={1.15} /></div><div className="art-tile art-tile-one"><BriefcaseBusiness size={25} /></div><div className="art-tile art-tile-two"><Sparkles size={23} /></div><div className="art-tile art-tile-three"><GraduationCap size={23} /></div></div>
            <div className="hero-content">
              <span className="hero-kicker"><Sparkles size={14} /> {session.demo ? "DEMO WORKSPACE" : "YOUR CAREER WORKSPACE"}</span>
              <h1>{hindi ? "अपनी पहली नौकरी खोजें।" : "Find your first role."}</h1>
              <p>{hindi ? "छात्रों और नए स्नातकों के लिए अवसर खोजें।" : "Explore internships and entry-level opportunities for students and recent graduates."}</p>
            </div>
          </section>
          <form className="search-box" onSubmit={(event) => { event.preventDefault(); apply(draft); }}>
            <label className="search-input"><SearchIcon size={20} /><input maxLength={120} aria-label="Job title or skill" placeholder={hindi ? "पद, कौशल या कंपनी" : "Job title, skill, or company"} value={draft.query} onChange={(event) => setDraft({ ...draft, query: event.target.value })} /></label>
            <label className="search-input search-location"><MapPin size={20} /><input maxLength={120} aria-label="Location" placeholder={hindi ? "स्थान" : "City or location"} value={draft.location} onChange={(event) => setDraft({ ...draft, location: event.target.value })} /></label>
            <Button className="primary search-submit">{hindi ? "खोजें" : "Search jobs"} <ArrowRight size={17} /></Button>
            <Button type="button" className="filter-button" onClick={() => setFilterOpen(true)}><SlidersHorizontal size={17} /><span>Filters</span></Button>
          </form>
          {data?.profile.placement && <div className="actions">
            <Button type="button" aria-pressed={filters.category === "Placement drives"} onClick={() => {
              const next = { ...emptySearch, category: filters.category === "Placement drives" ? "" : "Placement drives" };
              setDraft(next); setActiveTab("All opportunities"); apply(next);
            }}><GraduationCap size={16} />{hindi ? "प्लेसमेंट अभियान" : "Placement drives"}</Button>
          </div>}
          <section className="job-section" aria-labelledby="job-heading">
            <div className="section-heading"><div><h2 id="job-heading">{hindi ? "अवसर खोजें" : "Explore opportunities"}</h2>
              <p>{session.demo ? "Practice searching and saving jobs with sample listings." : "Browse sourced roles and compare them with your preferences."}</p></div>
              <Button className="secondary" disabled={!data || saving} onClick={() => data && save({ ...data, searches: [...data.searches, filters] }, "Search saved")}><Plus size={17} /> Save search</Button></div>
            <div className="list-toolbar"><nav aria-label="Job categories" className="tabs">{tabs.map((value) => <button key={value} onClick={() => tab(value)} aria-pressed={activeTab === value}>{value}</button>)}</nav>
              <label className="sort"><ArrowDown size={15} /><select aria-label="Sort jobs" value={sort} onChange={(event) => setSort(event.target.value)}><option value="match">Best match</option><option value="newest">Newest</option></select><ChevronDown size={13} /></label></div>
            <div className="results-line"><span>{loading ? "Finding opportunities…" : jobsFailed ? "Jobs unavailable" : `${ranked.length} opportunities`}</span>
              {semantic && <button className="text-button" onClick={() => apply(draft)}>Search by keywords <ArrowRight size={13} /></button>}
              {filters.recommended && !semantic && <button className="text-button" onClick={() => { const next = { ...draft, recommended: false }; setDraft(next); apply(next); }}>Recommended <X size={13} /></button>}</div>
            {loading ? <div className="job-grid">{[0, 1, 2].map((item) => <div key={item} className="job-card skeleton" />)}</div> :
              jobsFailed ? <div className="empty panel"><p role="alert">Could not load job listings.</p><Button onClick={retryLoad}>Try again</Button></div> :
              ranked.length ? <div className="job-grid">{ranked.map((job) => <JobCard key={job.id} job={job} saved={data?.saved.includes(job.id) ?? false} onSave={() => saveJob(job)} onView={() => setDetail(job)} />)}</div>
              : <div className="empty panel"><SearchIcon size={26} /><h3>No matching opportunities</h3><p>Try a different title, location or filter.</p><Button onClick={() => { setDraft(emptySearch); tab("All opportunities"); apply(emptySearch); }}>Clear filters</Button></div>}
          </section>
        </> : <>
          <div className="inner-heading"><h1>{hindi ? navigation.find((item) => item.label === section)?.hindi : section}</h1></div>
          {section === "My profile" && !session.demo && <Authenticator backup />}
          {!data ? <div className="panel empty">{workspaceFailed
            ? <><p role="alert">Could not load your workspace.</p><Button onClick={retryLoad}>Try again</Button></>
            : <p>Loading workspace…</p>}</div> : <>
          {section === "My profile" && <ProfileForm key={data.profile.name} profile={data.profile} busy={saving} onSave={(profile) => save({ ...data, profile })} onBlacklist={() => setBlackOpen(true)} onExport={() => download("fresherflow-workspace.json", JSON.stringify(data, null, 2), "application/json")}
            onDelete={async () => {
              if (!window.confirm("Delete your saved workspace data?")) return;
              try { await api(token!, "workspace", { method: "DELETE" }); window.location.reload(); }
              catch (error) { setMessage((error as Error).message); }
            }} onSignOut={session.demo ? undefined : async () => { await auth?.auth.signOut(); setWorkspace(undefined); setJobs([]); }} />}
          {section === "Saved jobs" && <>
            {savedJobs.length ? <div className="job-grid">{savedJobs.map((job) => <JobCard key={job.id} job={job} saved onSave={() => saveJob(job)} onView={() => setDetail(job)} />)}</div>
              : <div className="panel empty"><Bookmark size={26} /><h3>{data.saved.length ? "Loading saved jobs…" : "No saved jobs yet"}</h3><Button onClick={() => go("Discover jobs")}>Discover jobs</Button></div>}
            <div className="panel stack secondary-panel"><h2>Saved searches</h2>{data.searches.length ? data.searches.map((search, index) => <div className="row" key={index}>
              <button className="text-button" onClick={() => { setDraft(search); setActiveTab("All opportunities"); apply(search); go("Discover jobs"); }}>{[search.query, search.location, search.kind, search.mode, search.category, search.recommended && "Recommended"].filter(Boolean).join(" · ") || "All opportunities"}</button>
              <Button className="icon" disabled={saving} aria-label={`Remove saved search ${index + 1}`} onClick={() => save({ ...data, searches: data.searches.filter((_, item) => index !== item) })}><X size={16} /></Button></div>) : <p className="muted">Save a search from the job dashboard to run it again later.</p>}</div>
          </>}
          {section === "Applications" && <div className="panel stack">{data.applications.length ? data.applications.map((application) => <div className="row" key={application.job_id}>
            <div><strong>{savedJobs.find((job) => job.id === application.job_id)?.title ?? application.job_id}</strong><p className="muted">{savedJobs.find((job) => job.id === application.job_id)?.company}</p>{application.notes && <p className="muted">{application.notes}</p>}</div>
            <select aria-label="Application status" value={application.stage} disabled={saving} onChange={(event) => save({ ...data, applications: data.applications.map((item) => item.job_id === application.job_id ? { ...item, stage: event.target.value } : item) })}>{stages.map((stage) => <option key={stage}>{stage}</option>)}</select>
            <Button disabled={saving} onClick={() => setNotesId(application.job_id)}>Notes</Button>
            <Button className="icon" disabled={saving} aria-label="Remove application" onClick={() => save({ ...data, applications: data.applications.filter((item) => item.job_id !== application.job_id) })}><X size={16} /></Button></div>)
            : <div className="empty"><BriefcaseBusiness size={27} /><h3>No applications tracked</h3><p>Open a job and choose Track application to get started.</p><Button onClick={() => go("Discover jobs")}>Discover jobs</Button></div>}</div>}
          {section === "Career toolkit" && <Career token={token!} jobs={jobs} workspace={data} busy={saving} onSave={save} />}
          {section === "Market insights" && <Insights token={token!} demo={session.demo} />}
          </>}
        </>}
      </main>
      <footer><span>FresherFlow AI</span><span>{session.demo ? "Demo workspace · Sample data" : "Career workspace"}</span></footer>
    </div>
    {detail && <Modal title={detail.title} onClose={() => setDetail(undefined)}>
      <div className="stack"><p className="muted">{detail.company} · {detail.location} · {detail.mode}</p><div className="pills"><span>{detail.kind}</span>{detail.demo && <span className="sample">Sample listing</span>}</div>
        <p>{detail.description}</p>
        {!detail.demo && <p><strong>Published pay</strong><br />{detail.salary && detail.currency
          ? `${detail.currency} ${detail.salary.toLocaleString("en-IN")}${detail.period ? ` per ${detail.period}` : ""}`
          : "Unavailable"}</p>}
        <p><strong>Eligibility</strong><br />{detail.eligibility}</p>
        {!!detail.skills.length && <div><h3>Role skills</h3><div className="pills">{detail.skills.map((skill) => <span key={skill}>{skill}</span>)}</div></div>}
        {detail.match.score !== null && <p><strong>{detail.match.score}% match</strong><br />{detail.match.reasons.join(" · ") || "No listed preference matched."}</p>}
        {detail.deadline && <p>Application deadline {new Date(detail.deadline).toLocaleDateString("en-IN")}</p>}
        <p className="muted">Source {detail.source === "jobicy" ? "Jobicy" : detail.source === "jsearch:job-board" ? "JSearch · Third-party job board" : detail.source} · Verified {new Date(detail.verified).toLocaleDateString("en-IN")}</p>
        <div className="actions">
          {detail.url && detail.active && <Button asChild variant="primary"><a href={detail.url} target="_blank" rel="noreferrer">{detail.source === "jobicy" ? "View on Jobicy" : detail.source === "jsearch:job-board" ? "View on job board" : "Official application"} <ArrowUpRight size={16} /></a></Button>}
          <Button disabled={!data || saving || data.applications.some((item) => item.job_id === detail.id)} onClick={() => data && save({ ...data, applications: [...data.applications, { job_id: detail.id, stage: "Preparing", notes: "" }] }, "Added to your application tracker")}>Track application</Button>
          <Button disabled={!data || saving} onClick={() => saveJob(detail)}>{data?.saved.includes(detail.id) ? "Unsave" : "Save job"}</Button>
        </div></div></Modal>}
    {filterOpen && <Modal title="Filter opportunities" onClose={() => setFilterOpen(false)}><form className="stack" onSubmit={(event) => { event.preventDefault(); setActiveTab("All opportunities"); apply(draft); setFilterOpen(false); }}>
      <label>Employment type<select value={draft.kind} onChange={(event) => setDraft({ ...draft, kind: event.target.value })}><option value="">Any type</option><option>Full-time</option><option>Internship</option></select></label>
      <label>Opportunity category<select value={draft.category} onChange={(event) => setDraft({ ...draft, category: event.target.value })}><option value="">Any category</option><option>Jobs</option><option>Placement drives</option><option>Walk-ins</option><option>Government</option><option>Referrals</option></select></label>
      <label>Work arrangement<select value={draft.mode} onChange={(event) => setDraft({ ...draft, mode: event.target.value })}><option value="">Any arrangement</option><option>Remote</option><option>Hybrid</option><option>On-site</option></select></label>
      <label className="check"><input type="checkbox" checked={draft.recommended} onChange={(event) => setDraft({ ...draft, recommended: event.target.checked })} /> Match my profile and pay expectations</label>
      <div className="actions"><Button className="primary">Apply filters <ArrowRight size={17} /></Button>
        {!session.demo && <Button type="button" disabled={draft.query.trim().length < 2} onClick={() => {
          const next = { ...emptySearch, query: draft.query.trim() };
          setDraft(next); setActiveTab("All opportunities"); apply(next, true); setFilterOpen(false);
        }}>Find similar roles</Button>}</div></form></Modal>}
    {noticeOpen && <Modal title="Email alerts" onClose={() => setNoticeOpen(false)}><EmailAlerts token={token!} demo={session.demo} /><hr /><MessageAlerts token={token!} /></Modal>}
    {helpOpen && <Modal title="Help & support" onClose={() => setHelpOpen(false)}><div className="stack"><p>Discover roles by title, skill, company or location. Save promising jobs and track applications as you prepare.</p><p>Complete your profile to see a match score based on listed skills, preferred locations and employment type.</p>{session.demo && <p>Sample listings are for practice. Keep personal information out of this demo workspace.</p>}</div></Modal>}
    {notesId && data && <Modal title="Application notes" onClose={() => setNotesId(undefined)}><form className="stack" onSubmit={async (event) => {
      event.preventDefault();
      const notes = String(new FormData(event.currentTarget).get("notes") ?? "");
      await save({ ...data, applications: data.applications.map((item) => item.job_id === notesId ? { ...item, notes } : item) });
      setNotesId(undefined);
    }}><label>Notes<textarea name="notes" maxLength={1000} rows={5} defaultValue={data.applications.find((item) => item.job_id === notesId)?.notes} /></label>
      <Button className="primary" disabled={saving}>Save notes</Button></form></Modal>}
    {blackOpen && data && <Modal title="Blocked companies" onClose={() => setBlackOpen(false)}><form className="stack" onSubmit={(event) => {
      event.preventDefault(); const form = new FormData(event.currentTarget); const company = String(form.get("company")).trim();
      if (company) void save({ ...data, blacklist: [...data.blacklist.filter((item) => item.toLowerCase() !== company.toLowerCase()), company] });
      event.currentTarget.reset();
    }}><label>Company name<input name="company" required maxLength={120} /></label><Button className="primary" disabled={saving}>Block company</Button></form>
      {data.blacklist.map((company) => <div className="row" key={company}>{company}<Button disabled={saving} className="icon" aria-label={`Unblock ${company}`} onClick={() => save({ ...data, blacklist: data.blacklist.filter((item) => item !== company) })}><X size={17} /></Button></div>)}</Modal>}
    {message && <div className="toast" role="status">{message}<Button className="icon" aria-label="Dismiss message" onClick={() => setMessage("")}><X size={16} /></Button></div>}
  </div>;
}
