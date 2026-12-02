import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Copy,
  FileSearch,
  Loader2,
  RefreshCw,
  Star,
  Trash2,
  Upload,
} from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";
import { EmptyState, GlassCard, ScoreRing, SkeletonCard } from "../components/ui/GlassCard";
import type { ResumeItem } from "../types";

export const ResumeAnalyzerPage: React.FC = () => {
  const { notify } = useToast();
  const navigate = useNavigate();
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [selected, setSelected] = useState<ResumeItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);

  const [targetRole, setTargetRole] = useState("");
  const [pasteMode, setPasteMode] = useState(false);
  const [pasteTitle, setPasteTitle] = useState("");
  const [pasteText, setPasteText] = useState("");

  const fetchResumes = useCallback(async () => {
    try {
      const { data } = await api.get<ResumeItem[]>("/resumes");
      setResumes(data);
      if (data.length > 0) {
        setSelected((prev) => (prev ? data.find((d) => d.id === prev.id) || data[0] : data[0]));
      } else {
        setSelected(null);
      }
    } catch (err) {
      notify(getApiError(err, "Could not load resumes."), "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    fetchResumes();
  }, [fetchResumes]);

  const handleFileUpload = async (file: File) => {
    setAnalyzing(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("title", file.name.replace(/\.(pdf|docx)$/i, ""));
      if (targetRole.trim()) form.append("target_role", targetRole.trim());
      const { data } = await api.post<ResumeItem>("/resumes/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      notify("Resume parsed and analyzed!", "success");
      await fetchResumes();
      setSelected(data);
    } catch (err) {
      notify(getApiError(err, "Resume upload failed."), "error");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleTextAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setAnalyzing(true);
    try {
      const { data } = await api.post<ResumeItem>("/resumes/text", {
        title: pasteTitle || "Pasted Resume",
        raw_text: pasteText,
        target_role: targetRole.trim(),
      });
      notify("Resume text analyzed!", "success");
      setPasteMode(false);
      setPasteTitle("");
      setPasteText("");
      await fetchResumes();
      setSelected(data);
    } catch (err) {
      notify(getApiError(err, "Could not analyze resume text."), "error");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleReanalyze = async (resumeId: number) => {
    setAnalyzing(true);
    try {
      const params = targetRole.trim() ? { target_role: targetRole.trim() } : undefined;
      await api.post(`/resumes/${resumeId}/analyze`, null, { params });
      notify("Re-analysis complete!", "success");
      await fetchResumes();
    } catch (err) {
      notify(getApiError(err, "Re-analysis failed."), "error");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSetPrimary = async (resumeId: number) => {
    try {
      await api.patch(`/resumes/${resumeId}/primary`);
      notify("Primary resume updated!", "success");
      await fetchResumes();
    } catch (err) {
      notify(getApiError(err, "Could not set primary resume."), "error");
    }
  };

  const handleSendToBuilder = () => {
    if (!selected || !analysis) return;
    navigate("/resume-builder", {
      state: {
        fromAnalyzer: true,
        targetRole: targetRole.trim() || "Target Role",
        content: {
          full_name: selected.parsed_data.contact?.name || "",
          headline: targetRole.trim() || "Aspiring AI & Data Professional",
          email: selected.parsed_data.contact?.email || "",
          phone: selected.parsed_data.contact?.phone || "",
          location: selected.parsed_data.contact?.location || "",
          links: (selected.parsed_data.contact?.links || []).join(" | "),
          summary: analysis.rewritten_summary || selected.parsed_data.summary || "",
          skills: selected.parsed_data.skills || [],
          experience: selected.parsed_data.experience?.length
            ? selected.parsed_data.experience
            : analysis.suggested_bullets || [],
          projects: selected.parsed_data.projects || [],
          education: selected.parsed_data.education || [],
          certifications: selected.parsed_data.certifications || [],
        },
      },
    });
  };

  const handleDelete = async (resumeId: number) => {
    try {
      await api.delete(`/resumes/${resumeId}`);
      notify("Resume deleted.", "info");
      await fetchResumes();
    } catch (err) {
      notify(getApiError(err, "Delete failed."), "error");
    }
  };

  const copyText = (text: string) => {
    navigator.clipboard.writeText(text);
    notify("Copied to clipboard!", "success");
  };

  const analysis = selected?.latest_analysis;
  const sectionChartData = analysis
    ? Object.entries(analysis.section_scores).map(([name, score]) => ({
        section: name.charAt(0).toUpperCase() + name.slice(1),
        score,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">AI Resume Analyzer</h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload a PDF or DOCX resume to extract structured sections, inspect ATS estimates, and improve clarity.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            placeholder="Target Role (e.g. Data Analyst)"
            className="input-field w-48 py-2 text-xs"
          />
          <button onClick={() => setPasteMode(!pasteMode)} className="btn-secondary">
            {pasteMode ? "Cancel Paste" : "Paste Resume Text"}
          </button>
          <label className="btn-primary cursor-pointer">
            {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
            Upload PDF / DOCX
            <input
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              disabled={analyzing}
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFileUpload(f);
                e.target.value = "";
              }}
            />
          </label>
        </div>
      </div>

      {/* Explicit ATS Estimate Disclaimer */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-500/25 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
        <span>
          <strong>Transparency Notice:</strong> ATS compatibility scores shown here are AI/NLP estimates based on structure,
          keyword coverage, and clarity—not official scores from any specific employer Applicant Tracking System.
        </span>
      </div>

      {pasteMode && (
        <GlassCard>
          <form onSubmit={handleTextAnalyze} className="space-y-4">
            <h3 className="font-display text-base font-semibold text-white">Paste Resume Content</h3>
            <input
              type="text"
              value={pasteTitle}
              onChange={(e) => setPasteTitle(e.target.value)}
              placeholder="Resume Title (e.g., Data Analyst Resume)"
              className="input-field"
            />
            <textarea
              required
              minLength={50}
              rows={8}
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
              placeholder="Paste your full resume text here..."
              className="input-field"
            />
            <button type="submit" disabled={analyzing} className="btn-primary">
              {analyzing && <Loader2 className="h-4 w-4 animate-spin" />}
              Parse & Analyze Resume
            </button>
          </form>
        </GlassCard>
      )}

      {loading ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <SkeletonCard />
          <SkeletonCard className="lg:col-span-2" />
        </div>
      ) : resumes.length === 0 ? (
        <EmptyState
          icon={<FileSearch className="h-7 w-7" />}
          title="No Resumes Analyzed Yet"
          description="Upload a PDF or DOCX resume (or paste text) to extract skills, projects, education, and receive an ATS compatibility estimate."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Saved Resumes List */}
          <div className="space-y-3 lg:col-span-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Your Resumes</h3>
            {resumes.map((r) => (
              <div
                key={r.id}
                onClick={() => setSelected(r)}
                className={`cursor-pointer rounded-xl border p-3.5 transition ${
                  selected?.id === r.id
                    ? "border-violet-500/50 bg-violet-500/15"
                    : "border-white/10 bg-slate-900/50 hover:border-white/20"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className="truncate text-sm font-semibold text-white">{r.title}</span>
                        {r.is_primary && (
                          <span className="rounded bg-violet-500/25 px-1.5 py-0.5 text-[10px] font-medium text-violet-200">
                            Primary
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 truncate text-xs text-slate-400">
                        {r.file_type.toUpperCase()} • ATS Est: {r.latest_analysis?.ats_score_estimate ?? "--"}/100
                      </div>
                    </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(r.id);
                    }}
                    className="rounded p-1 text-slate-500 hover:bg-white/10 hover:text-rose-400"
                    title="Delete resume"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Analysis Workspace */}
          {selected && analysis && (
            <div className="space-y-6 lg:col-span-9">
              <GlassCard>
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-5">
                  <div>
                    <h2 className="font-display text-xl font-bold text-white">{selected.title}</h2>
                    <p className="text-xs text-slate-400">
                      Engine: {analysis.provider_used} • {selected.parsed_data.skills?.length || 0} skills extracted
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {!selected.is_primary && (
                      <button
                        onClick={() => handleSetPrimary(selected.id)}
                        className="btn-secondary text-xs"
                      >
                        <Star className="h-3.5 w-3.5" /> Set as Primary
                      </button>
                    )}
                    <button onClick={handleSendToBuilder} className="btn-secondary text-xs">
                      <ArrowRight className="h-3.5 w-3.5" /> Send to Builder
                    </button>
                    <button
                      onClick={() => handleReanalyze(selected.id)}
                      disabled={analyzing}
                      className="btn-secondary text-xs"
                    >
                      {analyzing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
                      Re-Run Analysis
                    </button>
                  </div>
                </div>

                <div className="mt-6 grid gap-6 md:grid-cols-3">
                  <div className="flex flex-col items-center justify-center rounded-xl border border-white/10 bg-slate-950/50 p-4">
                    <ScoreRing score={analysis.ats_score_estimate} label="ATS Score (Estimate)" size={130} />
                    <p className="mt-2 text-center text-[11px] text-slate-500">Estimated heuristic + AI score</p>
                  </div>
                  <div className="h-56 md:col-span-2">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={sectionChartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                        <XAxis dataKey="section" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                        <Bar dataKey="score" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </GlassCard>

              <div className="grid gap-6 md:grid-cols-2">
                <GlassCard>
                  <h3 className="flex items-center gap-2 font-display text-base font-semibold text-emerald-300">
                    <CheckCircle2 className="h-4 w-4" /> Strengths
                  </h3>
                  <ul className="mt-3 space-y-2 text-sm text-slate-300">
                    {analysis.strengths.map((s, i) => (
                      <li key={i} className="rounded-lg bg-emerald-500/5 px-3 py-2 text-xs leading-relaxed">
                        {s}
                      </li>
                    ))}
                  </ul>
                </GlassCard>

                <GlassCard>
                  <h3 className="flex items-center gap-2 font-display text-base font-semibold text-amber-300">
                    <AlertTriangle className="h-4 w-4" /> Gaps & Weaknesses
                  </h3>
                  <ul className="mt-3 space-y-2 text-sm text-slate-300">
                    {analysis.weaknesses.map((w, i) => (
                      <li key={i} className="rounded-lg bg-amber-500/5 px-3 py-2 text-xs leading-relaxed">
                        {w}
                      </li>
                    ))}
                  </ul>
                </GlassCard>
              </div>

              <GlassCard>
                <h3 className="font-display text-base font-semibold text-white">Missing Keywords & Recommendations</h3>
                <div className="mt-3 flex flex-wrap gap-2">
                  {analysis.missing_keywords.map((kw) => (
                    <span
                      key={kw}
                      className="rounded-full border border-rose-500/30 bg-rose-500/10 px-3 py-1 text-xs font-medium text-rose-200"
                    >
                      + {kw}
                    </span>
                  ))}
                </div>
                <ul className="mt-4 list-disc space-y-1.5 pl-5 text-xs text-slate-300">
                  {analysis.recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
                <p className="mt-4 rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs text-slate-400">
                  <strong className="text-slate-200">Grammar & Clarity:</strong> {analysis.grammar_clarity_feedback}
                </p>
              </GlassCard>

              <GlassCard>
                <div className="flex items-center justify-between">
                  <h3 className="font-display text-base font-semibold text-white">Rewritten Professional Summary</h3>
                  <button onClick={() => copyText(analysis.rewritten_summary)} className="btn-secondary px-2.5 py-1.5 text-xs">
                    <Copy className="h-3.5 w-3.5" /> Copy
                  </button>
                </div>
                <p className="mt-3 rounded-xl border border-violet-500/20 bg-violet-500/5 p-4 text-sm leading-relaxed text-slate-200">
                  {analysis.rewritten_summary}
                </p>

                <h4 className="mt-5 text-sm font-semibold text-white">Suggested Fact-Grounded Resume Bullets</h4>
                <div className="mt-2 space-y-2">
                  {analysis.suggested_bullets.map((b, idx) => (
                    <div key={idx} className="flex items-start justify-between gap-3 rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs text-slate-300">
                      <span>• {b}</span>
                      <button onClick={() => copyText(b)} className="shrink-0 text-slate-400 hover:text-white">
                        <Copy className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              </GlassCard>

              <GlassCard>
                <h3 className="font-display text-base font-semibold text-white">Extracted Resume Structure</h3>
                <div className="mt-4 grid gap-4 text-xs md:grid-cols-2">
                  <div className="rounded-xl border border-white/10 bg-slate-950/50 p-4">
                    <div className="font-semibold text-violet-300">Contact & Links</div>
                    <div className="mt-2 space-y-1 text-slate-300">
                      <div>Name: {selected.parsed_data.contact?.name || "—"}</div>
                      <div>Email: {selected.parsed_data.contact?.email || "—"}</div>
                      <div>Phone: {selected.parsed_data.contact?.phone || "—"}</div>
                      <div>Location: {selected.parsed_data.contact?.location || "—"}</div>
                    </div>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-slate-950/50 p-4">
                    <div className="font-semibold text-violet-300">Extracted Skills ({selected.parsed_data.skills?.length || 0})</div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(selected.parsed_data.skills || []).map((sk) => (
                        <span key={sk} className="rounded-md bg-white/10 px-2 py-0.5 text-[11px] text-slate-200">
                          {sk}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-slate-950/50 p-4">
                    <div className="font-semibold text-violet-300">Education</div>
                    <ul className="mt-2 space-y-1 text-slate-300">
                      {(selected.parsed_data.education || []).length ? (
                        selected.parsed_data.education?.map((e, i) => <li key={i}>• {e}</li>)
                      ) : (
                        <li className="text-slate-500">None segmented</li>
                      )}
                    </ul>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-slate-950/50 p-4">
                    <div className="font-semibold text-violet-300">Certifications</div>
                    <ul className="mt-2 space-y-1 text-slate-300">
                      {(selected.parsed_data.certifications || []).length ? (
                        selected.parsed_data.certifications?.map((c, i) => <li key={i}>• {c}</li>)
                      ) : (
                        <li className="text-slate-500">None detected</li>
                      )}
                    </ul>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-slate-950/50 p-4 md:col-span-2">
                    <div className="font-semibold text-violet-300">Experience & Internships</div>
                    <ul className="mt-2 space-y-1 text-slate-300">
                      {(selected.parsed_data.experience || []).length ? (
                        selected.parsed_data.experience?.map((exp, i) => <li key={i}>• {exp}</li>)
                      ) : (
                        <li className="text-slate-500">None segmented</li>
                      )}
                    </ul>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-slate-950/50 p-4 md:col-span-2">
                    <div className="font-semibold text-violet-300">Projects</div>
                    <ul className="mt-2 space-y-1 text-slate-300">
                      {(selected.parsed_data.projects || []).length ? (
                        selected.parsed_data.projects?.map((proj, i) => <li key={i}>• {proj}</li>)
                      ) : (
                        <li className="text-slate-500">None segmented</li>
                      )}
                    </ul>
                  </div>
                </div>
              </GlassCard>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
