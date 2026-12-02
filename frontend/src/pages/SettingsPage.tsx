import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, KeyRound, Loader2, Lock, Plus, Save, Trash2, User } from "lucide-react";
import { api, getApiError } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { GlassCard } from "../components/ui/GlassCard";
import type { AISettings, SkillItem, UserProfile } from "../types";

export const SettingsPage: React.FC = () => {
  const { refreshAISettings, refreshUser } = useAuth();
  const { notify } = useToast();

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [aiCfg, setAiCfg] = useState<AISettings | null>(null);
  const [skills, setSkills] = useState<SkillItem[]>([]);

  // AI key inputs (only sent when user enters a new value)
  const [preferredProvider, setPreferredProvider] = useState<"auto" | "gemini" | "openai" | "demo">("auto");
  const [geminiKey, setGeminiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState("gemini-2.5-flash");
  const [openaiKey, setOpenaiKey] = useState("");
  const [openaiBaseUrl, setOpenaiBaseUrl] = useState("https://api.openai.com/v1");
  const [openaiModel, setOpenaiModel] = useState("gpt-4o-mini");

  const [newSkill, setNewSkill] = useState("");
  const [newSkillCat, setNewSkillCat] = useState<"Technical" | "Soft" | "Tool" | "Domain">("Technical");
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingAI, setSavingAI] = useState(false);
  const [testingAI, setTestingAI] = useState(false);

  // Password change
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [changingPassword, setChangingPassword] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const [pRes, aRes, sRes] = await Promise.all([
          api.get<UserProfile>("/profile"),
          api.get<AISettings>("/profile/ai-settings"),
          api.get<SkillItem[]>("/skills"),
        ]);
        setProfile(pRes.data);
        setAiCfg(aRes.data);
        setPreferredProvider(aRes.data.preferred_provider);
        setGeminiModel(aRes.data.gemini_model);
        setOpenaiBaseUrl(aRes.data.openai_base_url);
        setOpenaiModel(aRes.data.openai_model);
        setSkills(sRes.data);
      } catch (err) {
        notify(getApiError(err, "Failed to load settings."), "error");
      }
    })();
  }, [notify]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSavingProfile(true);
    try {
      const { data } = await api.put<UserProfile>("/profile", {
        full_name: profile.full_name,
        headline: profile.headline,
        location: profile.location,
        experience_level: profile.experience_level,
        years_of_experience: profile.years_of_experience,
        education: profile.education,
        target_roles: profile.target_roles,
        career_interests: profile.career_interests,
        expected_salary: profile.expected_salary,
        work_preference: profile.work_preference,
        bio: profile.bio,
        linkedin_url: profile.linkedin_url,
        apna_url: profile.apna_url,
        github_url: profile.github_url,
        portfolio_url: profile.portfolio_url,
      });
      setProfile(data);
      await refreshUser();
      notify("Career profile updated!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not update profile."), "error");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSaveAI = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingAI(true);
    try {
      const payload: Record<string, string> = {
        preferred_provider: preferredProvider,
        gemini_model: geminiModel,
        openai_base_url: openaiBaseUrl,
        openai_model: openaiModel,
      };
      if (geminiKey.trim()) payload.gemini_api_key = geminiKey.trim();
      if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim();

      const { data } = await api.put<AISettings>("/profile/ai-settings", payload);
      setAiCfg(data);
      setGeminiKey("");
      setOpenaiKey("");
      await refreshAISettings();
      notify("AI provider configuration saved!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not save AI settings."), "error");
    } finally {
      setSavingAI(false);
    }
  };

  const handleClearKey = async (target: "gemini" | "openai") => {
    try {
      const payload = target === "gemini" ? { clear_gemini_key: true } : { clear_openai_key: true };
      const { data } = await api.put<AISettings>("/profile/ai-settings", payload);
      setAiCfg(data);
      await refreshAISettings();
      notify(`${target === "gemini" ? "Gemini" : "OpenAI"} API key cleared.`, "info");
    } catch (err) {
      notify(getApiError(err, "Could not clear API key."), "error");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setChangingPassword(true);
    try {
      await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      notify("Password updated successfully!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not update password."), "error");
    } finally {
      setChangingPassword(false);
    }
  };

  const handleTestAI = async (provider: "gemini" | "openai" | "demo") => {
    setTestingAI(true);
    try {
      const { data } = await api.post<{ ok: boolean; message: string }>("/profile/ai-settings/test", { provider });
      notify(data.message, data.ok ? "success" : "error");
    } catch (err) {
      notify(getApiError(err, "Connection test failed."), "error");
    } finally {
      setTestingAI(false);
    }
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkill.trim()) return;
    try {
      const { data } = await api.post<SkillItem>("/skills", {
        name: newSkill.trim(),
        category: newSkillCat,
        proficiency: "Intermediate",
      });
      setSkills((prev) => [data, ...prev.filter((s) => s.id !== data.id)]);
      setNewSkill("");
      notify("Skill added!", "success");
    } catch (err) {
      notify(getApiError(err, "Could not add skill."), "error");
    }
  };

  const handleRemoveSkill = async (id: number) => {
    try {
      await api.delete(`/skills/${id}`);
      setSkills((prev) => prev.filter((s) => s.id !== id));
    } catch (err) {
      notify(getApiError(err, "Could not remove skill."), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Profile, Skills & AI Provider Setup</h1>
        <p className="mt-1 text-sm text-slate-400">
          Manage your career profile, verified skills, and live Gemini or OpenAI-compatible API keys (stored server-side only).
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* AI Provider Settings */}
        <GlassCard className="lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-lg font-semibold text-white">
              <KeyRound className="h-5 w-5 text-violet-400" /> AI & LLM Provider Configuration
            </h2>
            {aiCfg && (
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  aiCfg.is_demo_mode ? "bg-amber-500/20 text-amber-300" : "bg-emerald-500/20 text-emerald-300"
                }`}
              >
                Active: {aiCfg.active_provider.toUpperCase()}
              </span>
            )}
          </div>

          <p className="mt-2 text-xs text-slate-400">
            Without an API key, AI Career Copilot runs in deterministic NLP Demo Mode. Connect a Gemini or OpenAI-compatible key below to enable live LLM generation.
          </p>

          <form onSubmit={handleSaveAI} className="mt-4 space-y-3.5">
            <div>
              <label className="mb-1 block text-xs text-slate-300">Provider Routing Mode</label>
              <select
                value={preferredProvider}
                onChange={(e) => setPreferredProvider(e.target.value as typeof preferredProvider)}
                className="input-field"
              >
                <option value="auto">Auto (Gemini → OpenAI → Demo Fallback)</option>
                <option value="gemini">Google Gemini</option>
                <option value="openai">OpenAI / Compatible (OpenRouter, Groq, Ollama)</option>
                <option value="demo">Deterministic NLP Demo Mode</option>
              </select>
            </div>

            <div className="rounded-xl border border-white/10 bg-slate-950/50 p-3.5 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-white">Google Gemini</span>
                {aiCfg?.has_gemini_key && (
                  <div className="flex items-center gap-2">
                    <span className="flex items-center gap-1 text-emerald-400">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Configured ({aiCfg.gemini_key_masked})
                    </span>
                    <button
                      type="button"
                      onClick={() => handleClearKey("gemini")}
                      className="text-[11px] text-rose-300 hover:underline"
                    >
                      Clear
                    </button>
                  </div>
                )}
              </div>
              <input
                type="password"
                value={geminiKey}
                onChange={(e) => setGeminiKey(e.target.value)}
                placeholder={aiCfg?.has_gemini_key ? "Enter new Gemini API key to replace" : "Paste GEMINI_API_KEY (AIza...)"}
                className="input-field text-xs"
              />
              <input
                value={geminiModel}
                onChange={(e) => setGeminiModel(e.target.value)}
                placeholder="gemini-2.5-flash"
                className="input-field text-xs"
              />
            </div>

            <div className="rounded-xl border border-white/10 bg-slate-950/50 p-3.5 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-white">OpenAI / Compatible API</span>
                {aiCfg?.has_openai_key && (
                  <div className="flex items-center gap-2">
                    <span className="flex items-center gap-1 text-emerald-400">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Configured ({aiCfg.openai_key_masked})
                    </span>
                    <button
                      type="button"
                      onClick={() => handleClearKey("openai")}
                      className="text-[11px] text-rose-300 hover:underline"
                    >
                      Clear
                    </button>
                  </div>
                )}
              </div>
              <input
                type="password"
                value={openaiKey}
                onChange={(e) => setOpenaiKey(e.target.value)}
                placeholder={aiCfg?.has_openai_key ? "Enter new OpenAI-compatible key" : "Paste OPENAI_API_KEY (sk-...)"}
                className="input-field text-xs"
              />
              <div className="grid gap-2 sm:grid-cols-2">
                <input
                  value={openaiBaseUrl}
                  onChange={(e) => setOpenaiBaseUrl(e.target.value)}
                  placeholder="https://api.openai.com/v1"
                  className="input-field text-xs"
                />
                <input
                  value={openaiModel}
                  onChange={(e) => setOpenaiModel(e.target.value)}
                  placeholder="gpt-4o-mini"
                  className="input-field text-xs"
                />
              </div>
            </div>

            {aiCfg && (
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                <span>Embeddings: {aiCfg.embedding_engine}</span>
                <span>Tokens tracked: {aiCfg.total_tokens_used.toLocaleString()}</span>
              </div>
            )}

            <div className="flex flex-wrap gap-2 pt-1">
              <button type="submit" disabled={savingAI} className="btn-primary text-xs">
                {savingAI ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                Save AI Configuration
              </button>
              <button type="button" disabled={testingAI} onClick={() => handleTestAI("gemini")} className="btn-secondary text-xs">
                Test Gemini
              </button>
              <button type="button" disabled={testingAI} onClick={() => handleTestAI("openai")} className="btn-secondary text-xs">
                Test OpenAI
              </button>
            </div>
          </form>
        </GlassCard>

        {/* Career Profile */}
        <GlassCard className="lg:col-span-6">
          <h2 className="flex items-center gap-2 font-display text-lg font-semibold text-white">
            <User className="h-5 w-5 text-blue-400" /> Candidate Career Profile
          </h2>
          {profile && (
            <form onSubmit={handleSaveProfile} className="mt-4 space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  value={profile.full_name}
                  onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
                  placeholder="Full Name"
                  className="input-field"
                />
                <input
                  value={profile.location}
                  onChange={(e) => setProfile({ ...profile, location: e.target.value })}
                  placeholder="Location"
                  className="input-field"
                />
              </div>
              <input
                value={profile.headline}
                onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
                placeholder="Career Headline"
                className="input-field"
              />
              <input
                value={profile.education}
                onChange={(e) => setProfile({ ...profile, education: e.target.value })}
                placeholder="Education (Degree, University, Year)"
                className="input-field"
              />
              <div className="grid gap-3 sm:grid-cols-3">
                <select
                  value={profile.experience_level}
                  onChange={(e) => setProfile({ ...profile, experience_level: e.target.value })}
                  className="input-field"
                >
                  <option>Fresher / Entry-Level</option>
                  <option>1-3 Years</option>
                  <option>3+ Years</option>
                </select>
                <select
                  value={profile.work_preference}
                  onChange={(e) => setProfile({ ...profile, work_preference: e.target.value })}
                  className="input-field"
                >
                  <option>Any</option>
                  <option>Remote</option>
                  <option>Hybrid</option>
                  <option>On-site</option>
                </select>
                <input
                  value={profile.expected_salary}
                  onChange={(e) => setProfile({ ...profile, expected_salary: e.target.value })}
                  placeholder="Expected Salary"
                  className="input-field"
                />
              </div>
              <input
                value={profile.target_roles.join(", ")}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    target_roles: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                  })
                }
                placeholder="Target Roles (comma separated)"
                className="input-field"
              />
              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  value={profile.linkedin_url}
                  onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })}
                  placeholder="LinkedIn Profile URL"
                  className="input-field text-xs"
                />
                <input
                  value={profile.apna_url || ""}
                  onChange={(e) => setProfile({ ...profile, apna_url: e.target.value })}
                  placeholder="Apna Profile URL"
                  className="input-field text-xs"
                />
                <input
                  value={profile.github_url}
                  onChange={(e) => setProfile({ ...profile, github_url: e.target.value })}
                  placeholder="GitHub URL"
                  className="input-field text-xs"
                />
                <input
                  value={profile.portfolio_url}
                  onChange={(e) => setProfile({ ...profile, portfolio_url: e.target.value })}
                  placeholder="Portfolio URL"
                  className="input-field text-xs"
                />
              </div>
              <textarea
                rows={3}
                value={profile.bio}
                onChange={(e) => setProfile({ ...profile, bio: e.target.value })}
                placeholder="Short career summary..."
                className="input-field"
              />
              <button type="submit" disabled={savingProfile} className="btn-primary text-xs">
                {savingProfile ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                Save Career Profile
              </button>
            </form>
          )}
        </GlassCard>
      </div>

      {/* Skills Inventory */}
      <GlassCard>
        <h2 className="flex items-center gap-2 font-display text-lg font-semibold text-white">
          <Cpu className="h-5 w-5 text-emerald-400" /> Verified Skills Inventory ({skills.length})
        </h2>
        <form onSubmit={handleAddSkill} className="mt-4 flex flex-wrap gap-3">
          <input
            value={newSkill}
            onChange={(e) => setNewSkill(e.target.value)}
            placeholder="Add skill (e.g., Power BI, Pytest, Docker)"
            className="input-field max-w-xs"
          />
          <select
            value={newSkillCat}
            onChange={(e) => setNewSkillCat(e.target.value as typeof newSkillCat)}
            className="input-field max-w-[160px]"
          >
            <option>Technical</option>
            <option>Tool</option>
            <option>Soft</option>
            <option>Domain</option>
          </select>
          <button type="submit" className="btn-primary text-xs">
            <Plus className="h-4 w-4" /> Add Skill
          </button>
        </form>

        <div className="mt-4 flex flex-wrap gap-2">
          {skills.map((sk) => (
            <span
              key={sk.id}
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-slate-950/70 px-3 py-1.5 text-xs text-slate-200"
            >
              <span>{sk.name}</span>
              <span className="text-[10px] text-slate-500">{sk.category}</span>
              <button onClick={() => handleRemoveSkill(sk.id)} className="text-slate-500 hover:text-rose-400">
                <Trash2 className="h-3 w-3" />
              </button>
            </span>
          ))}
        </div>
      </GlassCard>

      {/* Account Password */}
      <GlassCard>
        <h2 className="flex items-center gap-2 font-display text-lg font-semibold text-white">
          <Lock className="h-5 w-5 text-amber-400" /> Account Security
        </h2>
        <form onSubmit={handleChangePassword} className="mt-4 grid gap-3 sm:grid-cols-3">
          <input
            type="password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Current Password"
            className="input-field"
          />
          <input
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="New Password (min 8 chars)"
            className="input-field"
          />
          <button type="submit" disabled={changingPassword} className="btn-secondary">
            {changingPassword && <Loader2 className="h-4 w-4 animate-spin" />}
            Update Password
          </button>
        </form>
      </GlassCard>
    </div>
  );
};
