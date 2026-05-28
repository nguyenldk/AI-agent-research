import Link from "next/link";
import { getApiBaseUrl } from "@/lib/api";

export default function HomePage() {
  const apiBase = getApiBaseUrl();

  return (
    <>
      <div className="mock-banner" role="alert">
        <strong>[MOCK/DEMO OUTPUT]</strong>
        This dashboard displays deterministic mock research data only. Not medical,
        legal, or regulatory advice.
      </div>

      <section className="card">
        <h1>Project overview</h1>
        <p>
          Robin-inspired multi-agent pipeline for Australia-first fasting drink
          ingredient research. Phase 1 ranks seed ingredients; Phase 2 adds formula
          concepts, dossiers, and a research report — all in <strong>mock mode</strong>.
        </p>
        <p>
          <strong>API base:</strong> {apiBase}
        </p>
      </section>

      <div className="grid-2">
        <section className="card">
          <h2>Phase 1</h2>
          <p>Six agents: discovery → evidence → safety → compliance → feasibility → ranking.</p>
          <p>
            <code>POST /api/runs</code>
          </p>
        </section>
        <section className="card">
          <h2>Phase 2</h2>
          <p>Phase 1 chain plus formula builder and research report generator.</p>
          <p>
            <code>POST /api/runs/phase2</code>
          </p>
        </section>
      </div>

      <section className="card">
        <h2>Dashboard sections</h2>
        <ul>
          <li>Start Phase 1 or Phase 2 runs</li>
          <li>View run overview and read-only evidence (Phase 1+)</li>
          <li>Ranked ingredients, formulas, dossiers, and report (Phase 2)</li>
        </ul>
        <p>
          <Link href="/runs" className="btn" style={{ display: "inline-flex", marginTop: "0.5rem" }}>
            Open runs dashboard
          </Link>
        </p>
      </section>

      <section className="card">
        <h2>Out of scope (Phase 3)</h2>
        <ul>
          <li>Real LLM calls</li>
          <li>PubMed, ClinicalTrials.gov, FSANZ/TGA live retrieval</li>
          <li>Consumer scraping</li>
          <li>Pilot upload loop</li>
          <li>Authentication or deployment</li>
        </ul>
      </section>
    </>
  );
}
