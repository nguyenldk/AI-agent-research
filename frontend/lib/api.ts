import { getAuthHeaders } from "./authToken";
import type {
  DossiersListResponse,
  EvidenceV2PreviewResponse,
  FormulasResponse,
  RankedResponse,
  RunCreateResponse,
  RunDetailResponse,
  ScientificEvidenceResponse,
} from "./types";

const DEFAULT_BASE = "http://127.0.0.1:8000";

export function getApiBaseUrl(): string {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL || DEFAULT_BASE;
  return base.replace(/\/$/, "");
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function parseError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    return JSON.stringify(body.detail ?? body);
  } catch {
    return res.statusText || `HTTP ${res.status}`;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...getAuthHeaders(),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseError(res));
  }
  return res.json() as Promise<T>;
}

async function requestText(path: string): Promise<string> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    headers: {
      Accept: "text/markdown, text/plain, */*",
      ...getAuthHeaders(),
    },
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseError(res));
  }
  return res.text();
}

export async function getHealth(): Promise<{ status: string }> {
  return requestJson("/api/health");
}

export async function startPhase1Run(): Promise<RunCreateResponse> {
  return requestJson("/api/runs", { method: "POST" });
}

export async function startPhase2Run(): Promise<RunCreateResponse> {
  return requestJson("/api/runs/phase2", { method: "POST" });
}

export async function getRun(runId: string): Promise<RunDetailResponse> {
  return requestJson(`/api/runs/${runId}`);
}

export async function getRanked(runId: string): Promise<RankedResponse> {
  return requestJson(`/api/runs/${runId}/ranked`);
}

export async function getFormulas(runId: string): Promise<FormulasResponse> {
  return requestJson(`/api/runs/${runId}/formulas`);
}

export async function getDossiers(runId: string): Promise<DossiersListResponse> {
  return requestJson(`/api/runs/${runId}/dossiers`);
}

export async function getDossierMarkdown(
  runId: string,
  ingredientId: string
): Promise<string> {
  return requestText(`/api/runs/${runId}/dossiers/${ingredientId}`);
}

export async function getReportMarkdown(runId: string): Promise<string> {
  return requestText(`/api/runs/${runId}/report`);
}

/** Read-only persisted Scientific Evidence Agent output (Phase 7). No retrieval side effects. */
export async function getScientificEvidence(
  runId: string
): Promise<ScientificEvidenceResponse> {
  return requestJson(`/api/runs/${runId}/agents/scientific_evidence`);
}

/** Phase 13: gated internal shadow preview (404 when backend flag off). */
export async function getEvidenceV2Preview(
  runId: string
): Promise<EvidenceV2PreviewResponse> {
  return requestJson(`/api/runs/${runId}/evidence-v2-preview`);
}
