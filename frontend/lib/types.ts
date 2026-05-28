export type RunCreateResponse = {
  run_id: string;
  status: string;
  message: string;
  agent_mode: string;
  pipeline_version: string;
  agents_executed: string[];
};

export type RunDetailResponse = {
  run_id: string;
  status: string;
  agent_mode: string;
  pipeline_version: string;
  started_at: string | null;
  completed_at: string | null;
  executions: Array<{
    agent_name: string;
    status: string;
    confidence_score: number | null;
    output_preview: unknown;
  }>;
  top_ranked: Array<Record<string, unknown>>;
  formulas: Array<Record<string, unknown>>;
  config: Record<string, unknown>;
};

export type RankedIngredient = {
  ingredient_id: string;
  rank?: number;
  name?: string;
  total_score?: number;
  composite_score?: number;
  recommendation?: string;
  dimension_scores?: Record<string, number>;
};

export type RankedResponse = {
  run_id: string;
  is_mock: boolean;
  scoring_rubric_version?: string;
  weights_used?: Record<string, number>;
  ranked_ingredients: RankedIngredient[];
};

export type FormulasResponse = {
  run_id: string;
  is_mock: boolean;
  formulas: Array<Record<string, unknown>>;
};

export type DossiersListResponse = {
  run_id: string;
  is_mock: boolean;
  dossiers: Array<{ ingredient_id: string; markdown_preview: string }>;
};

export type StoredRun = {
  run_id: string;
  pipeline_version: string;
  status: string;
  message: string;
  updated_at: string;
};

export type EvidenceSourceSummary = {
  source_id: string;
  source_type: string;
  title: string;
  ingredient_query: string;
  url?: string | null;
  pmid?: string | null;
  nct_id?: string | null;
  citation_text: string;
  is_mock: boolean;
};

export type GroundedEvidenceObservation = {
  observation_id: string;
  ingredient_id: string;
  ingredient_name?: string | null;
  observation_type: string;
  statement: string;
  source_ids: string[];
  confidence: number;
  limitations: string[];
  is_mock: boolean;
};

export type EvidenceQualityAssessment = {
  assessment_id: string;
  ingredient_id: string;
  ingredient_name?: string | null;
  source_id: string;
  source_type: string;
  evidence_level: string;
  study_type: string;
  human_relevance: string;
  fasting_relevance: string;
  safety_relevance: string;
  directness: string;
  confidence_score: number;
  limitations: string[];
  claim_safety_level: string;
  uncertainty_flags: string[];
  is_mock: boolean;
};

export type RetrievalProductSummary = {
  retrieval_mode: string;
  retrieval_status: string;
  live_source_count: number;
  mock_source_count: number;
  total_source_count: number;
  registry_source_count: number;
  metadata_only_assessment_count: number;
  has_partial_retrieval: boolean;
  has_empty_retrieval: boolean;
  screening_disclaimers: string[];
};

export type ScientificEvidenceOutput = {
  run_id: string;
  retrieval_mode: string;
  retrieval_status: string;
  confidence_score: number;
  evidence_sources: EvidenceSourceSummary[];
  grounded_observations: GroundedEvidenceObservation[];
  evidence_quality_assessments: EvidenceQualityAssessment[];
  grounding_errors: string[];
  evidence_profiles: Array<Record<string, unknown>>;
  retrieval_errors?: string[];
  retrieval_product_summary?: RetrievalProductSummary | null;
};

export type ScientificEvidenceResponse = {
  run_id: string;
  agent_name: string;
  output: ScientificEvidenceOutput;
};

export type EvidenceV2PreviewIngredient = {
  ingredient_id: string;
  evidence_score_v2: number | null;
  band: string;
  claim_blocked: boolean;
  claim_review_required: boolean;
  strong_human_gates_passed: boolean;
  excluded_source_ids: string[];
  mock_source_ids: string[];
  uncertainty_flags: string[];
  rationale: string;
};

export type EvidenceV2PreviewResponse = {
  run_id: string;
  enabled: boolean;
  preview_only: boolean;
  affects_ranking: boolean;
  affects_total_score: boolean;
  affects_claims: boolean;
  unavailable_reason: string | null;
  ingredients: EvidenceV2PreviewIngredient[];
  disclaimers: string[];
};
