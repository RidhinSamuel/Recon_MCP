// Types and fetchers for Recon's read-only HTTP API (backend/recon/api.py).

export type Verdict = "pass" | "nudge" | "warn";

export interface CheckSummary {
  id: string;
  created_at: string;
  recon_time: string;
  day: string;
  user: string;
  project: string | null;
  question: string;
  verdict: Verdict;
  flags: string[];
  rule_ids: string[];
  status: string;
  followups: number;
}

export interface Frame {
  action: string;
  service: string;
  planned_day: string;
  change_type: string;
}

export interface MatchedRule {
  id: string;
  page: string;
  source: string;
  owner: string;
  effect: string;
  policy: string;
  requires: string[];
}

export interface CheckAttempt {
  attempt: number;
  problems: string[];
  output?: { why?: string; questions?: string[] };
}

export interface Followup {
  at: string;
  answers: string;
  gaps: string[];
  flags: string[];
  message: string;
}

export interface CheckRecord extends Omit<CheckSummary, "rule_ids" | "followups"> {
  context: string;
  frames: { llm: Frame | null; keywords: Frame };
  matched: MatchedRule[];
  suppressed: string[];
  conflicts: [string, string][];
  signals: string[];
  coaching: { why: string; questions: string[] } | null;
  coaching_source: "llm" | "llm_retry" | "template" | null;
  output_check: CheckAttempt[];
  on_call: { engineer: string; contact: string } | null;
  message: string;
  followups: Followup[];
}

export interface PolicyInfo {
  pages: { path: string; id: string; title: string; kind: string; scope: string; owner: string; last_reviewed: string; effective_from: string | null }[];
  projects: string[];
  active_rules: { id: string; source: string; scope: string; effect: string; policy: string }[];
  issues: { level: string; code: string; message: string }[];
}

export interface ConnectInfo {
  server_name: string;
  repo: string;
  marketplace: string;
  plugin: string;
  package_subdir: string;
  projects: string[];
  tools: string[];
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`);
  return res.json() as Promise<T>;
}

export const fetchChecks = () => get<CheckSummary[]>("/api/checks");
export const fetchCheck = (id: string) => get<CheckRecord>(`/api/checks/${id}`);
export const fetchPolicy = () => get<PolicyInfo>("/api/policy");
export const fetchConnect = () => get<ConnectInfo>("/api/connect");
