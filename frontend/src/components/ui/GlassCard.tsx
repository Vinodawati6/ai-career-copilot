import React from "react";
import { motion } from "framer-motion";

interface GlassCardProps {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}

export const GlassCard: React.FC<GlassCardProps> = ({ children, className = "", delay = 0 }) => (
  <motion.div
    initial={{ opacity: 0, y: 12 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.3, delay }}
    className={`glass-card p-6 ${className}`}
  >
    {children}
  </motion.div>
);

export const SkeletonCard: React.FC<{ className?: string }> = ({ className = "" }) => (
  <div className={`glass-card animate-pulse p-6 ${className}`}>
    <div className="h-4 w-1/3 rounded bg-white/10" />
    <div className="mt-4 h-8 w-1/2 rounded bg-white/10" />
    <div className="mt-4 h-3 w-full rounded bg-white/5" />
    <div className="mt-2 h-3 w-4/5 rounded bg-white/5" />
  </div>
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="glass-card flex flex-col items-center justify-center px-6 py-12 text-center">
    <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-violet-500/25 bg-violet-500/10 text-violet-300">
      {icon}
    </div>
    <h3 className="font-display text-lg font-semibold text-white">{title}</h3>
    <p className="mt-1.5 max-w-md text-sm text-slate-400">{description}</p>
    {action && <div className="mt-5">{action}</div>}
  </div>
);

export const ScoreRing: React.FC<{ score: number; label: string; size?: number }> = ({
  score,
  label,
  size = 112,
}) => {
  const radius = (size - 14) / 2;
  const circ = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circ - (clamped / 100) * circ;
  const strokeColor = clamped >= 75 ? "#34d399" : clamped >= 55 ? "#60a5fa" : "#fbbf24";

  return (
    <div className="flex flex-col items-center">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle cx={size / 2} cy={size / 2} r={radius} stroke="rgba(255,255,255,0.08)" strokeWidth="8" fill="none" />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={strokeColor}
            strokeWidth="8"
            strokeLinecap="round"
            fill="none"
            strokeDasharray={circ}
            strokeDashoffset={offset}
            className="transition-all duration-700"
          />
        </svg>
        <div className="absolute text-center">
          <span className="font-display text-2xl font-bold text-white">{Math.round(clamped)}</span>
          <span className="block text-[10px] uppercase tracking-wider text-slate-400">/100</span>
        </div>
      </div>
      <span className="mt-2 text-xs font-medium text-slate-300">{label}</span>
    </div>
  );
};
