import type { StoredRun } from "./types";

const LATEST_RUN_KEY = "fdr_latest_run";

export function saveLatestRun(run: StoredRun): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(LATEST_RUN_KEY, JSON.stringify(run));
}

export function loadLatestRun(): StoredRun | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(LATEST_RUN_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as StoredRun;
  } catch {
    return null;
  }
}

export function clearLatestRun(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(LATEST_RUN_KEY);
}
