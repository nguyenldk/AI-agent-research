/** Phase 13: internal shadow preview gate (default off). */
export function isEvidenceV2PreviewEnabled(): boolean {
  const raw = process.env.NEXT_PUBLIC_ENABLE_EVIDENCE_V2_PREVIEW;
  if (raw === undefined || raw === "") {
    return false;
  }
  const normalized = raw.trim().toLowerCase();
  return normalized === "true" || normalized === "1" || normalized === "yes";
}
