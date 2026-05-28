"use client";

import { useEffect, useState } from "react";
import { ApiError, getScientificEvidence } from "@/lib/api";
import type { ScientificEvidenceOutput } from "@/lib/types";
import { EvidenceRunView } from "@/components/EvidenceRunView";
import { EvidenceV2PreviewPanel } from "@/components/EvidenceV2PreviewPanel";
import { canViewEvidenceV2Preview, getStoredRole } from "@/lib/authRoles";
import { isAuthRequired } from "@/lib/authConfig";
import { isEvidenceV2PreviewEnabled } from "@/lib/evidenceV2Preview";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { EmptyState } from "@/components/EmptyState";

export default function EvidencePage({ params }: { params: Promise<{ runId: string }> }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [output, setOutput] = useState<ScientificEvidenceOutput | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    params.then((p) => {
      setRunId(p.runId);
      setLoading(true);
      getScientificEvidence(p.runId)
        .then((res) => setOutput(res.output))
        .catch((e) =>
          setError(
            e instanceof ApiError
              ? e.detail
              : "Could not load scientific evidence. Check the run ID and that the pipeline completed.",
          ),
        )
        .finally(() => setLoading(false));
    });
  }, [params]);

  if (loading) return <LoadingState message="Loading scientific evidence (read-only)…" />;
  if (error) return <ErrorState title="Evidence unavailable" message={error} />;
  if (!output) return <EmptyState message="No scientific evidence output for this run." />;

  return (
    <>
      <EvidenceRunView output={output} />
      {isEvidenceV2PreviewEnabled() &&
      runId &&
      (!isAuthRequired() || canViewEvidenceV2Preview(getStoredRole())) ? (
        <EvidenceV2PreviewPanel runId={runId} />
      ) : null}
    </>
  );
}
