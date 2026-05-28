"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError, getRanked } from "@/lib/api";
import { isEvidenceV2PreviewEnabled } from "@/lib/evidenceV2Preview";
import type { RankedResponse } from "@/lib/types";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";

export default function RankedPage({ params }: { params: Promise<{ runId: string }> }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [data, setData] = useState<RankedResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setRunId(p.runId);
      setLoading(true);
      getRanked(p.runId)
        .then(setData)
        .catch((e) => setError(e instanceof ApiError ? e.detail : "Failed to load ranked"))
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading ranked ingredients…" />;
  if (error) return <ErrorState message={error} />;
  if (!data?.ranked_ingredients?.length) return <EmptyState message="No ranked ingredients." />;

  return (
    <section className="card">
      <h2>
        Ranked ingredients <span className="badge">MOCK</span>
      </h2>
      <p style={{ fontSize: "0.88rem", color: "var(--muted)" }}>
        Rubric: {data.scoring_rubric_version ?? "—"}
        {isEvidenceV2PreviewEnabled() && runId ? (
          <>
            {" "}
            · Internal evidence v2 preview (does not affect scores) on the{" "}
            <Link href={`/runs/${runId}/evidence#v2-preview`}>Evidence page</Link>
          </>
        ) : null}
      </p>
      {data.weights_used && (
        <p style={{ fontSize: "0.82rem", fontFamily: "monospace" }}>
          Weights: {JSON.stringify(data.weights_used)}
        </p>
      )}
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Ingredient</th>
              <th>Score</th>
              <th>Recommendation</th>
            </tr>
          </thead>
          <tbody>
            {data.ranked_ingredients.map((row) => (
              <tr key={row.ingredient_id}>
                <td>{row.rank ?? "—"}</td>
                <td>
                  {runId ? (
                    <Link href={`/runs/${runId}/dossiers/${row.ingredient_id}`}>
                      {row.name ?? row.ingredient_id}
                    </Link>
                  ) : (
                    row.name ?? row.ingredient_id
                  )}
                </td>
                <td>{row.total_score ?? row.composite_score ?? "—"}</td>
                <td>{row.recommendation ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
