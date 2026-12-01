import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Briefcase, Calendar, Loader2, Plus, Trash2 } from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";
import { EmptyState, GlassCard } from "../components/ui/GlassCard";
import type { ApplicationStatus, JobApplication } from "../types";

const STATUSES: ApplicationStatus[] = ["Wishlist", "Applied", "Assessment", "Interview", "Offer", "Rejected"];

const STATUS_BADGE: Record<ApplicationStatus, string> = {
  Wishlist: "bg-slate-500/20 text-slate-300",
  Applied: "bg-blue-500/20 text-blue-300",
  Assessment: "bg-violet-500/20 text-violet-300",
  Interview: "bg-amber-500/20 text-amber-300",
  Offer: "bg-emerald-500/20 text-emerald-300",
  Rejected: "bg-rose-500/20 text-rose-300",
};

export const ApplicationsPage: React.FC = () => {
  const { notify } = useToast();
  const [apps, setApps] = useState<JobApplication[]>([]);
  const [filterStatus, setFilterStatus] = useState<string>("All");
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);

  const [company, setCompany] = useState("");
  const [title, setTitle] = useState("");
  const [location, setLocation] = useState("");
  const [salary, setSalary] = useState("");
  const [status, setStatus] = useState<ApplicationStatus>("Applied");
  const [appliedDate, setAppliedDate] = useState(new Date().toISOString().slice(0, 10));
  const [interviewDate, setInterviewDate] = useState("");
  const [notes, setNotes] = useState("");

  const fetchApps = useCallback(async () => {
    try {
      const { data } = await api.get<JobApplication[]>("/applications");
      setApps(data);
    } catch (err) {
      notify(getApiError(err, "Failed to load applications."), "error");
    }
  }, [notify]);

  useEffect(() => {
    fetchApps();
  }, [fetchApps]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const { data } = await api.post<JobApplication>("/applications", {
        company_name: company,
        job_title: title,
        location,
        salary_range: salary,
        status,
        applied_date: appliedDate,
        interview_date: interviewDate,
        notes,
      });
      setApps((prev) => [data, ...prev]);
      setShowForm(false);
      setCompany("");
      setTitle("");
      setLocation("");
      setSalary("");
      setInterviewDate("");
      setNotes("");
      notify("Application added!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not create application."), "error");
    } finally {
      setSaving(false);
    }
  };

  const handleStatusChange = async (id: number, newStatus: ApplicationStatus) => {
    try {
      const { data } = await api.put<JobApplication>(`/applications/${id}`, { status: newStatus });
      setApps((prev) => prev.map((a) => (a.id === id ? data : a)));
      notify(`Updated status to ${newStatus}`, "success");
    } catch (err) {
      notify(getApiError(err, "Status update failed."), "error");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/applications/${id}`);
      setApps((prev) => prev.filter((a) => a.id !== id));
      notify("Application removed.", "info");
    } catch (err) {
      notify(getApiError(err, "Delete failed."), "error");
    }
  };

  const filtered = filterStatus === "All" ? apps : apps.filter((a) => a.status === filterStatus);
  const interviewsOrOffers = apps.filter((a) => a.status === "Interview" || a.status === "Offer").length;
  const appliedCount = apps.filter((a) => a.status !== "Wishlist").length;
  const conversion = appliedCount > 0 ? Math.round((interviewsOrOffers / appliedCount) * 100) : 0;
  const offersCount = apps.filter((a) => a.status === "Offer").length;

  const chartData = STATUSES.map((st) => ({
    status: st,
    count: apps.filter((a) => a.status === st).length,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Application Tracker</h1>
          <p className="mt-1 text-sm text-slate-400">Manage companies, interview schedules, follow-ups, and conversion analytics.</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary">
          <Plus className="h-4 w-4" /> Add Application
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <GlassCard className="p-4">
          <div className="text-xs text-slate-400">Total Tracked</div>
          <div className="mt-1 font-display text-2xl font-bold text-white">{apps.length}</div>
        </GlassCard>
        <GlassCard className="p-4">
          <div className="text-xs text-slate-400">Active Applied</div>
          <div className="mt-1 font-display text-2xl font-bold text-blue-300">{appliedCount}</div>
        </GlassCard>
        <GlassCard className="p-4">
          <div className="text-xs text-slate-400">Interview Conversion</div>
          <div className="mt-1 font-display text-2xl font-bold text-violet-300">{conversion}%</div>
        </GlassCard>
        <GlassCard className="p-4">
          <div className="text-xs text-slate-400">Offers Received</div>
          <div className="mt-1 font-display text-2xl font-bold text-emerald-300">{offersCount}</div>
        </GlassCard>
      </div>

      {showForm && (
        <GlassCard>
          <form onSubmit={handleCreate} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <input required value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company Name *" className="input-field" />
            <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Job Title *" className="input-field" />
            <input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Location" className="input-field" />
            <input value={salary} onChange={(e) => setSalary(e.target.value)} placeholder="Salary Range" className="input-field" />
            <select value={status} onChange={(e) => setStatus(e.target.value as ApplicationStatus)} className="input-field">
              {STATUSES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <input type="date" value={appliedDate} onChange={(e) => setAppliedDate(e.target.value)} className="input-field" />
            <input type="date" value={interviewDate} onChange={(e) => setInterviewDate(e.target.value)} placeholder="Interview Date" className="input-field" />
            <input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Notes / Next follow-up" className="input-field" />
            <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
              <button type="submit" disabled={saving} className="btn-primary">
                {saving && <Loader2 className="h-4 w-4 animate-spin" />} Save Application
              </button>
              <button type="button" onClick={() => setShowForm(false)} className="btn-secondary">
                Cancel
              </button>
            </div>
          </form>
        </GlassCard>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          <div className="flex flex-wrap gap-2">
            {["All", ...STATUSES].map((st) => (
              <button
                key={st}
                onClick={() => setFilterStatus(st)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
                  filterStatus === st
                    ? "border-violet-500/50 bg-violet-500/20 text-white"
                    : "border-white/10 bg-slate-900/60 text-slate-400"
                }`}
              >
                {st}
              </button>
            ))}
          </div>

          {filtered.length === 0 ? (
            <EmptyState
              icon={<Briefcase className="h-7 w-7" />}
              title="No Applications in This View"
              description="Click 'Add Application' or save jobs directly from Job Discovery to track your pipeline."
            />
          ) : (
            <div className="space-y-3">
              {filtered.map((app) => (
                <GlassCard key={app.id} className="p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-display text-base font-bold text-white">{app.job_title}</h3>
                        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${STATUS_BADGE[app.status]}`}>
                          {app.status}
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-slate-400">
                        {app.company_name} {app.location ? `• ${app.location}` : ""} {app.salary_range ? `• ${app.salary_range}` : ""}
                      </div>
                      {(app.applied_date || app.interview_date) && (
                        <div className="mt-1.5 flex flex-wrap gap-3 text-[11px] text-slate-400">
                          {app.applied_date && (
                            <span className="flex items-center gap-1">
                              <Calendar className="h-3 w-3" /> Applied: {app.applied_date}
                            </span>
                          )}
                          {app.interview_date && (
                            <span className="flex items-center gap-1 text-amber-300">
                              <Calendar className="h-3 w-3" /> Interview: {app.interview_date}
                            </span>
                          )}
                        </div>
                      )}
                      {app.notes && <p className="mt-2 text-xs text-slate-300">{app.notes}</p>}
                    </div>

                    <div className="flex items-center gap-2">
                      <select
                        value={app.status}
                        onChange={(e) => handleStatusChange(app.id, e.target.value as ApplicationStatus)}
                        className="rounded-lg border border-white/10 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
                      >
                        {STATUSES.map((s) => (
                          <option key={s}>{s}</option>
                        ))}
                      </select>
                      <button
                        onClick={() => handleDelete(app.id)}
                        className="rounded-lg p-1.5 text-slate-500 hover:bg-white/10 hover:text-rose-400"
                        title="Delete application"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </GlassCard>
              ))}
            </div>
          )}
        </div>

        <GlassCard className="lg:col-span-4">
          <h3 className="font-display text-base font-semibold text-white">Pipeline Distribution</h3>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="status" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: 12 }} />
                <Bar dataKey="count" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>
    </div>
  );
};
