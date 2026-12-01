import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";
import type { AISettings, User } from "../types";

interface AuthContextValue {
  user: User | null;
  aiSettings: AISettings | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  refreshAISettings: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [aiSettings, setAiSettings] = useState<AISettings | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshAISettings = useCallback(async () => {
    try {
      const { data } = await api.get<AISettings>("/profile/ai-settings");
      setAiSettings(data);
    } catch {
      setAiSettings(null);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem("copilot_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>("/auth/me");
      setUser(data);
      await refreshAISettings();
    } catch {
      localStorage.removeItem("copilot_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [refreshAISettings]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const { data } = await api.post<{ access_token: string; user: User }>("/auth/login", { email, password });
    localStorage.setItem("copilot_token", data.access_token);
    setUser(data.user);
    await refreshAISettings();
  };

  const register = async (fullName: string, email: string, password: string) => {
    const { data } = await api.post<{ access_token: string; user: User }>("/auth/register", {
      full_name: fullName,
      email,
      password,
    });
    localStorage.setItem("copilot_token", data.access_token);
    setUser(data.user);
    await refreshAISettings();
  };

  const logout = () => {
    localStorage.removeItem("copilot_token");
    setUser(null);
    setAiSettings(null);
  };

  return (
    <AuthContext.Provider value={{ user, aiSettings, loading, login, register, logout, refreshUser, refreshAISettings }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
