import React, { useEffect, useState } from "react";
import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip } from "recharts";
import { Award, CheckCircle2, Loader2, Mic, MicOff, Play, Send, Trash2 } from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";
import { EmptyState, GlassCard, ScoreRing } from "../components/ui/GlassCard";
import type { InterviewAnswer, InterviewSession } from "../types";

const INTERVIEW_TYPES = ["Technical", "HR", "Behavioral", "SQL", "Python", "Data Analytics", "Machine Learning"];

export const MockInterviewPage: React.FC = () => {
  const { notify } = useToast();
  const [sessions, setSessions] = useState<InterviewSession[]>([]);
  const [active, setActive] = useState<InterviewSession | null>(null);

  const [jobRole, setJobRole] = useState("Data Analyst");
  const [expLevel, setExpLevel] = useState("Fresher / Entry-Level");
  const [interviewType, setInterviewType] = useState("Technical");
  const [difficulty, setDifficulty] = useState("Medium");

  const [starting, setStarting] = useState(false);
  const [currentQ, setCurrentQ] = useState(1);
  const [answerText, setAnswerText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [listening, setListening] = useState(false);

  const loadSessions = async () => {
    try {
      const { data } = await api.get<InterviewSession[]>("/interviews");
      setSessions(data);
      if (data.length > 0 && !active) {
        setActive(data[0]);
      }
    } catch (err) {
      notify(getApiError(err, "Could not load interview history."), "error");
    }
  };

  useEffect(() => {
    loadSessions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!active) {
      setAnswerText("");
      return;
    }
    const existing = active.answers.find((a) => a.question_number === currentQ);
    setAnswerText(existing?.user_answer || "");
  }, [active, currentQ]);

  const handleDeleteSession = async (sessionId: number) => {
    try {
      await api.delete(`/interviews/${sessionId}`);
      const remaining = sessions.filter((s) => s.id !== sessionId);
      setSessions(remaining);
      if (active?.id === sessionId) {
        setActive(remaining[0] || null);
        setCurrentQ(1);
      }
      notify("Interview session deleted.", "info");
    } catch (err) {
      notify(getApiError(err, "Could not delete interview session."), "error");
    }
  };

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    setStarting(true);
    try {
      const { data } = await api.post<InterviewSession>("/interviews/start", {
        job_role: jobRole,
        experience_level: expLevel,
        interview_type: interviewType,
        difficulty_level: difficulty,
        question_count: 5,
      });
      setSessions((prev) => [data, ...prev]);
      setActive(data);
      setCurrentQ(1);
      setAnswerText("");
      notify("Mock interview session started!", "success");
    } catch (err) {
      notify(getApiError(err, "Failed to start interview."), "error");
    } finally {
      setStarting(false);
    }
  };

  const handleAnswerSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!active || !answerText.trim()) return;
    setSubmitting(true);
    try {
      await api.post<InterviewAnswer>(`/interviews/${active.id}/answer`, {
        question_number: currentQ,
        user_answer: answerText,
      });
      const { data: updated } = await api.get<InterviewSession>(`/interviews/${active.id}`);
      setActive(updated);
      setSessions((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
      setAnswerText("");
      notify(`Question ${currentQ} evaluated!`, "success");
      if (currentQ < updated.questions.length) {
        setCurrentQ(currentQ + 1);
      }
    } catch (err) {
      notify(getApiError(err, "Failed to evaluate answer."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleComplete = async () => {
    if (!active) return;
    try {
      const { data } = await api.post<InterviewSession>(`/interviews/${active.id}/complete`);
      setActive(data);
      setSessions((prev) => prev.map((s) => (s.id === data.id ? data : s)));
      notify("Interview performance report finalized!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not complete interview."), "error");
    }
  };

  const toggleVoiceInput = () => {
    const SpeechRec = (window as unknown as Record<string, unknown>).SpeechRecognition || (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SpeechRec) {
      notify("Browser speech recognition is not supported in this browser; please type your answer.", "info");
      return;
    }
    if (listening) {
      setListening(false);
      return;
    }
    const recognition = new (SpeechRec as new () => {
      lang: string;
      interimResults: boolean;
      onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      onend: () => void;
      start: () => void;
    })();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    setListening(true);
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript || "";
      setAnswerText((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onerror = () => setListening(false);
    recognition.onend = () => setListening(false);
    recognition.start();
  };

  const activeAnswerForQ = active?.answers.find((a) => a.question_number === currentQ);
  const dimAverages = active?.performance_report?.dimension_averages || {};
  const radarData = Object.entries(dimAverages).map(([k, v]) => ({
    metric: k.replace("_", " ").toUpperCase(),
    score: v,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">AI Mock Interview Studio</h1>
        <p className="mt-1 text-sm text-slate-400">
          Practice realistic interviews across 7 tracks with 5-dimension evaluation, improved sample answers, and performance reports.
        </p>
      </div>

      <GlassCard>
        <form onSubmit={handleStart} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <input
            required
            value={jobRole}
            onChange={(e) => setJobRole(e.target.value)}
            placeholder="Job Role"
            className="input-field"
          />
          <select value={expLevel} onChange={(e) => setExpLevel(e.target.value)} className="input-field">
            <option>Fresher / Entry-Level</option>
            <option>1-3 Years</option>
            <option>3+ Years</option>
          </select>
          <select value={interviewType} onChange={(e) => setInterviewType(e.target.value)} className="input-field">
            {INTERVIEW_TYPES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="input-field">
            <option>Easy</option>
            <option>Medium</option>
            <option>Hard</option>
          </select>
          <button type="submit" disabled={starting} className="btn-primary">
            {starting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Start Interview
          </button>
        </form>

        {sessions.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {sessions.slice(0, 6).map((s) => (
              <div
                key={s.id}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs ${
                  active?.id === s.id
                    ? "border-violet-500/50 bg-violet-500/15 text-white"
                    : "border-white/10 bg-slate-950/60 text-slate-400"
                }`}
              >
                <button
                  onClick={() => {
                    setActive(s);
                    setCurrentQ(1);
                  }}
                  className="hover:text-white"
                >
                  {s.interview_type} • {s.job_role} ({s.overall_score}/100)
                </button>
                <button
                  onClick={() => handleDeleteSession(s.id)}
                  className="text-slate-500 hover:text-rose-400"
                  title="Delete session"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        )}
      </GlassCard>

      {!active ? (
        <EmptyState
          icon={<Mic className="h-7 w-7" />}
          title="No Active Interview Session"
          description="Select your target role, interview track, and difficulty above to begin a 5-question scored mock interview."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-7">
            <GlassCard>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
                <div className="flex gap-1.5">
                  {active.questions.map((_, idx) => {
                    const qn = idx + 1;
                    const answered = active.answers.some((a) => a.question_number === qn);
                    return (
                      <button
                        key={qn}
                        onClick={() => setCurrentQ(qn)}
                        className={`flex h-8 w-8 items-center justify-center rounded-lg text-xs font-semibold transition ${
                          currentQ === qn
                            ? "bg-violet-600 text-white"
                            : answered
                              ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                              : "bg-white/5 text-slate-400"
                        }`}
                      >
                        Q{qn}
                      </button>
                    );
                  })}
                </div>
                {active.status !== "completed" && active.answers.length > 0 && (
                  <button onClick={handleComplete} className="btn-secondary px-3 py-1.5 text-xs">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Finish & Report
                  </button>
                )}
              </div>

              <div className="mt-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                  Question {currentQ} of {active.questions.length} ({active.interview_type} • {active.difficulty_level})
                </div>
                <p className="mt-2 text-base font-medium leading-relaxed text-white">
                  {active.questions[currentQ - 1]}
                </p>
              </div>

              <form onSubmit={handleAnswerSubmit} className="mt-5 space-y-3">
                <textarea
                  required
                  minLength={5}
                  rows={5}
                  value={answerText}
                  onChange={(e) => setAnswerText(e.target.value)}
                  placeholder="Type your structured answer (definition, trade-offs, and concrete example) or use voice input..."
                  className="input-field"
                />
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <button type="button" onClick={toggleVoiceInput} className="btn-secondary text-xs">
                    {listening ? <MicOff className="h-4 w-4 text-rose-400" /> : <Mic className="h-4 w-4" />}
                    {listening ? "Listening..." : "Voice Input"}
                  </button>
                  <button type="submit" disabled={submitting} className="btn-primary">
                    {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                    Evaluate Answer
                  </button>
                </div>
              </form>
            </GlassCard>

            {activeAnswerForQ && (
              <GlassCard>
                <div className="flex items-center justify-between">
                  <h3 className="font-display text-base font-semibold text-white">Question {currentQ} Evaluation</h3>
                  <span className="rounded-full bg-violet-500/20 px-3 py-1 text-xs font-bold text-violet-200">
                    Score: {activeAnswerForQ.overall_question_score}/100
                  </span>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-5">
                  <div className="rounded-lg bg-slate-950/60 p-2 text-center">
                    <div className="text-slate-400">Tech</div>
                    <div className="font-bold text-white">{activeAnswerForQ.technical_accuracy}</div>
                  </div>
                  <div className="rounded-lg bg-slate-950/60 p-2 text-center">
                    <div className="text-slate-400">Comm</div>
                    <div className="font-bold text-white">{activeAnswerForQ.communication_score}</div>
                  </div>
                  <div className="rounded-lg bg-slate-950/60 p-2 text-center">
                    <div className="text-slate-400">Relevance</div>
                    <div className="font-bold text-white">{activeAnswerForQ.relevance_score}</div>
                  </div>
                  <div className="rounded-lg bg-slate-950/60 p-2 text-center">
                    <div className="text-slate-400">Confidence</div>
                    <div className="font-bold text-white">{activeAnswerForQ.confidence_score}</div>
                  </div>
                  <div className="rounded-lg bg-slate-950/60 p-2 text-center">
                    <div className="text-slate-400">Complete</div>
                    <div className="font-bold text-white">{activeAnswerForQ.completeness_score}</div>
                  </div>
                </div>

                <div className="mt-4 grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl bg-emerald-500/5 p-3">
                    <div className="font-semibold text-emerald-300">Strengths</div>
                    <ul className="mt-1 space-y-1 text-slate-300">
                      {activeAnswerForQ.strengths.map((s, i) => (
                        <li key={i}>• {s}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded-xl bg-amber-500/5 p-3">
                    <div className="font-semibold text-amber-300">Areas to Improve</div>
                    <ul className="mt-1 space-y-1 text-slate-300">
                      {activeAnswerForQ.weaknesses.map((w, i) => (
                        <li key={i}>• {w}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div className="mt-3 rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs text-slate-300">
                  <strong className="text-slate-200">Your Submitted Answer:</strong> {activeAnswerForQ.user_answer}
                </div>
                <div className="mt-2 rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs text-slate-300">
                  <strong className="text-violet-300">Model Answer Guidance:</strong> {activeAnswerForQ.improved_answer}
                </div>
                <div className="mt-2 rounded-xl border border-blue-500/20 bg-blue-500/5 p-3 text-xs text-blue-200">
                  <strong>Suggested Follow-Up:</strong> {activeAnswerForQ.follow_up_question}
                </div>
              </GlassCard>
            )}
          </div>

          {/* Session Performance Report */}
          <div className="lg:col-span-5">
            <GlassCard>
              <div className="flex items-center gap-2">
                <Award className="h-5 w-5 text-violet-400" />
                <h3 className="font-display text-base font-semibold text-white">Interview Performance Report</h3>
              </div>

              <div className="mt-5 flex justify-center">
                <ScoreRing score={active.overall_score || 0} label={active.performance_report?.verdict || "In Progress"} size={130} />
              </div>

              {radarData.length > 0 && (
                <div className="mt-4 h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={radarData}>
                      <PolarGrid stroke="rgba(255,255,255,0.1)" />
                      <PolarAngleAxis dataKey="metric" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                      <Radar dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.35} />
                      <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              )}

              {(active.performance_report?.top_strengths?.length || 0) > 0 && (
                <div className="mt-4 space-y-2 text-xs">
                  <div className="font-semibold text-emerald-300">Key Strengths Observed</div>
                  {active.performance_report.top_strengths?.map((s, i) => (
                    <div key={i} className="rounded-lg bg-white/5 px-3 py-2 text-slate-300">
                      {s}
                    </div>
                  ))}
                </div>
              )}

              {(active.performance_report?.focus_areas?.length || 0) > 0 && (
                <div className="mt-4 space-y-2 text-xs">
                  <div className="font-semibold text-amber-300">Priority Practice Areas</div>
                  {active.performance_report.focus_areas?.map((f, i) => (
                    <div key={i} className="rounded-lg bg-white/5 px-3 py-2 text-slate-300">
                      {f}
                    </div>
                  ))}
                </div>
              )}
            </GlassCard>
          </div>
        </div>
      )}
    </div>
  );
};
