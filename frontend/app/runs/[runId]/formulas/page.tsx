"use client";

import { useEffect, useState } from "react";
import { ApiError, getFormulas } from "@/lib/api";
import type { FormulasResponse } from "@/lib/types";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";

export default function FormulasPage({ params }: { params: Promise<{ runId: string }> }) {
  const [data, setData] = useState<FormulasResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setLoading(true);
      getFormulas(p.runId)
        .then(setData)
        .catch((e) => setError(e instanceof ApiError ? e.detail : "Failed to load formulas"))
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading formula concepts…" />;
  if (error) return <ErrorState message={error} />;
  if (!data?.formulas?.length) return <EmptyState message="No formula concepts." />;

  return (
    <>
      {data.formulas.map((formula, idx) => {
        const f = formula as Record<string, unknown>;
        const ingredients = (f.ingredients as Array<Record<string, unknown>>) ?? [];
        const claims = (f.suggested_claims as string[]) ?? [];
        return (
          <section className="card" key={String(f.formula_id ?? idx)}>
            <h2>
              {String(f.variant_name ?? f.formula_id ?? `Formula ${idx + 1}`)}{" "}
              <span className="badge">MOCK</span>
            </h2>
            <p>{String(f.target_use ?? "")}</p>
            <p>
              <em>{String(f.rationale ?? "")}</em>
            </p>
            <h3>Ingredients</h3>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>mg/serve</th>
                    <th>Function</th>
                  </tr>
                </thead>
                <tbody>
                  {ingredients.map((ing) => (
                    <tr key={String(ing.ingredient_id)}>
                      <td>{String(ing.name ?? ing.ingredient_id)}</td>
                      <td>{String(ing.mg_per_serve ?? "—")}</td>
                      <td>{String(ing.function ?? "—")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {claims.length > 0 && (
              <>
                <h3>Suggested claims (screening only)</h3>
                <ul>
                  {claims.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              </>
            )}
          </section>
        );
      })}
    </>
  );
}
