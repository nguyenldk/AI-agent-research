"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ApiError, getHealth, startPhase1Run, startPhase2Run } from "@/lib/api";
import { clearLatestRun, loadLatestRun, saveLatestRun } from "@/lib/storage";
import type { StoredRun } from "@/lib/types";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { InternalAuthPanel } from "@/components/InternalAuthPanel";
import { MockBanner } from "@/components/MockBanner";
import { RunIdCopy } from "@/components/RunIdCopy";
import { isAuthRequired } from "@/lib/authConfig";
import { canStartRuns, getStoredRole } from "@/lib/authRoles";
import { getStoredAuthToken } from "@/lib/authToken";

export default function RunsPage() {
  const [latest, setLatest] = useState<StoredRun | null>(null);
  const [loading, setLoading] = useState<"phase1" | "phase2" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [apiOk, setApiOk] = useState<boolean | null>(null);
  const authRequired = isAuthRequired();
  const hasToken = Boolean(getStoredAuthToken());
  const role = getStoredRole();
  const allowRunCreate = !authRequired || (hasToken && canStartRuns(role));

  useEffect(() => {
    setLatest(loadLatestRun());
    getHealth()
      .then(() => setApiOk(true))
      .catch(() => setApiOk(false));
  }, []);

  const startRun = useCallback(async (phase: "phase1" | "phase2") => {
    setLoading(phase);
    setError(null);
    try {
      const result = phase === "phase1" ? await startPhase1Run() : await startPhase2Run();
      const stored: StoredRun = {
        run_id: result.run_id,
        pipeline_version: result.pipeline_version,
        status: result.status,
        message: result.message,
        updated_at: new Date().toISOString(),
      };
      saveLatestRun(stored);
      setLatest(stored);
    } catch (e) {
      const msg = e instanceof ApiError ? e.detail : e instanceof Error ? e.message : "Unknown error";
      setError(msg);
    } finally {
      setLoading(null);
    }
  }, []);

  return (
    <>
      <MockBanner />
      <InternalAuthPanel />

      {authRequired && !hasToken ? (
        <section className="card" data-testid="access-denied">
          <h2>Access required</h2>
          <p>Save an internal API token above before using the dashboard.</p>
        </section>
      ) : null}

      <section className="card">
        <h1>Research runs</h1>
        <p>Trigger mock pipelines against the FastAPI backend. Latest run is stored in this browser.</p>
        {apiOk === false && (
          <ErrorState
            title="Backend unreachable"
            message="Start the API with: cd backend && uvicorn app.main:app --reload --app-dir ."
          />
        )}
        {apiOk === true && <p style={{ color: "var(--muted)", margin: 0 }}>Backend health: OK</p>}
      </section>

      {allowRunCreate ? (
      <section className="card">
        <h2>Start a run</h2>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem" }}>
          <button
            type="button"
            className="btn"
            disabled={loading !== null}
            onClick={() => startRun("phase1")}
          >
            {loading === "phase1" ? "Running Phase 1…" : "Start Phase 1 run"}
          </button>
          <button
            type="button"
            className="btn"
            disabled={loading !== null}
            onClick={() => startRun("phase2")}
          >
            {loading === "phase2" ? "Running Phase 2…" : "Start Phase 2 run"}
          </button>
        </div>
        {loading && <LoadingState message="Pipeline executing (mock agents)…" />}
        {error && <ErrorState message={error} />}
      </section>
      ) : null}

      <section className="card">
        <h2>Latest run</h2>
        {!latest && (
          <p style={{ color: "var(--muted)" }}>No run yet. Start Phase 1 or Phase 2 above.</p>
        )}
        {latest && (
          <>
            <p>
              <span className="badge">MOCK</span>{" "}
              <strong>{latest.pipeline_version}</strong> — {latest.status}
            </p>
            <RunIdCopy runId={latest.run_id} />
            <p>{latest.message}</p>
            <p>
              <Link href={`/runs/${latest.run_id}`} className="btn btn-secondary">
                View run overview
              </Link>
              <Link href={`/runs/${latest.run_id}/evidence`} className="btn btn-secondary">
                Evidence
              </Link>
              {latest.pipeline_version === "phase2" && (
                <>
                  {" "}
                  <Link href={`/runs/${latest.run_id}/ranked`} className="btn btn-secondary">
                    Ranked
                  </Link>
                  <Link href={`/runs/${latest.run_id}/formulas`} className="btn btn-secondary">
                    Formulas
                  </Link>
                  <Link href={`/runs/${latest.run_id}/dossiers`} className="btn btn-secondary">
                    Dossiers
                  </Link>
                  <Link href={`/runs/${latest.run_id}/report`} className="btn btn-secondary">
                    Report
                  </Link>
                </>
              )}
            </p>
            <button type="button" className="btn btn-secondary" onClick={() => { clearLatestRun(); setLatest(null); }}>
              Clear stored run
            </button>
          </>
        )}
      </section>
    </>
  );
}
