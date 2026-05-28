"use client";

import { useEffect, useState } from "react";
import { ApiError, getDossierMarkdown } from "@/lib/api";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";

export default function DossierDetailPage({
  params,
}: {
  params: Promise<{ runId: string; ingredientId: string }>;
}) {
  const [markdown, setMarkdown] = useState<string | null>(null);
  const [ingredientId, setIngredientId] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setIngredientId(p.ingredientId);
      setLoading(true);
      getDossierMarkdown(p.runId, p.ingredientId)
        .then(setMarkdown)
        .catch((e) => setError(e instanceof ApiError ? e.detail : "Failed to load dossier"))
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading dossier Markdown…" />;
  if (error) return <ErrorState message={error} />;
  if (!markdown) return <EmptyState message="Dossier is empty." />;

  return (
    <section className="card">
      <h2>
        Dossier: {ingredientId} <span className="badge">MOCK</span>
      </h2>
      <article className="markdown-body">{markdown}</article>
    </section>
  );
}
