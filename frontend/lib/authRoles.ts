/** Client-side role hint for UI gating (server enforces truth). */

export type InternalRole =
  | "developer_admin"
  | "internal_researcher"
  | "compliance_reviewer"
  | "read_only_viewer";

export function getStoredRole(): InternalRole | null {
  if (typeof window === "undefined") {
    return null;
  }
  const raw = sessionStorage.getItem("internal_api_role");
  if (!raw) {
    return null;
  }
  const normalized = raw.trim() as InternalRole;
  if (
    normalized === "developer_admin" ||
    normalized === "internal_researcher" ||
    normalized === "compliance_reviewer" ||
    normalized === "read_only_viewer"
  ) {
    return normalized;
  }
  return null;
}

export function setStoredRole(role: InternalRole): void {
  if (typeof window === "undefined") {
    return;
  }
  sessionStorage.setItem("internal_api_role", role);
}

export function canStartRuns(role: InternalRole | null): boolean {
  return role === "developer_admin" || role === "internal_researcher";
}

export function canViewEvidenceV2Preview(role: InternalRole | null): boolean {
  return (
    role === "developer_admin" ||
    role === "internal_researcher" ||
    role === "compliance_reviewer"
  );
}
