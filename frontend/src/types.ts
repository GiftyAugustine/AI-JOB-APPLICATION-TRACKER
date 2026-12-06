/**
 * TypeScript types that mirror the backend's Pydantic schemas (app/schemas.py).
 *
 * Why: TypeScript then checks our front-end code at build time. If we write
 * application.compnay (typo) or forget a required field, the build fails
 * instead of the app breaking in the browser.
 */

export type ApplicationStatus = "saved" | "applied" | "interview" | "offer" | "rejected";

// The same values as a list, for dropdowns and the stats cards
export const STATUSES: ApplicationStatus[] = ["saved", "applied", "interview", "offer", "rejected"];

export interface User {
  id: number;
  email: string;
  created_at: string;
}

export interface Application {
  id: number;
  company: string;
  role_title: string;
  job_url: string | null;
  status: ApplicationStatus;
  applied_date: string | null; // "2026-12-06"
  notes: string | null;
  created_at: string;
  updated_at: string;
}

// What we send to create an application ("?" = optional field)
export interface ApplicationInput {
  company: string;
  role_title: string;
  job_url?: string | null;
  status?: ApplicationStatus;
  applied_date?: string | null;
  notes?: string | null;
}

// Partial<T> = the same fields, but all optional (matches PATCH on the backend)
export type ApplicationUpdate = Partial<ApplicationInput>;

export interface ApplicationStats {
  total: number;
  // Record<K, V> = an object with a number for every status key
  by_status: Record<ApplicationStatus, number>;
}

export interface JobRequirements {
  job_title: string;
  company: string;
  location: string;
  working_hours: string;
  languages: string[];
  required_skills: string[];
  nice_to_have_skills: string[];
}

export interface SkillMatch {
  score: number | null;
  matched_required: string[];
  missing_required: string[];
  matched_nice_to_have: string[];
  missing_nice_to_have: string[];
}

export interface PostingAnalysis {
  requirements: JobRequirements;
  match: SkillMatch;
}
