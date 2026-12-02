import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  Briefcase,
  CheckCircle2,
  Copy,
  ExternalLink,
  Link2,
  Loader2,
  MapPin,
  PlusCircle,
  Search,
  ShieldCheck,
  Sparkles,
  Target,
  XCircle,
} from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";
import { EmptyState, GlassCard, ScoreRing } from "../components/ui/GlassCard";
import type {
  DiscoveredJob,
  JobMatch,
  PortalLinksResponse,
  QuickApplyPrepResponse,
  ResumeItem,
  UserProfile,
} from "../types";

export const JobMatcherPage: React.FC = () => {
  const { notify } = useToast();
  const [tab, setTab] = useState<"jd" | "discover" | "portals">("jd");
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | "">("");

  // JD Match state
  const [jobTitle, setJobTitle] = useState("");
  const [company, setCompany] = useState("");
  const [jobDesc, setJobDesc] = useState("");
  const [matching, setMatching] = useState(false);
  const [activeMatch, setActiveMatch] = useState<JobMatch | null>(null);
  const [history, setHistory] = useState<JobMatch[]>([]);

  // Discovery state
  const [targetRole, setTargetRole] = useState("Data Analyst");
  const [prefLocation, setPrefLocation] = useState("");
  const [expLevel, setExpLevel] = useState("Fresher / Entry-Level");
  const [workPref, setWorkPref] = useState("Any");
  const [expectedSalary, setExpectedSalary] = useState("");
  const [skillsInput, setSkillsInput] = useState("");
  const [discovering, setDiscovering] = useState(false);
  const [discovered, setDiscovered] = useState<DiscoveredJob[]>([]);
  const [engineUsed, setEngineUsed] = useState("");

  // LinkedIn & Apna Connect state
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [apnaUrl, setApnaUrl] = useState("");
  const [savingPortals, setSavingPortals] = useState(false);
  const [portalLinks, setPortalLinks] = useState<PortalLinksResponse | null>(null);
  const [loadingPortals, setLoadingPortals] = useState(false);

  // Quick-Apply Copilot state
  const [qaPlatform, setQaPlatform] = useState<"LinkedIn" | "Apna" | "Other">("LinkedIn");
  const [qaJobTitle, setQaJobTitle] = useState("");
  const [qaCompany, setQaCompany] = useState("");
  const [qaLocation, setQaLocation] = useState("");
  const [qaJobUrl, setQaJobUrl] = useState("");
  const [qaJobDesc, setQaJobDesc] = useState("");
  const [qaLogApp, setQaLogApp] = useState(true);
  const [qaStatus, setQaStatus] = useState<"Applied" | "Wishlist">("Applied");
  const [qaPreparing, setQaPreparing] = useState(false);
  const [qaResult, setQaResult] = useState<QuickApplyPrepResponse | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [rRes, mRes, pRes] = await Promise.all([
          api.get<ResumeItem[]>("/resumes"),
          api.get<JobMatch[]>("/jobs/matches"),
          api.get<UserProfile>("/profile"),
        ]);
        setResumes(rRes.data);
        if (rRes.data.length > 0) setSelectedResumeId(rRes.data[0].id);
        setHistory(mRes.data);
        if (mRes.data.length > 0) setActiveMatch(mRes.data[0]);
        setLinkedinUrl(pRes.data.linkedin_url || "");
        setApnaUrl(pRes.data.apna_url || "");
        if (pRes.data.target_roles?.[0]) setTargetRole(pRes.data.target_roles[0]);
        if (pRes.data.location) setPrefLocation(pRes.data.location);
      } catch (err) {
        notify(getApiError(err, "Failed to load resumes or match history."), "error");
      }
    })();
  }, [notify]);

  const handleMatchJD = async (e: React.FormEvent) => {
    e.preventDefault();
    setMatching(true);
    try {
      const { data } = await api.post<JobMatch>("/jobs/match", {
        resume_id: selectedResumeId || null,
        job_title: jobTitle,
        company,
        job_description: jobDesc,
      });
      setActiveMatch(data);
      setHistory((prev) => [data, ...prev]);
      notify("Job match analysis complete!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not match job description."), "error");
    } finally {
      setMatching(false);
    }
  };

  const handleDiscover = async (e?: React.FormEvent) => {
    e?.preventDefault();
    setDiscovering(true);
    try {
      const { data } = await api.post<{ jobs: DiscoveredJob[]; engine: string }>("/jobs/discover", {
        target_role: targetRole,
        preferred_location: prefLocation,
        experience_level: expLevel,
        work_preference: workPref,
        expected_salary: expectedSalary,
        skills: skillsInput
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setDiscovered(data.jobs);
      setEngineUsed(data.engine);
    } catch (err) {
      notify(getApiError(err, "Job discovery failed."), "error");
    } finally {
      setDiscovering(false);
    }
  };

  const trackJob = async (job: DiscoveredJob) => {
    try {
      await api.post("/applications", {
        company_name: job.company,
        job_title: job.title,
        location: job.location,
        salary_range: job.salary_range,
        job_url: job.apply_url,
        status: "Wishlist",
        notes: `Match Score: ${job.match_score}%. ${job.why_matches}`,
      });
      notify(`Saved "${job.title}" to Application Tracker!`, "success");
    } catch (err) {
      notify(getApiError(err, "Could not save application."), "error");
    }
  };

  const loadPortalLinks = async (e?: React.FormEvent) => {
    e?.preventDefault();
    setLoadingPortals(true);
    try {
      const { data } = await api.post<PortalLinksResponse>("/jobs/portal-links", {
        target_role: targetRole,
        location: prefLocation,
        work_preference: workPref,
        experience_level: expLevel,
        skills: skillsInput
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setPortalLinks(data);
    } catch (err) {
      notify(getApiError(err, "Could not build portal search links."), "error");
    } finally {
      setLoadingPortals(false);
    }
  };

  const handleSavePortalProfiles = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPortals(true);
    try {
      await api.put("/profile", {
        linkedin_url: linkedinUrl.trim(),
        apna_url: apnaUrl.trim(),
      });
      notify("LinkedIn & Apna profile connections saved!", "success");
      await loadPortalLinks();
    } catch (err) {
      notify(getApiError(err, "Could not save portal profiles."), "error");
    } finally {
      setSavingPortals(false);
    }
  };

  const handleQuickApplyPrep = async (e: React.FormEvent) => {
    e.preventDefault();
    setQaPreparing(true);
    try {
      const { data } = await api.post<QuickApplyPrepResponse>("/jobs/quick-apply-prep", {
        platform: qaPlatform,
        resume_id: selectedResumeId || null,
        job_title: qaJobTitle,
        company: qaCompany,
        location: qaLocation,
        job_url: qaJobUrl,
        job_description: qaJobDesc,
        log_application: qaLogApp,
        application_status: qaStatus,
      });
      setQaResult(data);
      setHistory((prev) => [data.match, ...prev]);
      notify(
        data.application
          ? "Prepared tailored pitch & logged to Application Tracker!"
          : "Prepared tailored match & cover letter!",
        "success"
      );
    } catch (err) {
      notify(getApiError(err, "Quick-Apply preparation failed."), "error");
    } finally {
      setQaPreparing(false);
    }
  };

  const matchBars = activeMatch
    ? [
        { metric: "Overall", score: activeMatch.overall_match },
        { metric: "Skills", score: activeMatch.skills_match },
        { metric: "Keywords", score: activeMatch.keyword_match },
        { metric: "Semantic", score: activeMatch.semantic_similarity },
        { metric: "Experience", score: activeMatch.experience_match },
        { metric: "Education", score: activeMatch.education_match },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">AI Job Matcher & Opportunity Engine</h1>
          <p className="mt-1 text-sm text-slate-400">
            Compare your resume against any job description or rank role opportunities using semantic similarity.
          </p>
        </div>
        <div className="flex flex-wrap rounded-xl border border-white/10 bg-slate-950/70 p-1">
          <button
            onClick={() => setTab("jd")}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${
              tab === "jd" ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            JD vs Resume Matcher
          </button>
          <button
            onClick={() => {
              setTab("discover");
              if (discovered.length === 0) handleDiscover();
            }}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${
              tab === "discover" ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Intelligent Job Discovery
          </button>
          <button
            onClick={() => {
              setTab("portals");
              if (!portalLinks) loadPortalLinks();
            }}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${
              tab === "portals" ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            LinkedIn & Apna Connect
          </button>
        </div>
      </div>

      {tab === "jd" ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <GlassCard className="lg:col-span-5">
            <h3 className="font-display text-base font-semibold text-white">Compare Job Description</h3>
            <form onSubmit={handleMatchJD} className="mt-4 space-y-3.5">
              <div>
                <label className="mb-1 block text-xs text-slate-400">Resume</label>
                <select
                  value={selectedResumeId}
                  onChange={(e) => setSelectedResumeId(Number(e.target.value))}
                  className="input-field"
                >
                  {resumes.length === 0 && <option value="">No resumes uploaded yet</option>}
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Job Title *</label>
                  <input
                    required
                    value={jobTitle}
                    onChange={(e) => setJobTitle(e.target.value)}
                    placeholder="Junior Data Analyst"
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Company</label>
                  <input
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    placeholder="Acme Corp"
                    className="input-field"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Paste Job Description *</label>
                <textarea
                  required
                  minLength={40}
                  rows={8}
                  value={jobDesc}
                  onChange={(e) => setJobDesc(e.target.value)}
                  placeholder="Paste required skills, responsibilities, and qualifications..."
                  className="input-field"
                />
              </div>
              <button type="submit" disabled={matching || resumes.length === 0} className="btn-primary w-full">
                {matching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Target className="h-4 w-4" />}
                Calculate Match Score
              </button>
            </form>

            {history.length > 0 && (
              <div className="mt-6 border-t border-white/10 pt-4">
                <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">Recent Matches</div>
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {history.map((m) => (
                    <button
                      key={m.id}
                      onClick={() => setActiveMatch(m)}
                      className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs ${
                        activeMatch?.id === m.id
                          ? "border-violet-500/40 bg-violet-500/15 text-white"
                          : "border-white/10 bg-slate-950/50 text-slate-300"
                      }`}
                    >
                      <span className="truncate">{m.job_title}</span>
                      <span className="font-semibold text-violet-300">{m.overall_match}%</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </GlassCard>

          <div className="lg:col-span-7">
            {!activeMatch ? (
              <EmptyState
                icon={<Target className="h-7 w-7" />}
                title="No Job Match Computed Yet"
                description="Select your resume and paste a job description to see skills overlap, semantic similarity, missing keywords, and tailored recommendations."
              />
            ) : (
              <div className="space-y-5">
                <GlassCard>
                  <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-4">
                    <div>
                      <h2 className="font-display text-xl font-bold text-white">{activeMatch.job_title}</h2>
                      <p className="text-xs text-slate-400">
                        {activeMatch.company || "Target Role"} • Engine: {activeMatch.provider_used}
                      </p>
                    </div>
                  </div>
                  <div className="mt-5 grid gap-6 md:grid-cols-3">
                    <div className="flex items-center justify-center rounded-xl border border-white/10 bg-slate-950/50 p-4">
                      <ScoreRing score={activeMatch.overall_match} label="Overall Match" size={124} />
                    </div>
                    <div className="h-52 md:col-span-2">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={matchBars}>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                          <XAxis dataKey="metric" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                          <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                          <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                          <Bar dataKey="score" fill="#3b82f6" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <p className="mt-4 rounded-xl border border-blue-500/20 bg-blue-500/5 p-3.5 text-xs leading-relaxed text-slate-200">
                    {activeMatch.explanation}
                  </p>
                </GlassCard>

                <div className="grid gap-5 md:grid-cols-2">
                  <GlassCard>
                    <h4 className="flex items-center gap-1.5 text-sm font-semibold text-emerald-300">
                      <CheckCircle2 className="h-4 w-4" /> Matched Skills ({activeMatch.matched_skills.length})
                    </h4>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {activeMatch.matched_skills.map((s) => (
                        <span key={s} className="rounded-full bg-emerald-500/15 px-2.5 py-1 text-xs text-emerald-200">
                          {s}
                        </span>
                      ))}
                    </div>
                  </GlassCard>
                  <GlassCard>
                    <h4 className="flex items-center gap-1.5 text-sm font-semibold text-rose-300">
                      <XCircle className="h-4 w-4" /> Missing Skills ({activeMatch.missing_skills.length})
                    </h4>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {activeMatch.missing_skills.map((s) => (
                        <span key={s} className="rounded-full bg-rose-500/15 px-2.5 py-1 text-xs text-rose-200">
                          {s}
                        </span>
                      ))}
                    </div>
                  </GlassCard>
                </div>

                <GlassCard>
                  <h4 className="text-sm font-semibold text-white">Requirements & Recommended Improvements</h4>
                  {activeMatch.unsatisfied_requirements.length > 0 && (
                    <ul className="mt-2 space-y-1 text-xs text-amber-200">
                      {activeMatch.unsatisfied_requirements.map((u, i) => (
                        <li key={i}>• {u}</li>
                      ))}
                    </ul>
                  )}
                  <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs text-slate-300">
                    {activeMatch.recommendations.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </GlassCard>
              </div>
            )}
          </div>
        </div>
      ) : tab === "discover" ? (
        <div className="space-y-6">
          <GlassCard>
            <form onSubmit={handleDiscover} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <input
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="Target Role (e.g. Data Analyst)"
                className="input-field lg:col-span-2"
              />
              <input
                value={prefLocation}
                onChange={(e) => setPrefLocation(e.target.value)}
                placeholder="Preferred Location"
                className="input-field"
              />
              <select value={workPref} onChange={(e) => setWorkPref(e.target.value)} className="input-field">
                <option value="Any">Any Work Mode</option>
                <option value="Remote">Remote</option>
                <option value="Hybrid">Hybrid</option>
                <option value="On-site">On-site</option>
              </select>
              <input
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
                placeholder="Extra skills (comma separated)"
                className="input-field"
              />
              <button type="submit" disabled={discovering} className="btn-primary">
                {discovering ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                Rank Jobs
              </button>
            </form>
            {engineUsed && (
              <div className="mt-3 text-xs text-slate-400">
                Ranking Engine: <span className="text-violet-300">{engineUsed}</span> • Sample benchmark dataset items are
                explicitly marked; live postings are never fabricated.
              </div>
            )}
          </GlassCard>

          <div className="grid gap-4 md:grid-cols-2">
            {discovered.map((job) => (
              <GlassCard key={String(job.id)} className="flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-display text-lg font-bold text-white">{job.title}</h3>
                        {job.is_sample_data && (
                          <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                            Sample Benchmark
                          </span>
                        )}
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-400">
                        <span className="flex items-center gap-1">
                          <Briefcase className="h-3.5 w-3.5" /> {job.company}
                        </span>
                        <span className="flex items-center gap-1">
                          <MapPin className="h-3.5 w-3.5" /> {job.location} ({job.work_mode})
                        </span>
                      </div>
                    </div>
                    <div className="rounded-xl border border-violet-500/30 bg-violet-500/15 px-3 py-1.5 text-center">
                      <div className="font-display text-lg font-bold text-violet-200">{job.match_score}%</div>
                      <div className="text-[10px] text-slate-400">Match</div>
                    </div>
                  </div>

                  <p className="mt-3 text-xs leading-relaxed text-slate-300">{job.description}</p>

                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {job.required_skills.map((s) => (
                      <span
                        key={s}
                        className={`rounded-md px-2 py-0.5 text-[11px] ${
                          job.matched_skills.includes(s)
                            ? "bg-emerald-500/15 text-emerald-200"
                            : "bg-white/5 text-slate-400"
                        }`}
                      >
                        {s}
                      </span>
                    ))}
                  </div>

                  <div className="mt-3 rounded-lg border border-white/10 bg-slate-950/60 p-2.5 text-xs text-slate-300">
                    <Sparkles className="mr-1 inline h-3.5 w-3.5 text-violet-400" />
                    <strong>Why it matches:</strong> {job.why_matches}
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-3 text-xs">
                  <span className="text-slate-400">
                    {job.experience_level} • {job.salary_range || "Compensation unlisted"}
                  </span>
                  <div className="flex gap-2">
                    <button onClick={() => trackJob(job)} className="btn-secondary px-3 py-1.5 text-xs">
                      <PlusCircle className="h-3.5 w-3.5" /> Save to Tracker
                    </button>
                    {job.apply_url && (
                      <a
                        href={job.apply_url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn-primary px-3 py-1.5 text-xs"
                      >
                        Apply
                      </a>
                    )}
                  </div>
                </div>
              </GlassCard>
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex items-start gap-3 rounded-xl border border-blue-500/25 bg-blue-500/10 px-4 py-3 text-xs text-blue-200">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-blue-400" />
            <span>
              <strong>Safe Assisted Apply:</strong> To protect your accounts from bans and CAPTCHAs, AI Career Copilot never asks for
              LinkedIn/Apna passwords or submits forms via bots. Instead, connect your profile links below to launch pre-filtered live searches,
              generate instant match scores + tailored pitches, and auto-log applications in one workflow.
            </span>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            {/* Connect LinkedIn & Apna Profiles */}
            <GlassCard className="lg:col-span-5">
              <h3 className="flex items-center gap-2 font-display text-base font-semibold text-white">
                <Link2 className="h-4 w-4 text-violet-400" /> Connect LinkedIn & Apna Profiles
              </h3>
              <form onSubmit={handleSavePortalProfiles} className="mt-4 space-y-3">
                <div>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="text-slate-300">LinkedIn Profile URL</span>
                    <span className={linkedinUrl.trim() ? "text-emerald-400" : "text-slate-500"}>
                      {linkedinUrl.trim() ? "Connected" : "Not connected"}
                    </span>
                  </div>
                  <input
                    value={linkedinUrl}
                    onChange={(e) => setLinkedinUrl(e.target.value)}
                    placeholder="https://www.linkedin.com/in/your-profile"
                    className="input-field text-xs"
                  />
                </div>
                <div>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="text-slate-300">Apna Profile URL</span>
                    <span className={apnaUrl.trim() ? "text-emerald-400" : "text-slate-500"}>
                      {apnaUrl.trim() ? "Connected" : "Not connected"}
                    </span>
                  </div>
                  <input
                    value={apnaUrl}
                    onChange={(e) => setApnaUrl(e.target.value)}
                    placeholder="https://apna.co/profile/..."
                    className="input-field text-xs"
                  />
                </div>
                <button type="submit" disabled={savingPortals} className="btn-secondary w-full text-xs">
                  {savingPortals && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  Save Portal Connections
                </button>
              </form>
            </GlassCard>

            {/* Smart Job Search Launcher */}
            <GlassCard className="lg:col-span-7">
              <h3 className="flex items-center gap-2 font-display text-base font-semibold text-white">
                <Search className="h-4 w-4 text-blue-400" /> Smart LinkedIn & Apna Search Launcher
              </h3>
              <form onSubmit={loadPortalLinks} className="mt-4 grid gap-3 sm:grid-cols-4">
                <input
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="Target Role"
                  className="input-field text-xs sm:col-span-2"
                />
                <input
                  value={prefLocation}
                  onChange={(e) => setPrefLocation(e.target.value)}
                  placeholder="City / India / Remote"
                  className="input-field text-xs"
                />
                <button type="submit" disabled={loadingPortals} className="btn-primary text-xs">
                  {loadingPortals ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Search className="h-3.5 w-3.5" />}
                  Refresh Links
                </button>
              </form>

              {portalLinks && (
                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  {portalLinks.portals.map((p) => (
                    <div key={p.id} className="rounded-xl border border-white/10 bg-slate-950/60 p-4">
                      <div className="flex items-center justify-between">
                        <span className="font-display text-sm font-bold text-white">{p.name}</span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                            p.is_connected ? "bg-emerald-500/20 text-emerald-300" : "bg-white/10 text-slate-400"
                          }`}
                        >
                          {p.is_connected ? "Profile Linked" : "Ready"}
                        </span>
                      </div>
                      <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{p.description}</p>
                      <div className="mt-3 flex flex-wrap gap-2">
                        <a
                          href={p.search_url}
                          target="_blank"
                          rel="noreferrer"
                          className="btn-primary px-3 py-1.5 text-xs"
                        >
                          <ExternalLink className="h-3.5 w-3.5" /> Search {p.id === "linkedin" ? "LinkedIn" : "Apna"}
                        </a>
                        {p.profile_url && /^https?:\/\//i.test(p.profile_url) && (
                          <a
                            href={p.profile_url}
                            target="_blank"
                            rel="noreferrer"
                            className="btn-secondary px-3 py-1.5 text-xs"
                          >
                            My Profile
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </GlassCard>
          </div>

          {/* Quick-Apply Copilot */}
          <div className="grid gap-6 lg:grid-cols-12">
            <GlassCard className="lg:col-span-6">
              <h3 className="flex items-center gap-2 font-display text-base font-semibold text-white">
                <Sparkles className="h-4 w-4 text-emerald-400" /> Quick-Apply Copilot (LinkedIn & Apna)
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Found a job on LinkedIn or Apna? Paste it here to score fit, generate a recruiter message + cover letter, and log it in one step.
              </p>
              <form onSubmit={handleQuickApplyPrep} className="mt-4 space-y-3">
                <div className="grid gap-3 sm:grid-cols-3">
                  <select
                    value={qaPlatform}
                    onChange={(e) => setQaPlatform(e.target.value as typeof qaPlatform)}
                    className="input-field text-xs"
                  >
                    <option value="LinkedIn">LinkedIn</option>
                    <option value="Apna">Apna</option>
                    <option value="Other">Other Portal</option>
                  </select>
                  <input
                    required
                    value={qaJobTitle}
                    onChange={(e) => setQaJobTitle(e.target.value)}
                    placeholder="Job Title *"
                    className="input-field text-xs"
                  />
                  <input
                    required
                    value={qaCompany}
                    onChange={(e) => setQaCompany(e.target.value)}
                    placeholder="Company *"
                    className="input-field text-xs"
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <input
                    value={qaJobUrl}
                    onChange={(e) => setQaJobUrl(e.target.value)}
                    placeholder="Job Posting URL (https://linkedin.com/... or apna.co/...)"
                    className="input-field text-xs"
                  />
                  <input
                    value={qaLocation}
                    onChange={(e) => setQaLocation(e.target.value)}
                    placeholder="Location (optional)"
                    className="input-field text-xs"
                  />
                </div>
                <textarea
                  required
                  minLength={40}
                  rows={5}
                  value={qaJobDesc}
                  onChange={(e) => setQaJobDesc(e.target.value)}
                  placeholder="Paste the LinkedIn or Apna job description here..."
                  className="input-field text-xs"
                />
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <label className="flex items-center gap-2 text-xs text-slate-300">
                    <input
                      type="checkbox"
                      checked={qaLogApp}
                      onChange={(e) => setQaLogApp(e.target.checked)}
                      className="rounded border-white/20"
                    />
                    Auto-save to Application Tracker as
                    <select
                      value={qaStatus}
                      onChange={(e) => setQaStatus(e.target.value as typeof qaStatus)}
                      disabled={!qaLogApp}
                      className="rounded border border-white/10 bg-slate-950 px-2 py-1 text-xs"
                    >
                      <option value="Applied">Applied</option>
                      <option value="Wishlist">Wishlist</option>
                    </select>
                  </label>
                  <button type="submit" disabled={qaPreparing || resumes.length === 0} className="btn-primary text-xs">
                    {qaPreparing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                    Prepare Pitch & Log Job
                  </button>
                </div>
              </form>
            </GlassCard>

            <div className="lg:col-span-6">
              {!qaResult ? (
                <EmptyState
                  icon={<Link2 className="h-7 w-7" />}
                  title="Ready for Assisted Apply"
                  description="Launch LinkedIn or Apna above, paste any promising job description on the left, and get your match score, copyable recruiter pitch, and cover letter in one click."
                />
              ) : (
                <GlassCard className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3">
                    <div>
                      <h4 className="font-display text-base font-bold text-white">
                        {qaResult.match.job_title} @ {qaResult.match.company}
                      </h4>
                      <p className="text-xs text-slate-400">
                        Platform: {qaResult.platform} • Match: {qaResult.match.overall_match}%
                      </p>
                    </div>
                    {qaResult.job_url && /^https?:\/\//i.test(qaResult.job_url) && (
                      <a
                        href={qaResult.job_url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn-primary px-3 py-1.5 text-xs"
                      >
                        <ExternalLink className="h-3.5 w-3.5" /> Open & Apply Now
                      </a>
                    )}
                  </div>

                  <div className="rounded-xl border border-violet-500/25 bg-violet-500/5 p-3 text-xs text-slate-200">
                    <div className="mb-1.5 flex items-center justify-between">
                      <span className="font-semibold text-violet-300">Recruiter / Easy-Apply Note</span>
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(qaResult.recruiter_note);
                          notify("Recruiter note copied!", "success");
                        }}
                        className="inline-flex items-center gap-1 text-[11px] text-slate-300 hover:text-white"
                      >
                        <Copy className="h-3 w-3" /> Copy
                      </button>
                    </div>
                    {qaResult.recruiter_note}
                  </div>

                  <div className="rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs leading-relaxed whitespace-pre-wrap text-slate-200 max-h-56 overflow-y-auto">
                    <div className="mb-1.5 flex items-center justify-between">
                      <span className="font-semibold text-blue-300">Tailored Cover Letter</span>
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(qaResult.cover_letter.content);
                          notify("Cover letter copied!", "success");
                        }}
                        className="inline-flex items-center gap-1 text-[11px] text-slate-300 hover:text-white"
                      >
                        <Copy className="h-3 w-3" /> Copy
                      </button>
                    </div>
                    {qaResult.cover_letter.content}
                  </div>
                </GlassCard>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
