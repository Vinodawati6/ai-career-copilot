import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CheckCircle2,
  Compass,
  FileSearch,
  FileText,
  MessageSquareText,
  Mic,
  ShieldCheck,
  Sparkles,
  Target,
} from "lucide-react";

const FEATURES = [
  {
    icon: FileSearch,
    title: "AI Resume Analyzer",
    desc: "Parse PDF/DOCX resumes, estimate ATS compatibility, inspect section scores, and receive fact-grounded rewrites.",
  },
  {
    icon: Target,
    title: "Semantic Job Matcher",
    desc: "Compare your resume against any job description using semantic embeddings, skill overlap, and gap explanations.",
  },
  {
    icon: MessageSquareText,
    title: "AI Career Mentor",
    desc: "Context-aware conversational coach grounded in your real resume, projects, skills, and application pipeline.",
  },
  {
    icon: Compass,
    title: "30-Day Skill Roadmap",
    desc: "Identify missing skills for your target role and track daily study tasks, assignments, and capstone projects.",
  },
  {
    icon: FileText,
    title: "ATS Resume & Cover Builder",
    desc: "Customize 3 clean ATS templates, tailor wording ethically, and export polished PDF and DOCX files.",
  },
  {
    icon: Mic,
    title: "AI Mock Interview Studio",
    desc: "Practice Technical, SQL, Python, ML, or Behavioral rounds with voice/text input and 5-dimension scoring.",
  },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-white/10 bg-[#050814]/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-blue-600 shadow-glow">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <span className="font-display text-lg font-bold tracking-tight text-white">AI Career Copilot</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login" className="btn-secondary py-2">
              Sign In
            </Link>
            <Link to="/register" className="btn-primary py-2">
              Get Started <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-6 pb-20 pt-16 sm:pt-24">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="mx-auto max-w-3xl text-center"
        >
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-violet-500/30 bg-violet-500/10 px-4 py-1.5 text-xs font-medium text-violet-300">
            <ShieldCheck className="h-3.5 w-3.5" />
            Fact-Grounded AI • Gemini & OpenAI-Compatible • Built for Real Hiring Workflows
          </div>
          <h1 className="font-display text-4xl font-extrabold tracking-tight text-white sm:text-6xl">
            Your Personal{" "}
            <span className="bg-gradient-to-r from-violet-400 via-blue-400 to-cyan-300 bg-clip-text text-transparent">
              AI Career Intelligence
            </span>{" "}
            Platform
          </h1>
          <p className="mt-6 text-base leading-relaxed text-slate-300 sm:text-lg">
            Analyze resumes, compute semantic job-description fit, build 30-day skill roadmaps, practice scored mock
            interviews, export ATS-ready PDFs, and manage your job search from one unified workspace.
          </p>
          <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
            <Link to="/register" className="btn-primary px-6 py-3 text-base">
              Launch Career Workspace <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/login?demo=1" className="btn-secondary px-6 py-3 text-base">
              Explore Demo Workspace
            </Link>
          </div>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-xs text-slate-400">
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Real PDF & DOCX Parsing/Export
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Transparent ATS Estimates
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Zero Fabricated Credentials
            </span>
          </div>
        </motion.div>

        <div className="mt-20 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }, i) => (
            <motion.div
              key={title}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.08 * i, duration: 0.35 }}
              className="glass-card group p-6 transition hover:border-violet-500/35"
            >
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-violet-500/25 bg-violet-500/10 text-violet-300 transition group-hover:scale-105">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="font-display text-lg font-semibold text-white">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{desc}</p>
            </motion.div>
          ))}
        </div>

        <div className="glass-card mt-14 flex flex-col items-start justify-between gap-6 p-8 sm:flex-row sm:items-center">
          <div className="flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-blue-500/15 text-blue-400">
              <BarChart3 className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-display text-xl font-bold text-white">
                Complete Career Analytics + Application Pipeline
              </h3>
              <p className="mt-1 text-sm text-slate-400">
                Every dashboard metric—Career Readiness, ATS estimate, Interview averages, and Conversion Rate—is computed directly from your live workspace data.
              </p>
            </div>
          </div>
          <Link to="/login" className="btn-primary shrink-0">
            <Briefcase className="h-4 w-4" /> Open Dashboard
          </Link>
        </div>
      </section>
    </div>
  );
};
