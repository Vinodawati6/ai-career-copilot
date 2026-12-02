import React, { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { Copy, Download, FileText, Loader2, Save, Sparkles, Trash2, Wand2 } from "lucide-react";
import { api, downloadProtectedFile, getApiError } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { GlassCard } from "../components/ui/GlassCard";
import type { CoverLetter, GeneratedResume, ResumeContentData, ResumeItem } from "../types";

const EMPTY_CONTENT: ResumeContentData = {
  full_name: "",
  headline: "",
  email: "",
  phone: "",
  location: "",
  links: "",
  summary: "",
  skills: [],
  experience: [],
  projects: [],
  education: [],
  certifications: [],
};

export const ResumeBuilderPage: React.FC = () => {
  const { user } = useAuth();
  const { notify } = useToast();
  const location = useLocation();
  const [savedResumes, setSavedResumes] = useState<GeneratedResume[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [title, setTitle] = useState("Tailored ATS Resume");
  const [targetRole, setTargetRole] = useState("Data Analyst");
  const [template, setTemplate] = useState<"modern_ats" | "executive_classic" | "technical_minimal">("modern_ats");
  const [content, setContent] = useState<ResumeContentData>({ ...EMPTY_CONTENT, full_name: user?.full_name || "", email: user?.email || "" });

  const [jobDescTailor, setJobDescTailor] = useState("");
  const [saving, setSaving] = useState(false);
  const [tailoring, setTailoring] = useState(false);

  // Cover letter state
  const [clJobTitle, setClJobTitle] = useState("Data Analyst");
  const [clCompany, setClCompany] = useState("");
  const [clJD, setClJD] = useState("");
  const [clGenerating, setClGenerating] = useState(false);
  const [coverLetters, setCoverLetters] = useState<CoverLetter[]>([]);
  const [selectedClId, setSelectedClId] = useState<number | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [genRes, uploadedRes, clRes] = await Promise.all([
          api.get<GeneratedResume[]>("/builder/resumes"),
          api.get<ResumeItem[]>("/resumes"),
          api.get<CoverLetter[]>("/builder/cover-letters"),
        ]);
        setSavedResumes(genRes.data);
        setCoverLetters(clRes.data);
        if (clRes.data.length > 0) setSelectedClId(clRes.data[0].id);

        const navState = location.state as {
          fromAnalyzer?: boolean;
          targetRole?: string;
          content?: ResumeContentData;
        } | null;

        if (navState?.fromAnalyzer && navState.content) {
          setActiveId(null);
          setTitle("Analyzer Tailored Draft");
          if (navState.targetRole) setTargetRole(navState.targetRole);
          setContent(navState.content);
        } else if (genRes.data.length > 0) {
          const first = genRes.data[0];
          setActiveId(first.id);
          setTitle(first.title);
          setTargetRole(first.target_role);
          setTemplate(first.template_name);
          setContent(first.content_json);
        } else if (uploadedRes.data.length > 0) {
          const pd = uploadedRes.data[0].parsed_data;
          setContent({
            full_name: pd.contact?.name || user?.full_name || "",
            headline: "Aspiring Data & AI Professional",
            email: pd.contact?.email || user?.email || "",
            phone: pd.contact?.phone || "",
            location: pd.contact?.location || "",
            links: (pd.contact?.links || []).join(" | "),
            summary: pd.summary || "",
            skills: pd.skills || [],
            experience: pd.experience || [],
            projects: pd.projects || [],
            education: pd.education || [],
            certifications: pd.certifications || [],
          });
        }
      } catch (err) {
        notify(getApiError(err, "Failed to load resume builder data."), "error");
      }
    })();
  }, [location.state, notify, user]);

  const handleSave = async (): Promise<number | null> => {
    setSaving(true);
    try {
      const payload = { title, target_role: targetRole, template_name: template, content_json: content };
      let saved: GeneratedResume;
      if (activeId) {
        const { data } = await api.put<GeneratedResume>(`/builder/resumes/${activeId}`, payload);
        saved = data;
      } else {
        const { data } = await api.post<GeneratedResume>("/builder/resumes", payload);
        saved = data;
      }
      setActiveId(saved.id);
      setSavedResumes((prev) => [saved, ...prev.filter((r) => r.id !== saved.id)]);
      notify("Resume saved!", "success");
      return saved.id;
    } catch (err) {
      notify(getApiError(err, "Failed to save resume."), "error");
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async (format: "pdf" | "docx") => {
    let id = activeId;
    if (!id) {
      id = await handleSave();
    } else {
      await handleSave();
    }
    if (!id) return;
    try {
      const safeName = title.replace(/\s+/g, "_") || "resume";
      await downloadProtectedFile(`/builder/resumes/${id}/export/${format}`, `${safeName}.${format}`);
      notify(`Downloaded ${format.toUpperCase()} resume!`, "success");
    } catch (err) {
      notify(getApiError(err, `Could not export ${format.toUpperCase()}.`), "error");
    }
  };

  const handleTailor = async () => {
    setTailoring(true);
    try {
      const { data } = await api.post<{
        professional_summary: string;
        skills_ordered: string[];
        enhanced_experience_bullets: string[];
        enhanced_project_descriptions: string[];
      }>("/builder/tailor", {
        target_role: targetRole,
        job_description: jobDescTailor,
        content_json: content,
      });
      setContent((prev) => ({
        ...prev,
        summary: data.professional_summary || prev.summary,
        skills: data.skills_ordered?.length ? data.skills_ordered : prev.skills,
        experience: data.enhanced_experience_bullets?.length ? data.enhanced_experience_bullets : prev.experience,
        projects: data.enhanced_project_descriptions?.length ? data.enhanced_project_descriptions : prev.projects,
      }));
      notify("Resume tailored strictly from your factual profile!", "success");
    } catch (err) {
      notify(getApiError(err, "AI tailoring failed."), "error");
    } finally {
      setTailoring(false);
    }
  };

  const handleCoverLetter = async (e: React.FormEvent) => {
    e.preventDefault();
    setClGenerating(true);
    try {
      const { data } = await api.post<CoverLetter>("/builder/cover-letters", {
        job_title: clJobTitle,
        company_name: clCompany,
        job_description: clJD,
      });
      setCoverLetters((prev) => [data, ...prev]);
      setSelectedClId(data.id);
      notify("Cover letter generated!", "success");
    } catch (err) {
      notify(getApiError(err, "Cover letter generation failed."), "error");
    } finally {
      setClGenerating(false);
    }
  };

  const handleDeleteVersion = async (id: number) => {
    try {
      await api.delete(`/builder/resumes/${id}`);
      const remaining = savedResumes.filter((r) => r.id !== id);
      setSavedResumes(remaining);
      if (activeId === id) {
        if (remaining.length > 0) {
          setActiveId(remaining[0].id);
          setTitle(remaining[0].title);
          setTargetRole(remaining[0].target_role);
          setTemplate(remaining[0].template_name);
          setContent(remaining[0].content_json);
        } else {
          setActiveId(null);
        }
      }
      notify("Saved resume version deleted.", "info");
    } catch (err) {
      notify(getApiError(err, "Could not delete resume version."), "error");
    }
  };

  const linesToArr = (txt: string) => txt.split("\n").map((s) => s.trim()).filter(Boolean);
  const headingColorClass =
    template === "modern_ats"
      ? "text-blue-800"
      : template === "technical_minimal"
        ? "text-indigo-700"
        : "text-slate-900";
  const activeCoverLetter = coverLetters.find((c) => c.id === selectedClId) || coverLetters[0] || null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">AI Resume & Cover Letter Builder</h1>
          <p className="mt-1 text-sm text-slate-400">
            Edit ATS-friendly templates, tailor ethically without inventing experience, and export real PDF/DOCX files.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={handleSave} disabled={saving} className="btn-secondary">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Save
          </button>
          <button onClick={() => handleDownload("pdf")} className="btn-primary">
            <Download className="h-4 w-4" /> Export PDF
          </button>
          <button onClick={() => handleDownload("docx")} className="btn-secondary">
            <FileText className="h-4 w-4" /> Export DOCX
          </button>
        </div>
      </div>

      {savedResumes.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-400">Saved Versions:</span>
          {savedResumes.map((r) => (
            <div
              key={r.id}
              className={`inline-flex items-center gap-1 rounded-lg border px-3 py-1 text-xs ${
                activeId === r.id ? "border-violet-500/50 bg-violet-500/20 text-white" : "border-white/10 text-slate-400"
              }`}
            >
              <button
                onClick={() => {
                  setActiveId(r.id);
                  setTitle(r.title);
                  setTargetRole(r.target_role);
                  setTemplate(r.template_name);
                  setContent(r.content_json);
                }}
                className="hover:text-white"
              >
                {r.title}
              </button>
              <button
                onClick={() => handleDeleteVersion(r.id)}
                className="ml-1 text-slate-500 hover:text-rose-400"
                title="Delete saved version"
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          ))}
          <button
            onClick={() => {
              setActiveId(null);
              setTitle("New Tailored Resume");
            }}
            className="rounded-lg border border-dashed border-white/20 px-3 py-1 text-xs text-slate-300 hover:border-white/40"
          >
            + New Version
          </button>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Editor */}
        <div className="space-y-4 lg:col-span-6">
          <GlassCard className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-3">
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Version Title" className="input-field" />
              <input value={targetRole} onChange={(e) => setTargetRole(e.target.value)} placeholder="Target Role" className="input-field" />
              <select
                value={template}
                onChange={(e) => setTemplate(e.target.value as typeof template)}
                className="input-field"
              >
                <option value="modern_ats">Modern ATS</option>
                <option value="executive_classic">Executive Classic</option>
                <option value="technical_minimal">Technical Minimal</option>
              </select>
            </div>

            <div className="rounded-xl border border-violet-500/25 bg-violet-500/5 p-3">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-semibold text-violet-200">AI Fact-Grounded Tailoring</span>
                <button onClick={handleTailor} disabled={tailoring} className="btn-primary px-3 py-1.5 text-xs">
                  {tailoring ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wand2 className="h-3.5 w-3.5" />}
                  Tailor for Role
                </button>
              </div>
              <textarea
                rows={2}
                value={jobDescTailor}
                onChange={(e) => setJobDescTailor(e.target.value)}
                placeholder="Optional: Paste target job description to reorder skills & refine wording..."
                className="input-field text-xs"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <input value={content.full_name} onChange={(e) => setContent({ ...content, full_name: e.target.value })} placeholder="Full Name" className="input-field" />
              <input value={content.headline} onChange={(e) => setContent({ ...content, headline: e.target.value })} placeholder="Headline" className="input-field" />
              <input value={content.email} onChange={(e) => setContent({ ...content, email: e.target.value })} placeholder="Email" className="input-field" />
              <input value={content.phone} onChange={(e) => setContent({ ...content, phone: e.target.value })} placeholder="Phone" className="input-field" />
              <input value={content.location} onChange={(e) => setContent({ ...content, location: e.target.value })} placeholder="Location" className="input-field" />
              <input value={content.links} onChange={(e) => setContent({ ...content, links: e.target.value })} placeholder="GitHub | LinkedIn" className="input-field" />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">Professional Summary</label>
              <textarea rows={3} value={content.summary} onChange={(e) => setContent({ ...content, summary: e.target.value })} className="input-field" />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">Skills (comma separated)</label>
              <input
                value={content.skills.join(", ")}
                onChange={(e) =>
                  setContent({
                    ...content,
                    skills: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                  })
                }
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">Experience (one bullet per line)</label>
              <textarea
                rows={4}
                value={content.experience.join("\n")}
                onChange={(e) => setContent({ ...content, experience: linesToArr(e.target.value) })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">Projects (one entry per line)</label>
              <textarea
                rows={4}
                value={content.projects.join("\n")}
                onChange={(e) => setContent({ ...content, projects: linesToArr(e.target.value) })}
                className="input-field"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs text-slate-400">Education (one per line)</label>
                <textarea
                  rows={3}
                  value={content.education.join("\n")}
                  onChange={(e) => setContent({ ...content, education: linesToArr(e.target.value) })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Certifications (one per line)</label>
                <textarea
                  rows={3}
                  value={content.certifications.join("\n")}
                  onChange={(e) => setContent({ ...content, certifications: linesToArr(e.target.value) })}
                  className="input-field"
                />
              </div>
            </div>
          </GlassCard>
        </div>

        {/* Live ATS Paper Preview */}
        <div className="space-y-6 lg:col-span-6">
          <div
            className={`rounded-2xl bg-white p-8 text-slate-900 shadow-2xl ${
              template === "executive_classic" ? "font-serif" : "font-sans"
            }`}
          >
            <div
              className={`border-b-2 pb-3 ${
                template === "modern_ats"
                  ? "border-blue-700"
                  : template === "technical_minimal"
                    ? "border-indigo-700"
                    : "border-slate-800"
              }`}
            >
              <h2 className="text-2xl font-bold text-slate-900">{content.full_name || "Your Name"}</h2>
              {content.headline && <div className="text-sm font-semibold text-slate-700">{content.headline}</div>}
              <div className="mt-1 text-xs text-slate-600">
                {[content.email, content.phone, content.location, content.links].filter(Boolean).join(" | ")}
              </div>
            </div>

            {content.summary && (
              <div className="mt-4">
                <h3 className={`text-xs font-bold uppercase tracking-wider ${headingColorClass}`}>Professional Summary</h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-800">{content.summary}</p>
              </div>
            )}

            {content.skills.length > 0 && (
              <div className="mt-4">
                <h3 className={`text-xs font-bold uppercase tracking-wider ${headingColorClass}`}>Technical Skills</h3>
                <p className="mt-1 text-xs text-slate-800">{content.skills.join(" • ")}</p>
              </div>
            )}

            {content.experience.length > 0 && (
              <div className="mt-4">
                <h3 className={`text-xs font-bold uppercase tracking-wider ${headingColorClass}`}>Experience</h3>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-800">
                  {content.experience.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              </div>
            )}

            {content.projects.length > 0 && (
              <div className="mt-4">
                <h3 className={`text-xs font-bold uppercase tracking-wider ${headingColorClass}`}>Projects</h3>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-800">
                  {content.projects.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              </div>
            )}

            {content.education.length > 0 && (
              <div className="mt-4">
                <h3 className={`text-xs font-bold uppercase tracking-wider ${headingColorClass}`}>Education</h3>
                <ul className="mt-1 space-y-1 text-xs text-slate-800">
                  {content.education.map((ed, i) => (
                    <li key={i}>{ed}</li>
                  ))}
                </ul>
              </div>
            )}

            {content.certifications.length > 0 && (
              <div className="mt-4">
                <h3 className={`text-xs font-bold uppercase tracking-wider ${headingColorClass}`}>Certifications</h3>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-800">
                  {content.certifications.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Cover Letter Generator */}
          <GlassCard>
            <h3 className="font-display text-base font-semibold text-white">AI Cover Letter Generator</h3>
            <form onSubmit={handleCoverLetter} className="mt-3 space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <input required value={clJobTitle} onChange={(e) => setClJobTitle(e.target.value)} placeholder="Job Title" className="input-field" />
                <input required value={clCompany} onChange={(e) => setClCompany(e.target.value)} placeholder="Company Name" className="input-field" />
              </div>
              <textarea rows={3} value={clJD} onChange={(e) => setClJD(e.target.value)} placeholder="Optional job description..." className="input-field" />
              <button type="submit" disabled={clGenerating} className="btn-primary text-xs">
                {clGenerating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                Generate Grounded Cover Letter
              </button>
            </form>
            {coverLetters.length > 1 && (
              <div className="mt-4 flex flex-wrap gap-1.5">
                {coverLetters.slice(0, 6).map((cl) => (
                  <button
                    key={cl.id}
                    onClick={() => setSelectedClId(cl.id)}
                    className={`rounded-lg border px-2.5 py-1 text-[11px] ${
                      activeCoverLetter?.id === cl.id
                        ? "border-violet-500/50 bg-violet-500/20 text-white"
                        : "border-white/10 text-slate-400"
                    }`}
                  >
                    {cl.job_title} @ {cl.company_name}
                  </button>
                ))}
              </div>
            )}
            {activeCoverLetter && (
              <div className="mt-4 rounded-xl border border-white/10 bg-slate-950/70 p-4 text-xs leading-relaxed whitespace-pre-wrap text-slate-200">
                <div className="mb-2 flex items-center justify-between">
                  <span className="font-semibold text-violet-300">
                    {activeCoverLetter.job_title} @ {activeCoverLetter.company_name}
                  </span>
                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(activeCoverLetter.content);
                      notify("Cover letter copied!", "success");
                    }}
                    className="inline-flex items-center gap-1 rounded border border-white/10 px-2 py-1 text-[11px] text-slate-300 hover:text-white"
                  >
                    <Copy className="h-3 w-3" /> Copy
                  </button>
                </div>
                {activeCoverLetter.content}
              </div>
            )}
          </GlassCard>
        </div>
      </div>
    </div>
  );
};
