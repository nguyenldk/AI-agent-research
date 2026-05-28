"use client";

import { useEffect, useState } from "react";
import { ApiError, getReportMarkdown } from "@/lib/api";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";

export default function ReportPage({ params }: { params: Promise<{ runId: string }> }) {
  const [markdown, setMarkdown] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setLoading(true);
      getReportMarkdown(p.runId)
        .then(setMarkdown)
        .catch((e) => setError(e instanceof ApiError ? e.detail : "Failed to load report"))
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading research report…" />;
  if (error) return <ErrorState message={error} />;
  if (!markdown) return <EmptyState message="Report is empty." />;

  return (
    <section className="card">
      <h2>
        Research report <span className="badge">MOCK</span>
      </h2>
      <article className="markdown-body">{markdown}</article>
    </section>
  );
}
