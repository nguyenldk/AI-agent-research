import type { RetrievalProductSummary, ScientificEvidenceOutput } from "@/lib/types";

export const SCREENING_DISCLAIMERS = [
  "Evidence retrieval is screening only — not proof of efficacy.",
  "Evidence retrieval does not affect ranking.",
  "ClinicalTrials registry records are metadata only unless results are reviewed.",
  "Do not use this output for customer-facing claims.",
] as const;

export function retrievalModeLabel(mode: string | undefined): string {
  if (!mode) return "unknown";
  return mode;
}

export function retrievalModeBadgeClass(mode: string | undefined): string {
  switch (mode) {
    case "live_optional":
      return "badge-retrieval-live";
    case "disabled":
      return "badge-retrieval-disabled";
    case "mock":
    default:
      return "badge-retrieval-mock";
  }
}

/** Prefer persisted backend summary; otherwise derive minimal counts from sources. */
export function resolveRetrievalSummary(
  output: ScientificEvidenceOutput,
): RetrievalProductSummary {
  if (output.retrieval_product_summary) {
    return output.retrieval_product_summary;
  }
  const sources = output.evidence_sources ?? [];
  const live = sources.filter((s) => !s.is_mock).length;
  const mock = sources.filter((s) => s.is_mock).length;
  const registry = sources.filter(
    (s) => s.source_type === "clinical_trials" || Boolean(s.nct_id),
  ).length;
  const metadataOnly = (output.evidence_quality_assessments ?? []).filter(
    (a) =>
      a.claim_safety_level === "metadata_only" ||
      a.evidence_level === "registry_record",
  ).length;
  const errors = output.retrieval_errors ?? [];
  return {
    retrieval_mode: output.retrieval_mode ?? "mock",
    retrieval_status: output.retrieval_status ?? "ok",
    live_source_count: live,
    mock_source_count: mock,
    total_source_count: sources.length,
    registry_source_count: registry,
    metadata_only_assessment_count: metadataOnly,
    has_partial_retrieval: errors.length > 0 && live > 0,
    has_empty_retrieval:
      output.retrieval_status === "error" && sources.length === 0,
    screening_disclaimers: [...SCREENING_DISCLAIMERS],
  };
}
