"use client";

import { useCallback, useEffect, useState } from "react";
import { isAuthRequired } from "@/lib/authConfig";
import {
  clearStoredAuthToken,
  getStoredAuthToken,
  setStoredAuthToken,
} from "@/lib/authToken";
import {
  canStartRuns,
  canViewEvidenceV2Preview,
  getStoredRole,
  setStoredRole,
  type InternalRole,
} from "@/lib/authRoles";

const ROLES: { value: InternalRole; label: string }[] = [
  { value: "internal_researcher", label: "Internal researcher" },
  { value: "compliance_reviewer", label: "Compliance reviewer" },
  { value: "read_only_viewer", label: "Read-only viewer" },
  { value: "developer_admin", label: "Developer admin" },
];

/** Local internal token entry when NEXT_PUBLIC_REQUIRE_AUTH=true. */
export function InternalAuthPanel() {
  const [token, setToken] = useState("");
  const [role, setRole] = useState<InternalRole>("internal_researcher");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const existing = getStoredAuthToken();
    if (existing) {
      setToken(existing);
      setSaved(true);
    }
    const existingRole = getStoredRole();
    if (existingRole) {
      setRole(existingRole);
    }
  }, []);

  const onSave = useCallback(() => {
    if (!token.trim()) {
      return;
    }
    setStoredAuthToken(token);
    setStoredRole(role);
    setSaved(true);
  }, [token, role]);

  const onClear = useCallback(() => {
    clearStoredAuthToken();
    setToken("");
    setSaved(false);
  }, []);

  if (!isAuthRequired()) {
    return null;
  }

  return (
    <section className="card" data-testid="internal-auth-panel">
      <h2>Internal access</h2>
      <p style={{ fontSize: "0.9rem", color: "var(--muted)" }}>
        Enter the internal API token for staging. Not stored in logs. Session only.
      </p>
      <label style={{ display: "block", marginTop: "0.75rem" }}>
        Bearer token
        <input
          type="password"
          autoComplete="off"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          style={{ display: "block", width: "100%", marginTop: "0.25rem" }}
          data-testid="internal-auth-token"
        />
      </label>
      <label style={{ display: "block", marginTop: "0.75rem" }}>
        UI role hint (server enforces access)
        <select
          value={role}
          onChange={(e) => setRole(e.target.value as InternalRole)}
          style={{ display: "block", marginTop: "0.25rem" }}
          data-testid="internal-auth-role"
        >
          {ROLES.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>
      </label>
      <div style={{ marginTop: "0.75rem", display: "flex", gap: "0.5rem" }}>
        <button type="button" onClick={onSave}>
          Save session
        </button>
        <button type="button" onClick={onClear}>
          Clear
        </button>
      </div>
      {saved ? (
        <p style={{ marginTop: "0.5rem", fontSize: "0.85rem" }}>
          Token saved for this browser session.
          {!canStartRuns(role) ? " Run creation is hidden for read-only role." : null}
          {!canViewEvidenceV2Preview(role)
            ? " Evidence v2 preview is hidden for this role."
            : null}
        </p>
      ) : null}
    </section>
  );
}
