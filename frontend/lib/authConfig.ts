/** Phase 17: frontend auth gate (default off — matches local backend). */

export function isAuthRequired(): boolean {
  const raw = process.env.NEXT_PUBLIC_REQUIRE_AUTH;
  if (raw === undefined || raw === "") {
    return false;
  }
  const normalized = raw.trim().toLowerCase();
  return normalized === "true" || normalized === "1" || normalized === "yes";
}
