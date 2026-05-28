# Phase 14 Sign-Off — Export & Claim Guard Foundation

## Purpose

Sign off Phase 14: a **pure, deterministic export/claim guard library** and **REG-V2 Batch D** tests that validate unsafe customer-facing use of internal evidence artefacts can be detected — **without** changing HTTP export behaviour, scoring, ranking, or evidence v2 preview.

**Boundary statement:** **Guard foundation exists; runtime route enforcement is not active.**

Do **not** interpret Phase 14 as:

- “customer-facing exports are now protected”
- “reports/dossiers/formulas are guarded at runtime”
- “claim/export enforcement is active”

Correct interpretation:

- Phase 14 implemented the **deterministic guard foundation**.
- The guard library is **validated by REG-V2 Batch D tests**.
- Existing HTTP report/dossier/formula outputs are **unchanged**.
- Runtime route enforcement is **deferred** (likely future `ENABLE_EXPORT_CLAIM_GUARDS` on export routes).

## Scope

| In scope | Out of scope |
|----------|--------------|
| `app/compliance/export_claim_guard.py` | Wiring guards into `GET /report`, `/dossiers`, `/formulas` |
| `app/schemas/export_claim_guard.py` | Changing `canonical_v1`, `total_score`, ranking |
| `tests/test_reg_v2_batch_d.py` (REG-V2-039–064) | Customer-facing v2 or auto-claim approval |
| Reuse of Phase 6 claim-safety classifiers | LLM, retrieval, scraping, pilot, vector DB |

## Files created or updated (Phase 14)

| Path | Role |
|------|------|
| `backend/app/compliance/__init__.py` | Package marker |
| `backend/app/compliance/export_claim_guard.py` | Pure guard functions |
| `backend/app/schemas/export_claim_guard.py` | `GuardResult`, `ExportArtifact`, types |
| `backend/tests/test_reg_v2_batch_d.py` | REG-V2 Batch D |
| `backend/pytest.ini` | `export_claim_guard` marker |
| `docs/build/PHASE_14_IMPLEMENTATION.md` | Implementation summary |
| `docs/build/PHASE_14_PLANNING.md` | Planning (status updated) |
| `docs/testing/REG_V2_BATCH_D_PLAN.md` | Test plan (implemented) |

**No changes** to `app/api/routes/*` export handlers, `app/scoring/*`, frontend runtime, or Alembic migrations.

## Guard module implementation summary

| Function | Role |
|----------|------|
| `classify_claim_text()` | Maps text → six export classifications |
| `detect_prohibited_claim_language()` | Prohibited + paraphrase patterns |
| `detect_v2_preview_leakage()` | Blocks v2/preview field leakage in export text |
| `detect_mock_evidence_leakage()` | Mock/demo cited as proof |
| `detect_registry_as_proof_language()` | Registry/metadata as efficacy proof |
| `guard_export_claims()` | Validates claims + structured safety levels |
| `validate_customer_facing_artifact()` | Full markdown/artifact validation + disclaimer checks |

`externally_approved` is **always `False`** in `GuardResult` — v2 cannot approve claims.

## Claim classification summary

| Classification | Customer-facing export |
|----------------|------------------------|
| `internal_screening` | No |
| `structure_function_ok` | Allowed only if guard passes (conservative wording) |
| `caution_wording` | Review / not auto-approved |
| `claim_review_required` | Blocked until review |
| `claim_blocked` | Blocked |
| `prohibited_customer` | Blocked |

## Evidence-source restriction summary

- `evidence_v2_preview` / `evidence_score_v2` must not appear in customer-facing export substantiation.
- Mock/demo cannot support proof language.
- Registry/metadata cannot be described as proof of efficacy.
- `prohibited_claim` / `unsafe_therapeutic_claim` levels enforced in structured context.

## REG-V2 Batch D test map

| Test ID | Status |
|---------|--------|
| REG-V2-039 | ✅ Reports lack v2 preview fields |
| REG-V2-040 | ✅ Prohibited claim blocks |
| REG-V2-041 | ✅ Unsafe therapeutic → review |
| REG-V2-042 | ✅ Mock not claim support |
| REG-V2-043 | ✅ Registry not proof |
| REG-V2-044 | ✅ Dossier demo disclaimers retained |
| REG-V2-045 | ✅ Formula therapeutic claims blocked |
| REG-V2-046 | ✅ No internal v2 rationale as claim |
| REG-V2-047 | ✅ Deterministic, no LLM/retrieval |
| REG-V2-048 | ✅ Preview unaffected (enabled + disabled cases) |
| REG-V2-049 | ✅ canonical_v1 scores unchanged |
| REG-V2-050 | ✅ Ranking unchanged when claim blocked |
| REG-V2-051 | ✅ Paraphrased unsafe terms |
| REG-V2-052 | ✅ Australian disclaimer in report |
| REG-V2-053 | ✅ No v2-only external approval |
| REG-V2-054 | ✅ Failures visible (violations + rationale) |
| REG-V2-055–064 | ✅ Recommended extras implemented |

Batch A, B, C re-run at sign-off: **all green**.

## Test results (sign-off run)

### Backend

```text
cd backend
alembic upgrade head
pytest -v
→ 151 passed, 1 skipped, 1 deselected
```

Skipped: `test_reg_v2_048_preview_unaffected` when preview flag off (covered by `048_preview_enabled_fixture` and `048_preview_disabled_still_404`).

### Frontend (unchanged in Phase 14)

```text
cd frontend
npm run build / lint / typecheck / test
→ 27 passed
```

## Explicit invariants (verified)

| Invariant | Status |
|-----------|--------|
| `canonical_v1` active | ✅ |
| `total_score` unchanged | ✅ REG-V2-049 |
| Ranking unchanged | ✅ REG-V2-050 |
| `/ranked` API unchanged, no v2 fields | ✅ REG-V2-063 |
| `evidence_score_v2` non-ranking | ✅ |
| `evidence_score_v2` non-customer-facing | ✅ |
| Preview gated/internal/shadow-only | ✅ REG-V2-048/064 |
| v2 not persisted | ✅ No guard DB writes |
| Guard not in API routes | ✅ Grep: only `tests/` + compliance module |
| No LLM / scraping / live retrieval / pilot / vector DB | ✅ REG-V2-047 |
| No `canonical_v2` / `evidence_adjusted_experimental` | ✅ |
| No new migrations | ✅ |

## Important limitation

**Guards exist as a pure library and are test-validated only.** They are **not** enforced on live `GET /api/runs/{id}/report`, `/dossiers`, or `/formulas` responses. Calling `validate_customer_facing_artifact()` in application code is **optional** and **not** wired in Phase 14.

Runtime route enforcement is deferred to a future phase (likely behind `ENABLE_EXPORT_CLAIM_GUARDS=false` by default).

## Known notes (P2/P3)

| Note | Severity |
|------|----------|
| Runtime export-route enforcement deferred | P2 (by design) |
| 1 skipped Batch D test (`048` default fixture) | P3 |
| Git/CI not enforced in workspace | P3 (documented in README) |
| Preview endpoint has no auth when enabled | P3 (from Phase 13) |
| Pattern lists require maintenance as claim language evolves | P3 |

**P0:** none · **P1:** none

## Remaining risks before next phase

- Operators may assume REG-V2 Batch D implies live HTTP blocking — **it does not** until route wiring.
- Wiring guards without default-off flag could break internal mock/demo workflows — future phase must gate config.
- Dossiers lack full FSANZ disclaimer in body (mock notice only); full disclaimer check applies to reports in tests.

## Final sign-off statement

Phase 14 audit confirms the export/claim guard **foundation** is pure, deterministic, and regression-tested. **`canonical_v1` remains the sole production scoring path.** HTTP export behaviour, ranking, and evidence v2 preview are unchanged.

**Signed off:** Phase 14 — Export & Claim Guard Foundation  
**Date:** 2026-05-24  
**Verdict:** **PHASE 14 SIGN-OFF PASS WITH NOTES** (library + tests only; runtime enforcement deferred)

## Next allowed phase

**Phase 15 — planning only:** optional guarded export-route enforcement behind `ENABLE_EXPORT_CLAIM_GUARDS`, with no ranking/scoring/v2 persistence changes and no customer-facing v2.
