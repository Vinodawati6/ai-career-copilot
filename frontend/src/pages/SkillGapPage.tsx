import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CheckCircle2, Circle, Compass, Flame, Loader2, Sparkles } from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";
import { EmptyState, GlassCard, ScoreRing } from "../components/ui/GlassCard";
import type { LearningRoadmap } from "../types";

export const SkillGapPage: React.FC = () => {
  const { notify } = useToast();
  const [roadmaps, setRoadmaps] = useState<LearningRoadmap[]>([]);
  const [active, setActive] = useState<LearningRoadmap | null>(null);
  const [targetRole, setTargetRole] = useState("Data Analyst");
  const [expLevel, setExpLevel] = useState("Fresher / Entry-Level");
  const [customSkills, setCustomSkills] = useState("");
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get<LearningRoadmap[]>("/skills/roadmaps");
        setRoadmaps(data);
        if (data.length > 0) setActive(data[0]);
      } catch (err) {
        notify(getApiError(err, "Failed to load roadmaps."), "error");
      }
    })();
  }, [notify]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const skillsPayload = customSkills.trim()
        ? customSkills
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean)
        : null;
      const { data } = await api.post<LearningRoadmap>("/skills/analyze-gap", {
        target_role: targetRole,
        current_skills: skillsPayload,
        experience_level: expLevel,
      });
      setRoadmaps((prev) => [data, ...prev]);
      setActive(data);
      notify("30-Day Learning Roadmap generated!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not generate skill roadmap."), "error");
    } finally {
      setGenerating(false);
    }
  };

  const toggleTask = async (taskId: number) => {
    try {
      const { data } = await api.patch<LearningRoadmap>(`/skills/tasks/${taskId}/toggle`);
      setActive(data);
      setRoadmaps((prev) => prev.map((r) => (r.id === data.id ? data : r)));
    } catch (err) {
      notify(getApiError(err, "Could not update task."), "error");
    }
  };

  const weekProgressData = active
    ? [1, 2, 3, 4].map((wk) => {
        const wkTasks = active.tasks.filter((t) => t.week_number === wk);
        const done = wkTasks.filter((t) => t.is_completed).length;
        return {
          week: `Week ${wk}`,
          pct: wkTasks.length ? Math.round((done / wkTasks.length) * 100) : 0,
        };
      })
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">AI Skill Gap Analyzer & 30-Day Roadmap</h1>
        <p className="mt-1 text-sm text-slate-400">
          Benchmark your existing skills against your target role and follow a structured 30-day action plan.
        </p>
      </div>

      <GlassCard>
        <form onSubmit={handleGenerate} className="grid gap-3 md:grid-cols-4">
          <input
            required
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            placeholder="Target Role (e.g. Data Analyst, AI Engineer)"
            className="input-field"
          />
          <select value={expLevel} onChange={(e) => setExpLevel(e.target.value)} className="input-field">
            <option>Fresher / Entry-Level</option>
            <option>1-3 Years</option>
            <option>3+ Years</option>
          </select>
          <input
            value={customSkills}
            onChange={(e) => setCustomSkills(e.target.value)}
            placeholder="Skills (blank = auto from profile & resume)"
            className="input-field"
          />
          <button type="submit" disabled={generating} className="btn-primary">
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Generate 30-Day Plan
          </button>
        </form>

        {roadmaps.length > 1 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {roadmaps.map((r) => (
              <button
                key={r.id}
                onClick={() => setActive(r)}
                className={`rounded-lg border px-3 py-1.5 text-xs ${
                  active?.id === r.id
                    ? "border-violet-500/50 bg-violet-500/15 text-white"
                    : "border-white/10 bg-slate-950/60 text-slate-400"
                }`}
              >
                {r.target_role} ({r.progress_percentage}%)
              </button>
            ))}
          </div>
        )}
      </GlassCard>

      {!active ? (
        <EmptyState
          icon={<Compass className="h-7 w-7" />}
          title="No Learning Roadmap Generated Yet"
          description="Enter your target role above to detect missing skills and generate a 30-day learning roadmap."
        />
      ) : (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-3">
            <GlassCard className="flex flex-col items-center justify-center">
              <ScoreRing score={active.progress_percentage} label="30-Day Progress" size={126} />
              <p className="mt-3 text-center text-xs text-slate-400">{active.roadmap_summary}</p>
            </GlassCard>

            <GlassCard className="lg:col-span-2">
              <h3 className="font-display text-base font-semibold text-white">Weekly Completion Progress</h3>
              <div className="mt-3 h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={weekProgressData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="week" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                    <Bar dataKey="pct" fill="#10b981" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>
          </div>

          <div className="grid gap-5 md:grid-cols-3">
            <GlassCard>
              <h4 className="text-sm font-semibold text-emerald-300">Existing Skills</h4>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {active.existing_skills.map((s) => (
                  <span key={s} className="rounded-full bg-emerald-500/15 px-2.5 py-1 text-xs text-emerald-200">
                    {s}
                  </span>
                ))}
              </div>
            </GlassCard>
            <GlassCard>
              <h4 className="flex items-center gap-1.5 text-sm font-semibold text-amber-300">
                <Flame className="h-4 w-4" /> High-Priority Gaps
              </h4>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {active.high_priority_skills.map((s) => (
                  <span key={s} className="rounded-full bg-amber-500/15 px-2.5 py-1 text-xs text-amber-200">
                    {s}
                  </span>
                ))}
              </div>
            </GlassCard>
            <GlassCard>
              <h4 className="text-sm font-semibold text-blue-300">Recommended Soft Skills</h4>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {active.recommended_soft_skills.map((s) => (
                  <span key={s} className="rounded-full bg-blue-500/15 px-2.5 py-1 text-xs text-blue-200">
                    {s}
                  </span>
                ))}
              </div>
            </GlassCard>
          </div>

          <GlassCard>
            <h3 className="font-display text-base font-semibold text-white">Weekly Goals & Portfolio Projects</h3>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                {active.weekly_goals.map((g, i) => (
                  <div key={i} className="rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs text-slate-200">
                    {g}
                  </div>
                ))}
              </div>
              <div className="space-y-2">
                {active.project_recommendations.map((p, i) => (
                  <div key={i} className="rounded-xl border border-violet-500/20 bg-violet-500/5 p-3 text-xs text-violet-100">
                    <strong>Project {i + 1}:</strong> {p}
                  </div>
                ))}
              </div>
            </div>
          </GlassCard>

          <GlassCard>
            <h3 className="font-display text-base font-semibold text-white">Interactive 30-Day Checklist</h3>
            <div className="mt-4 space-y-2.5">
              {active.tasks.map((task) => (
                <div
                  key={task.id}
                  onClick={() => toggleTask(task.id)}
                  className={`flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition ${
                    task.is_completed
                      ? "border-emerald-500/30 bg-emerald-500/10"
                      : "border-white/10 bg-slate-950/60 hover:border-violet-500/35"
                  }`}
                >
                  {task.is_completed ? (
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />
                  ) : (
                    <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-500" />
                  )}
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded bg-white/10 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
                        Day {task.day_number} • Week {task.week_number}
                      </span>
                      <span className="rounded bg-violet-500/20 px-2 py-0.5 text-[10px] uppercase text-violet-200">
                        {task.task_type}
                      </span>
                      <span className={`text-sm font-semibold ${task.is_completed ? "line-through text-slate-400" : "text-white"}`}>
                        {task.title}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">{task.description}</p>
                    {task.practice_assignment && (
                      <p className="mt-1.5 text-xs text-blue-300">Assignment: {task.practice_assignment}</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      )}
    </div>
  );
};
