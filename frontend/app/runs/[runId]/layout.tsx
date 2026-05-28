"use client";

import { useEffect, useState } from "react";
import { getRun } from "@/lib/api";
import { RunSubNav } from "@/components/RunSubNav";
import { RunIdCopy } from "@/components/RunIdCopy";
import { MockBanner } from "@/components/MockBanner";

export default function RunLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ runId: string }>;
}) {
  const [runId, setRunId] = useState<string | null>(null);
  const [pipelineVersion, setPipelineVersion] = useState<string>("phase1");

  useEffect(() => {
    params.then((p) => {
      setRunId(p.runId);
      getRun(p.runId)
        .then((run) => setPipelineVersion(run.pipeline_version))
        .catch(() => setPipelineVersion("phase1"));
    });
  }, [params]);

  if (!runId) return <MockBanner />;

  const isPhase2 = pipelineVersion === "phase2";

  return (
    <>
      <MockBanner />
      <section className="card">
        <h1 style={{ fontSize: "1.1rem", marginBottom: "0.5rem" }}>Run</h1>
        <RunIdCopy runId={runId} />
        <p style={{ margin: "0.5rem 0 0" }}>
          Pipeline: <strong>{pipelineVersion}</strong>{" "}
          {!isPhase2 && (
            <span style={{ color: "var(--muted)" }}>
              — Phase 2 artifact pages require a Phase 2 run.
            </span>
          )}
        </p>
        <RunSubNav runId={runId} isPhase2={isPhase2} />
      </section>
      {children}
    </>
  );
}
