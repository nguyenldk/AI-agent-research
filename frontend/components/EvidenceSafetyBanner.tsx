type Props = { retrievalMode?: string };

export function EvidenceSafetyBanner({ retrievalMode = "mock" }: Props) {
  const isLive = retrievalMode === "live_optional";
  const isDisabled = retrievalMode === "disabled";

  return (
    <div className="evidence-safety-banner" role="alert" data-testid="evidence-safety-banner">
      <strong>
        {isLive
          ? "[LIVE OPTIONAL — SCREENING ONLY]"
          : isDisabled
            ? "[RETRIEVAL DISABLED]"
            : "[MOCK/DEMO OUTPUT]"}
      </strong>
      <p style={{ margin: "0.35rem 0 0" }}>Not medical, legal, or regulatory advice.</p>
      <p style={{ margin: "0.35rem 0 0", fontSize: "0.88rem" }}>
        Evidence retrieval is screening only — not proof of efficacy. Displayed data does{" "}
        <strong>not</strong> affect ranking or total_score.
      </p>
      {isLive && (
        <p style={{ margin: "0.35rem 0 0", fontSize: "0.88rem" }}>
          Do not use this output for customer-facing claims. ClinicalTrials.gov registry records
          are metadata only unless results are reviewed.
        </p>
      )}
    </div>
  );
}
