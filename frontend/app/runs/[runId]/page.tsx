"use client";

import { useEffect, useState } from "react";
import { ApiError, getRun } from "@/lib/api";
import type { RunDetailResponse } from "@/lib/types";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";
import { MockBanner } from "@/components/MockBanner";

export default function RunDetailPage({ params }: { params: Promise<{ runId: string }> }) {
  const [data, setData] = useState<RunDetailResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setLoading(true);
      getRun(p.runId)
        .then(setData)
        .catch((e) => setError(e instanceof ApiError ? e.detail : "Failed to load run"))
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading run summary…" />;
  if (error) return <ErrorState message={error} />;
  if (!data) return <EmptyState message="No run data." />;

  return (
    <section className="card">
      <h2>Run overview</h2>
      <p>
        Status: <strong>{data.status}</strong> · Mode: {data.agent_mode} · Pipeline:{" "}
        {data.pipeline_version}
      </p>
      {data.started_at && (
        <p style={{ fontSize: "0.88rem", color: "var(--muted)" }}>
          {data.started_at} → {data.completed_at ?? "—"}
        </p>
      )}

      <h3>Agent executions</h3>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Agent</th>
              <th>Status</th>
              <th>Confidence</th>
            </tr>
          </thead>
          <tbody>
            {data.executions.map((ex) => (
              <tr key={ex.agent_name}>
                <td>{ex.agent_name}</td>
                <td>{ex.status}</td>
                <td>{ex.confidence_score ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {data.top_ranked.length > 0 && (
        <>
          <h3>Top ranked (preview)</h3>
          <MockBanner />
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Ingredient</th>
                  <th>Score</th>
                </tr>
              </thead>
              <tbody>
                {data.top_ranked.map((row, i) => (
                  <tr key={String(row.ingredient_id ?? i)}>
                    <td>{String(row.rank ?? "—")}</td>
                    <td>{String(row.name ?? row.ingredient_id ?? "—")}</td>
                    <td>{String(row.composite_score ?? "—")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {data.pipeline_version === "phase1" && data.formulas.length === 0 && (
        <p style={{ color: "var(--muted)" }}>
          Formula concepts and dossiers are available after a Phase 2 run.
        </p>
      )}
    </section>
  );
}
