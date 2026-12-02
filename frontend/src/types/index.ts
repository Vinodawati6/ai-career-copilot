export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface UserProfile {
  id: number;
  user_id: number;
  full_name: string;
  email: string;
  headline: string;
  location: string;
  experience_level: string;
  years_of_experience: number;
  education: string;
  target_roles: string[];
  career_interests: string[];
  preferred_locations: string[];
  expected_salary: string;
  work_preference: string;
  bio: string;
  linkedin_url: string;
  apna_url: string;
  github_url: string;
  portfolio_url: string;
  updated_at: string;
}

export interface AISettings {
  preferred_provider: "auto" | "gemini" | "openai" | "demo";
  active_provider: string;
  is_demo_mode: boolean;
  has_gemini_key: boolean;
  gemini_key_masked: string | null;
  gemini_model: string;
  has_openai_key: boolean;
  openai_key_masked: string | null;
  openai_base_url: string;
  openai_model: string;
  total_tokens_used: number;
  embedding_engine: string;
}

export interface ResumeAnalysis {
  id: number;
  resume_id: number;
  ats_score_estimate: number;
  is_estimate_disclaimer: string;
  section_scores: Record<string, number>;
  strengths: string[];
  weaknesses: string[];
  missing_keywords: string[];
  recommendations: string[];
  rewritten_summary: string;
  suggested_bullets: string[];
  grammar_clarity_feedback: string;
  provider_used: string;
  tokens_used: number;
  created_at: string;
}

export interface ResumeItem {
  id: number;
  title: string;
  filename: string;
  file_type: string;
  raw_text: string;
  parsed_data: {
    contact?: { name?: string; email?: string; phone?: string; location?: string; links?: string[] };
    summary?: string;
    education?: string[];
    skills?: string[];
    experience?: string[];
    projects?: string[];
    certifications?: string[];
  };
  is_primary: boolean;
  created_at: string;
  latest_analysis: ResumeAnalysis | null;
}

export interface JobMatch {
  id: number;
  resume_id: number;
  job_description_id: number;
  job_title: string;
  company: string;
  overall_match: number;
  skills_match: number;
  experience_match: number;
  education_match: number;
  keyword_match: number;
  semantic_similarity: number;
  matched_skills: string[];
  missing_skills: string[];
  important_keywords: string[];
  unsatisfied_requirements: string[];
  recommendations: string[];
  explanation: string;
  provider_used: string;
  created_at: string;
}

export interface DiscoveredJob {
  id: string | number;
  title: string;
  company: string;
  location: string;
  work_mode: string;
  experience_level: string;
  salary_range: string;
  required_skills: string[];
  description: string;
  apply_url: string;
  source: string;
  is_sample_data: boolean;
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  why_matches: string;
}

export interface PortalLinkItem {
  id: "linkedin" | "apna";
  name: string;
  search_url: string;
  portal_home_url: string;
  profile_url: string;
  is_connected: boolean;
  description: string;
}

export interface PortalLinksResponse {
  search_query: string;
  target_role: string;
  location: string;
  skills_used: string[];
  linkedin_url: string;
  apna_url: string;
  linkedin_connected: boolean;
  apna_connected: boolean;
  portals: PortalLinkItem[];
}

export interface QuickApplyPrepResponse {
  platform: string;
  job_url: string;
  match: JobMatch;
  cover_letter: CoverLetter;
  recruiter_note: string;
  application: JobApplication | null;
}

export interface SkillItem {
  id: number;
  name: string;
  category: "Technical" | "Soft" | "Tool" | "Domain";
  proficiency: "Beginner" | "Intermediate" | "Advanced";
  source: string;
  created_at: string;
}

export interface LearningTask {
  id: number;
  day_number: number;
  week_number: number;
  title: string;
  description: string;
  task_type: string;
  practice_assignment: string;
  is_completed: boolean;
  completed_at: string | null;
}

export interface LearningRoadmap {
  id: number;
  target_role: string;
  existing_skills: string[];
  missing_skills: string[];
  high_priority_skills: string[];
  recommended_technical_skills: string[];
  recommended_soft_skills: string[];
  weekly_goals: string[];
  project_recommendations: string[];
  roadmap_summary: string;
  progress_percentage: number;
  provider_used: string;
  created_at: string;
  tasks: LearningTask[];
}

export interface InterviewAnswer {
  id: number;
  question_number: number;
  question_text: string;
  user_answer: string;
  technical_accuracy: number;
  communication_score: number;
  relevance_score: number;
  confidence_score: number;
  completeness_score: number;
  overall_question_score: number;
  strengths: string[];
  weaknesses: string[];
  improved_answer: string;
  follow_up_question: string;
  created_at: string;
}

export interface InterviewSession {
  id: number;
  job_role: string;
  experience_level: string;
  interview_type: string;
  difficulty_level: string;
  status: string;
  questions: string[];
  overall_score: number;
  performance_report: {
    overall_score?: number;
    questions_answered?: number;
    dimension_averages?: Record<string, number>;
    verdict?: string;
    top_strengths?: string[];
    focus_areas?: string[];
  };
  provider_used: string;
  created_at: string;
  completed_at: string | null;
  answers: InterviewAnswer[];
}

export type ApplicationStatus = "Wishlist" | "Applied" | "Assessment" | "Interview" | "Offer" | "Rejected";

export interface JobApplication {
  id: number;
  company_name: string;
  job_title: string;
  location: string;
  salary_range: string;
  job_url: string;
  status: ApplicationStatus;
  applied_date: string;
  interview_date: string;
  follow_up_date: string;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  conversation_id: number;
  role: "user" | "assistant";
  content: string;
  suggested_questions: string[];
  provider_used: string;
  tokens_used: number;
  created_at: string;
}

export interface ChatConversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface ResumeContentData {
  full_name: string;
  headline: string;
  email: string;
  phone: string;
  location: string;
  links: string;
  summary: string;
  skills: string[];
  experience: string[];
  projects: string[];
  education: string[];
  certifications: string[];
}

export interface GeneratedResume {
  id: number;
  title: string;
  target_role: string;
  template_name: "modern_ats" | "executive_classic" | "technical_minimal";
  content_json: ResumeContentData;
  created_at: string;
  updated_at: string;
}

export interface CoverLetter {
  id: number;
  job_title: string;
  company_name: string;
  content: string;
  provider_used: string;
  created_at: string;
}

export interface DashboardMetrics {
  career_readiness_score: number;
  latest_ats_score: number | null;
  average_job_match: number | null;
  skill_completion_pct: number;
  total_applications: number;
  offers_received: number;
  interview_conversion_rate: number;
  interview_performance: number | null;
  total_interviews: number;
  learning_progress: number;
  total_resumes: number;
  total_skills: number;
  application_status_breakdown: { status: string; count: number }[];
  weekly_application_trends: { week: string; applications: number }[];
  readiness_radar: { metric: string; score: number }[];
  recent_job_matches?: {
    job_title: string;
    overall_match: number;
    skills_match: number;
    semantic_similarity: number;
  }[];
  interview_score_trend?: {
    session: string;
    score: number;
  }[];
  recommended_next_actions: { title: string; description: string; route: string }[];
}
