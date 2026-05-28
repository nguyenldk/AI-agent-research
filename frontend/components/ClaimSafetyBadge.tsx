import {
  formatClaimSafetyLabel,
  getClaimSafetyWarning,
  getEvidenceLevelWarning,
  type ClaimSafetyLevel,
} from "@/lib/evidenceUx";

type Props = { level: string; compact?: boolean };

function badgeClass(level: string): string {
  if (level === "prohibited_claim" || level === "unsafe_therapeutic_claim") {
    return "claim-badge claim-badge-danger";
  }
  if (level === "metadata_only" || level === "insufficient_evidence") {
    return "claim-badge claim-badge-warn";
  }
  if (level === "mock_demo") {
    return "claim-badge claim-badge-mock";
  }
  return "claim-badge claim-badge-neutral";
}

export function ClaimSafetyBadge({ level, compact = false }: Props) {
  const warning = getClaimSafetyWarning(level as ClaimSafetyLevel);
  return (
    <span className={badgeClass(level)} title={warning ?? undefined}>
      {formatClaimSafetyLabel(level)}
      {!compact && warning && (
        <span className="claim-badge-hint"> — {warning}</span>
      )}
    </span>
  );
}

export function InlineEvidenceWarning({
  evidenceLevel,
  claimSafetyLevel,
  isMock,
}: {
  evidenceLevel?: string;
  claimSafetyLevel?: string;
  isMock?: boolean;
}) {
  const messages: string[] = [];
  if (isMock) {
    messages.push("Mock/demo source — not live literature.");
  }
  if (evidenceLevel) {
    const w = getEvidenceLevelWarning(evidenceLevel);
    if (w) messages.push(w);
  }
  if (claimSafetyLevel) {
    const w = getClaimSafetyWarning(claimSafetyLevel as ClaimSafetyLevel);
    if (w && !messages.includes(w)) messages.push(w);
  }
  if (!messages.length) return null;
  return (
    <ul className="inline-warnings">
      {messages.map((m) => (
        <li key={m}>{m}</li>
      ))}
    </ul>
  );
}
