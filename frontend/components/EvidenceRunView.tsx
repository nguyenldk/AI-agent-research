import type { ScientificEvidenceOutput } from "@/lib/types";
import { ClaimSafetyBadge, InlineEvidenceWarning } from "@/components/ClaimSafetyBadge";
import { EvidenceSafetyBanner } from "@/components/EvidenceSafetyBanner";
import { EmptyState } from "@/components/EmptyState";
import {
  resolveRetrievalSummary,
  retrievalModeBadgeClass,
  retrievalModeLabel,
} from "@/lib/evidenceRetrievalUx";

function formatConfidence(value: number): string {
  if (Number.isNaN(value)) return "—";
  return value.toFixed(2);
}

type Props = { output: ScientificEvidenceOutput };

export function EvidenceRunView({ output }: Props) {
  const sources = output.evidence_sources ?? [];
  const observations = output.grounded_observations ?? [];
  const assessments = output.evidence_quality_assessments ?? [];
  const groundingErrors = output.grounding_errors ?? [];
  const retrievalErrors = output.retrieval_errors ?? [];
  const summary = resolveRetrievalSummary(output);
  const disclaimers =
    summary.screening_disclaimers.length > 0
      ? summary.screening_disclaimers
      : [];

  const mode = output.retrieval_mode ?? summary.retrieval_mode;
  const status = output.retrieval_status ?? summary.retrieval_status;

  return (
    <>
      <EvidenceSafetyBanner retrievalMode={mode} />

      <section
        className="card evidence-retrieval-panel"
        aria-labelledby="retrieval-status-heading"
        data-testid="evidence-retrieval-panel"
      >
        <h2 id="retrieval-status-heading">
          Retrieval status{" "}
          <span
            className={`badge badge-inline ${retrievalModeBadgeClass(mode)}`}
            data-testid="retrieval-mode-badge"
          >
            {retrievalModeLabel(mode)}
          </span>
        </h2>
        <p className="evidence-muted" data-testid="retrieval-status-line">
          Status: <strong>{status}</strong> · Live sources:{" "}
          <strong>{summary.live_source_count}</strong> · Mock sources:{" "}
          <strong>{summary.mock_source_count}</strong>
          {summary.registry_source_count > 0 && (
            <>
              {" "}
              · Registry (CT.gov) sources:{" "}
              <strong>{summary.registry_source_count}</strong>
            </>
          )}
        </p>

        {summary.has_partial_retrieval && (
          <p className="state-warn" data-testid="retrieval-partial-warning" role="alert">
            Partial retrieval: some adapters failed; listed sources are incomplete screening
            only.
          </p>
        )}
        {summary.has_empty_retrieval && (
          <p className="state-error" data-testid="retrieval-empty-warning" role="alert">
            No evidence sources retrieved. Check retrieval errors and uncertainty observations
            below — no efficacy conclusions are implied.
          </p>
        )}
        {summary.metadata_only_assessment_count > 0 && (
          <p className="state-warn" data-testid="registry-metadata-warning" role="alert">
            {summary.metadata_only_assessment_count} assessment(s) are registry or
            metadata-only — not proof of human clinical efficacy.
          </p>
        )}

        <ul className="evidence-disclaimer-list" data-testid="screening-disclaimers">
          {disclaimers.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </section>

      <section className="card" aria-labelledby="evidence-summary-heading">
        <h2 id="evidence-summary-heading">
          Scientific evidence <span className="badge">READ-ONLY</span>
        </h2>
        <p className="evidence-muted">
          Agent confidence: {formatConfidence(output.confidence_score ?? 0)}
        </p>
        <p className="evidence-muted-sm" data-testid="retrieval-readonly-notice">
          Persisted agent output only — this page does not trigger retrieval or change scores.
          Evidence quality is <strong>not</strong> used for ranking or total_score.
        </p>
      </section>

      {retrievalErrors.length > 0 && (
        <section className="card state-warn" aria-labelledby="retrieval-errors-heading">
          <h3 id="retrieval-errors-heading">Retrieval errors</h3>
          <ul data-testid="retrieval-errors-list">
            {retrievalErrors.map((err) => (
              <li key={err}>{err}</li>
            ))}
          </ul>
        </section>
      )}

      {groundingErrors.length > 0 && (
        <section className="card state-error" aria-labelledby="grounding-errors-heading">
          <h3 id="grounding-errors-heading">Grounding errors</h3>
          <ul>
            {groundingErrors.map((err) => (
              <li key={err}>{err}</li>
            ))}
          </ul>
        </section>
      )}

      <section className="card" aria-labelledby="evidence-sources-heading">
        <h3 id="evidence-sources-heading">Evidence sources ({sources.length})</h3>
        {sources.length === 0 ? (
          <EmptyState message="No evidence sources (retrieval may be disabled or failed)." />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Source ID</th>
                  <th scope="col">Type</th>
                  <th scope="col">Title</th>
                  <th scope="col">Query</th>
                  <th scope="col">Links</th>
                  <th scope="col">Mock</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((src) => (
                  <tr key={src.source_id}>
                    <td className="mono-cell">{src.source_id}</td>
                    <td>{src.source_type}</td>
                    <td className="wrap-cell">
                      {src.title ?? "—"}
                      {src.is_mock && (
                        <span className="badge badge-inline">MOCK</span>
                      )}
                      {!src.is_mock && src.source_type === "pubmed" && (
                        <span
                          className="badge badge-inline badge-screening"
                          data-testid="pubmed-screening-badge"
                        >
                          SCREENING
                        </span>
                      )}
                      {src.citation_text && (
                        <p className="evidence-muted-sm">{src.citation_text}</p>
                      )}
                      <InlineEvidenceWarning isMock={src.is_mock} />
                    </td>
                    <td>{src.ingredient_query ?? "—"}</td>
                    <td className="wrap-cell">
                      {src.url ? (
                        <a href={src.url} target="_blank" rel="noopener noreferrer">
                          Open source
                        </a>
                      ) : (
                        "—"
                      )}
                      {src.pmid && <div>PMID: {src.pmid}</div>}
                      {src.nct_id && <div>NCT: {src.nct_id}</div>}
                    </td>
                    <td>{src.is_mock ? "Yes" : "No"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card" aria-labelledby="grounded-obs-heading">
        <h3 id="grounded-obs-heading">Grounded observations ({observations.length})</h3>
        {observations.length === 0 ? (
          <EmptyState message="No grounded observations." />
        ) : (
          <ul className="obs-list">
            {observations.map((obs) => (
              <li key={obs.observation_id} className="obs-item">
                <div className="obs-meta">
                  <strong>{obs.observation_type}</strong>
                  {obs.ingredient_name && ` · ${obs.ingredient_name}`}
                  {obs.is_mock && <span className="badge badge-inline">MOCK</span>}
                  <span className="confidence-label">
                    confidence {formatConfidence(obs.confidence ?? 0)}
                  </span>
                </div>
                <p className="wrap-cell">{obs.statement}</p>
                {(obs.source_ids ?? []).length > 0 && (
                  <p className="mono-cell">source_ids: {(obs.source_ids ?? []).join(", ")}</p>
                )}
                {(obs.limitations ?? []).length > 0 && (
                  <p className="evidence-muted-sm">{(obs.limitations ?? []).join(" ")}</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card" aria-labelledby="quality-heading">
        <h3 id="quality-heading">
          Evidence quality assessments ({assessments.length})
        </h3>
        <p className="evidence-muted-sm" data-testid="not-scoring-notice">
          Screening classifications only — not used for canonical_v1 scoring or rank order.
          Evidence retrieval does not affect ranking.
        </p>
        {assessments.length === 0 ? (
          <EmptyState message="No quality assessments (retrieval disabled or no sources)." />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Source</th>
                  <th scope="col">Evidence level</th>
                  <th scope="col">Study type</th>
                  <th scope="col">Confidence</th>
                  <th scope="col">Claim safety</th>
                  <th scope="col">Uncertainty flags</th>
                </tr>
              </thead>
              <tbody>
                {assessments.map((qa) => (
                  <tr key={qa.assessment_id}>
                    <td className="wrap-cell">
                      <div className="mono-cell">{qa.source_id}</div>
                      {qa.ingredient_name && (
                        <div className="evidence-muted-sm">{qa.ingredient_name}</div>
                      )}
                      {qa.is_mock && <span className="badge badge-inline">MOCK</span>}
                    </td>
                    <td className="wrap-cell">
                      {(qa.evidence_level ?? "unknown").replace(/_/g, " ")}
                      <InlineEvidenceWarning
                        evidenceLevel={qa.evidence_level}
                        isMock={qa.is_mock}
                      />
                    </td>
                    <td>{(qa.study_type ?? "unknown").replace(/_/g, " ")}</td>
                    <td>{formatConfidence(qa.confidence_score ?? 0)}</td>
                    <td className="wrap-cell">
                      <ClaimSafetyBadge level={qa.claim_safety_level ?? "insufficient_evidence"} />
                    </td>
                    <td className="wrap-cell mono-cell">
                      {(qa.uncertainty_flags ?? []).join(", ") || "—"}
                      {(qa.limitations ?? []).length > 0 && (
                        <p className="evidence-muted-sm">{(qa.limitations ?? []).join(" ")}</p>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
