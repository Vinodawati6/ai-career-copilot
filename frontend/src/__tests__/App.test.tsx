import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { LandingPage } from "../pages/LandingPage";
import { AuthPage } from "../pages/AuthPage";
import { ScoreRing, EmptyState } from "../components/ui/GlassCard";
import { SimpleMarkdown } from "../components/ui/SimpleMarkdown";
import { AuthProvider } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";

vi.mock("../lib/api", () => ({
  api: {
    get: vi.fn().mockRejectedValue(new Error("no token")),
    post: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  getApiError: (e: unknown) => String(e),
  downloadProtectedFile: vi.fn(),
}));

describe("AI Career Copilot Frontend Components", () => {
  it("renders the LandingPage with core product value and CTAs", () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/AI Career Intelligence/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Resume Analyzer/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Mock Interview Studio/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Launch Career Workspace/i })).toBeInTheDocument();
  });

  it("renders AuthPage with login/register toggle and Demo button", () => {
    render(
      <MemoryRouter>
        <ToastProvider>
          <AuthProvider>
            <AuthPage initialMode="login" />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );
    expect(screen.getByRole("button", { name: /Sign In to Workspace/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Sign in with Sample Demo Account/i })).toBeInTheDocument();
  });

  it("renders ScoreRing and EmptyState accurately", () => {
    render(
      <div>
        <ScoreRing score={84} label="ATS Estimate" />
        <EmptyState icon={<span>icon</span>} title="Nothing Here" description="Upload a file to begin." />
      </div>
    );
    expect(screen.getByText("84")).toBeInTheDocument();
    expect(screen.getByText("ATS Estimate")).toBeInTheDocument();
    expect(screen.getByText("Nothing Here")).toBeInTheDocument();
  });

  it("renders SimpleMarkdown headings, bold text, and bullets cleanly", () => {
    render(
      <SimpleMarkdown content={"### Strategy\n- Focus on **Python** and `FastAPI`."} />
    );
    expect(screen.getByText("Strategy")).toBeInTheDocument();
    expect(screen.getByText("Python")).toBeInTheDocument();
    expect(screen.getByText("FastAPI")).toBeInTheDocument();
  });
});
