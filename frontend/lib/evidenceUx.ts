/** Pure UX helpers for evidence claim safety display (Phase 7). */

export type ClaimSafetyLevel =
  | "safe_structure_function"
  | "cautious_support"
  | "insufficient_evidence"
  | "unsafe_therapeutic_claim"
  | "prohibited_claim"
  | "metadata_only"
  | "mock_demo";

export function getClaimSafetyWarning(level: ClaimSafetyLevel): string | null {
  switch (level) {
    case "prohibited_claim":
      return "Potentially unsafe claim language detected — do not use in customer-facing claims.";
    case "unsafe_therapeutic_claim":
      return "Therapeutic framing detected — not suitable for structure/function positioning.";
    case "metadata_only":
      return "Metadata/registry record only — not proof of efficacy or safety outcomes.";
    case "mock_demo":
      return "Mock/demo source — not live literature.";
    case "insufficient_evidence":
      return "Insufficient evidence for product claims.";
    default:
      return null;
  }
}

export function getEvidenceLevelWarning(level: string): string | null {
  if (level === "registry_record" || level === "unknown_or_metadata_only") {
    return "Metadata/registry record only — not proof of efficacy or safety outcomes.";
  }
  if (level === "mock_demo") {
    return "Mock/demo gap — illustrative only.";
  }
  return null;
}

export function formatClaimSafetyLabel(level: string): string {
  return level.replace(/_/g, " ");
}
