import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowUpRight,
  Award,
  Briefcase,
  Compass,
  FileCheck2,
  Mic,
  Sparkles,
  Target,
} from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { GlassCard, ScoreRing, SkeletonCard } from "../components/ui/GlassCard";
import type { DashboardMetrics } from "../types";

export const DashboardPage: React.FC = () => {
  const { user, aiSettings } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get<DashboardMetrics>("/dashboard/metrics");
        setMetrics(data);
      } catch (err) {
        notify(getApiError(err, "Failed to load dashboard metrics."), "error");
      } finally {
        setLoading(false);
      }
    })();
  }, [notify]);

  if (loading || !metrics) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <SkeletonCard className="h-80" />
          <SkeletonCard className="h-80" />
        </div>
      </div>
    );
  }

  const statCards = [
    {
      label: "ATS Estimate",
      value: metrics.latest_ats_score !== null ? `${metrics.latest_ats_score}/100` : "No Resume",
      sub: "Estimated compatibility",
      icon: FileCheck2,
      color: "text-violet-400",
    },
    {
      label: "Avg Job Match",
      value: metrics.average_job_match !== null ? `${metrics.average_job_match}%` : "Not Run",
      sub: "Semantic + keyword fit",
      icon: Target,
      color: "text-blue-400",
    },
    {
      label: "Skill Coverage",
      value: `${metrics.skill_completion_pct}%`,
      sub: `${metrics.total_skills} recorded skills`,
      icon: Compass,
      color: "text-emerald-400",
    },
    {
      label: "Mock Interview Avg",
      value: metrics.interview_performance !== null ? `${metrics.interview_performance}/100` : "0 Completed",
      sub: `${metrics.total_interviews} session(s)`,
      icon: Mic,
      color: "text-cyan-400",
    },
    {
      label: "Applications",
      value: String(metrics.total_applications),
      sub: `${metrics.interview_conversion_rate}% interview conversion`,
      icon: Briefcase,
      color: "text-amber-400",
    },
    {
      label: "Offers Received",
      value: String(metrics.offers_received),
      sub: `${metrics.learning_progress}% roadmap done`,
      icon: Award,
      color: "text-pink-400",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-display text-2xl font-bold text-white sm:text-3xl">
            Welcome back, {user?.full_name.split(" ")[0]}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Live career intelligence calculated from your resumes, job matches, roadmaps, interviews, and applications.
          </p>
        </div>
        {aiSettings?.is_demo_mode && (
          <button
            onClick={() => navigate("/settings")}
            className="inline-flex items-center gap-2 self-start rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs font-medium text-amber-200 hover:bg-amber-500/20"
          >
            <Sparkles className="h-3.5 w-3.5" /> Demo Mode Active — Configure Live LLM Key
          </button>
        )}
      </div>

      {/* Hero Readiness + KPI Grid */}
      <div className="grid gap-4 lg:grid-cols-4">
        <GlassCard className="flex flex-col items-center justify-center bg-gradient-to-br from-violet-950/60 to-slate-900/70">
          <ScoreRing score={metrics.career_readiness_score} label="Career Readiness Index" size={128} />
          <p className="mt-3 text-center text-xs text-slate-400">
            Weighted across ATS estimate, skills, job match, and interview scores.
          </p>
        </GlassCard>

        <div className="grid gap-4 sm:grid-cols-2 lg:col-span-3 lg:grid-cols-3">
          {statCards.map(({ label, value, sub, icon: Icon, color }, idx) => (
            <GlassCard key={label} delay={idx * 0.04} className="flex flex-col justify-between p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</span>
                <Icon className={`h-4 w-4 ${color}`} />
              </div>
              <div className="mt-3 font-display text-2xl font-bold text-white">{value}</div>
              <div className="mt-1 text-xs text-slate-400">{sub}</div>
            </GlassCard>
          ))}
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-1">
          <h3 className="font-display text-base font-semibold text-white">Readiness Breakdown</h3>
          <p className="text-xs text-slate-400">Multi-dimensional score profile</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={metrics.readiness_radar}>
                <PolarGrid stroke="rgba(255,255,255,0.1)" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Radar dataKey="score" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.35} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard className="lg:col-span-1">
          <h3 className="font-display text-base font-semibold text-white">Application Funnel</h3>
          <p className="text-xs text-slate-400">Count by pipeline stage</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics.application_status_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="status" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                <Bar dataKey="count" fill="#3b82f6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard className="lg:col-span-1">
          <h3 className="font-display text-base font-semibold text-white">Weekly Application Activity</h3>
          <p className="text-xs text-slate-400">Last 4 weeks trend</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={metrics.weekly_application_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="week" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                <Area type="monotone" dataKey="applications" stroke="#10b981" fill="#10b981" fillOpacity={0.25} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Job Matching Performance & Interview Progression Row */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-display text-base font-semibold text-white">Job Matching Performance</h3>
              <p className="text-xs text-slate-400">Overall, skills, and semantic fit across analyzed JDs</p>
            </div>
            <button onClick={() => navigate("/job-matcher")} className="text-xs text-violet-300 hover:underline">
              Match JD →
            </button>
          </div>
          {(metrics.recent_job_matches?.length || 0) === 0 ? (
            <div className="flex h-56 items-center justify-center text-center text-xs text-slate-500">
              No job descriptions matched yet. Analyze a JD in Job Matcher to track alignment scores.
            </div>
          ) : (
            <div className="mt-4 h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={metrics.recent_job_matches}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="job_title" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="overall_match" name="Overall %" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="skills_match" name="Skills %" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="semantic_similarity" name="Semantic %" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </GlassCard>

        <GlassCard>
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-display text-base font-semibold text-white">Mock Interview Score Trend</h3>
              <p className="text-xs text-slate-400">Performance across completed practice sessions</p>
            </div>
            <button onClick={() => navigate("/mock-interview")} className="text-xs text-violet-300 hover:underline">
              Practice →
            </button>
          </div>
          {(metrics.interview_score_trend?.length || 0) === 0 ? (
            <div className="flex h-56 items-center justify-center text-center text-xs text-slate-500">
              Complete a session in AI Mock Interview Studio to visualize your score progression.
            </div>
          ) : (
            <div className="mt-4 h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={metrics.interview_score_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="session" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                  <Line type="monotone" dataKey="score" name="Session Score" stroke="#06b6d4" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </GlassCard>
      </div>

      {/* Recommended Next Actions */}
      <GlassCard>
        <h3 className="font-display text-base font-semibold text-white">Recommended Next Actions</h3>
        <p className="text-xs text-slate-400">Prioritized automatically from your current workspace state</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {metrics.recommended_next_actions.length === 0 ? (
            <div className="text-sm text-emerald-300">All core career workflows are active! Keep applying and practicing mock interviews.</div>
          ) : (
            metrics.recommended_next_actions.map((act) => (
              <button
                key={act.title}
                onClick={() => navigate(act.route)}
                className="glass-panel group flex flex-col justify-between p-4 text-left transition hover:border-violet-500/40"
              >
                <div>
                  <div className="flex items-center justify-between text-sm font-semibold text-white">
                    <span>{act.title}</span>
                    <ArrowUpRight className="h-4 w-4 text-slate-400 transition group-hover:text-violet-300" />
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{act.description}</p>
                </div>
              </button>
            ))
          )}
        </div>
      </GlassCard>
    </div>
  );
};
