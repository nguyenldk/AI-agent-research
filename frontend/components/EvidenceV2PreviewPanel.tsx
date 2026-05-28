"use client";

import { useEffect, useState } from "react";

import { getEvidenceV2Preview } from "@/lib/api";
import type { EvidenceV2PreviewResponse } from "@/lib/types";

const REQUIRED_COPY = [
  "Preview only — does not affect ranking.",
  "Not a customer-facing claim.",
  "Not medical, legal, or regulatory advice.",
  "Mock/demo evidence is not scored as real evidence.",
  "Registry or metadata-only evidence is not proof of efficacy.",
  "Claim-blocked ingredients require review before any external use.",
] as const;

type Props = {
  runId: string;
};

export function EvidenceV2PreviewPanel({ runId }: Props) {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<EvidenceV2PreviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open || data || loading) {
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    getEvidenceV2Preview(runId)
      .then((res) => {
        if (!cancelled) {
          setData(res);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load evidence v2 preview");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [open, runId, data, loading]);

  return (
    <section id="v2-preview" className="card evidence-v2-preview-card">
      <button
        type="button"
        className="evidence-v2-preview-toggle"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        {open ? "▾" : "▸"} Evidence v2 preview (internal)
      </button>
      {open ? (
        <div className="evidence-v2-preview-body">
          <p className="evidence-muted-sm">
            Shadow scoring from persisted scientific_evidence only. Does not change canonical_v1,
            total_score, ranking, formulas, dossiers, reports, exports, or claims.
          </p>
          <ul className="evidence-v2-preview-copy">
            {REQUIRED_COPY.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          {data?.disclaimers?.length ? (
            <ul className="evidence-v2-preview-disclaimers evidence-muted-sm">
              {data.disclaimers.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
          ) : null}
          {loading ? <p className="evidence-muted">Loading preview…</p> : null}
          {error ? (
            <p className="state-box state-error" role="alert">
              {error}
            </p>
          ) : null}
          {data && !loading && !error ? (
            <>
              {data.unavailable_reason ? (
                <p className="state-warning">
                  Preview unavailable: {data.unavailable_reason.replace(/_/g, " ")}
                </p>
              ) : null}
              {data.ingredients.length === 0 && !data.unavailable_reason ? (
                <p className="evidence-muted">No ingredient preview rows.</p>
              ) : null}
              {data.ingredients.length > 0 ? (
                <div className="table-wrap">
                  <table className="data-table evidence-v2-preview-table">
                    <thead>
                      <tr>
                        <th>Ingredient</th>
                        <th>v2 score</th>
                        <th>Band</th>
                        <th>Blocked</th>
                        <th>Review</th>
                        <th>SH gates</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.ingredients.map((row) => (
                        <tr key={row.ingredient_id}>
                          <td>{row.ingredient_id}</td>
                          <td>{row.evidence_score_v2 ?? "—"}</td>
                          <td>{row.band}</td>
                          <td>{row.claim_blocked ? "yes" : "no"}</td>
                          <td>{row.claim_review_required ? "yes" : "no"}</td>
                          <td>{row.strong_human_gates_passed ? "yes" : "no"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
