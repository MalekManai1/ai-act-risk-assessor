export type InputType = "text" | "pdf" | "model_card";

export type AutonomyLevel =
  | "manual_assistive"
  | "decision_support"
  | "autonomous"
  | "unknown";

export type EvidenceQuality = "low" | "medium" | "high";

export type RiskTier =
  | "prohibited"
  | "high-risk"
  | "limited-risk"
  | "minimal-risk"
  | "gpai"
  | "unknown";

export type Severity = "low" | "medium" | "high" | "critical";

export type GapStatus = "met" | "partial" | "missing" | "not_applicable";

export type ValidationStatus = "pending" | "validated" | "corrected" | "rejected";

export interface AssessmentInput {
  system_name?: string | null;
  description: string;
  input_type?: InputType;
  source_filename?: string | null;
  created_at?: string;
}

export interface SystemProfile {
  system_name?: string | null;
  purpose: string;
  domain: string;
  users: string[];
  affected_persons: string[];
  input_data: string[];
  output: string;
  autonomy_level: AutonomyLevel;
  deployment_context: string;
  evidence_quality: EvidenceQuality;
  missing_information: string[];
}

export interface LegalCitation {
  article: string;
  title: string;
  source: string;
  quote_or_summary: string;
  relevance: string;
  kb_version: string;
}

export interface RiskClassification {
  risk_tier: RiskTier;
  legal_basis: LegalCitation[];
  confidence: number;
  borderline: boolean;
  requires_human_review: boolean;
  explanation: string;
}

export interface Obligation {
  article: string;
  title: string;
  risk_tier: string;
  required_evidence: string[];
  severity: Severity;
  source: string;
}

export interface GapFinding {
  obligation_article: string;
  obligation_title: string;
  status: GapStatus;
  severity: Severity;
  evidence_found: string[];
  missing_evidence: string[];
  recommendation: string;
  requires_human_review: boolean;
}

export interface HumanValidation {
  validation_status: ValidationStatus;
  validated_by?: string | null;
  corrections: Record<string, unknown>[];
  notes?: string | null;
  timestamp?: string | null;
}

export interface AssessmentResult {
  assessment_id: string;
  input: AssessmentInput;
  profile: SystemProfile | null;
  classification: RiskClassification | null;
  obligations: Obligation[];
  gaps: GapFinding[];
  human_validation: HumanValidation | null;
  report_path: string | null;
  current_step: string;
  errors: string[];
  is_mock: boolean;
}

export interface ReportPlaceholderResponse {
  assessment_id: string;
  is_mock: boolean;
  status: string;
  message: string;
}

export interface ApiError {
  message: string;
  status?: number;
}
