"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError, getDossiers } from "@/lib/api";
import type { DossiersListResponse } from "@/lib/types";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";

export default function DossiersListPage({ params }: { params: Promise<{ runId: string }> }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [data, setData] = useState<DossiersListResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setRunId(p.runId);
      setLoading(true);
      getDossiers(p.runId)
        .then(setData)
        .catch((e) => setError(e instanceof ApiError ? e.detail : "Failed to load dossiers"))
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading dossier list…" />;
  if (error) return <ErrorState message={error} />;
  if (!data?.dossiers?.length) return <EmptyState message="No dossiers for this run." />;

  return (
    <section className="card">
      <h2>
        Ingredient dossiers <span className="badge">MOCK</span>
      </h2>
      <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
        Top ranked ingredients (mock export). Select a dossier to view full Markdown.
      </p>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Ingredient ID</th>
              <th>Preview</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {data.dossiers.map((d) => (
              <tr key={d.ingredient_id}>
                <td>{d.ingredient_id}</td>
                <td style={{ maxWidth: 400 }}>{d.markdown_preview}…</td>
                <td>
                  {runId && (
                    <Link href={`/runs/${runId}/dossiers/${d.ingredient_id}`}>Open</Link>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
