# Phase 9 Sign-Off

## 1. Phase 9 objective

Resolve all **P1** design findings from Phase 8 Option B (P8B-AUD-001 through P8B-AUD-005) with **normative documentation** before any `evidence_score_v2` implementation. Phase 9 closes ambiguity on mock-only scoring, prohibited-claim veto, golden regression tests, and strong-human band gates.

**This phase is planning and design resolution only.** It does not change runtime behaviour.

## 2. Documentation-only scope

| In scope | Out of scope (confirmed not done) |
|----------|-----------------------------------|
| P1 resolution design doc | `evidence_score_v2` implementation |
| Phase 9 planning summary | Backend / frontend application code changes |
| Cross-links in proposal and Option B docs | Migrations |
| README phase status (minimal) | Runtime env vars for v2 |
| | Changes to `canonical_v1`, `total_score`, or ranking |
| | Real LLM, scraping, pilot loop |
| | Phase 10 implementation |

## 3. Audit result

**PASS** — Phase 9 planning signed off.

| Severity at audit | Count |
|-------------------|-------|
| P0 | 0 |
| P1 (blocking Phase 9 sign-off) | 0 |
| P2 / pre-implementation | 4 (carried forward below) |

## 4. Files involved

| File | Role |
|------|------|
| [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md) | Authoritative P1 resolutions, implementation gate, REG-V2 tests, UI requirements |
| [PHASE_9_PLANNING.md](PHASE_9_PLANNING.md) | Phase summary, rollout order, invariants |
| [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) | Parent design; updated cross-links and Phase 9 notes |
| [PHASE_8_OPTION_B.md](PHASE_8_OPTION_B.md) | Option B status; pointer to Phase 9 |
| [README.md](../../README.md) | Phase 9 signed-off status (minimal update) |

## 5. P1 issues from Phase 8 Option B — resolved (design)

| ID | Resolution (summary) |
|----|----------------------|
| **P8B-AUD-001** | Mock-only runs: `evidence_score_v2 = null`, band `mock_demo_not_scored`, UI **“Mock/demo only — not scored”** |
| **P8B-AUD-002** | Mock sources only in `A_mock`; never top-k; audit-only per-source numbers |
| **P8B-AUD-003** | `prohibited_claim` → v2 **0**, `claim_blocked=true`; `unsafe_therapeutic_claim` → cap **25** + review flag |
| **P8B-AUD-004** | Golden-file regression tests **REG-V2-001–032** when v2 disabled |
| **P8B-AUD-005** | Strong band requires **SH-01–SH-09** (≥2 non-mock sources, RCT/meta with abstract, no registry/title-only uplift) |

Full detail: [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md).

## 6. Test results (at sign-off)

Regression run after documentation-only changes:

```text
pytest -v   →  75 passed, 1 deselected (integration)
npm test    →  23 passed (8 files)
```

No change to application code in this sign-off task.

## 7. Critical invariants confirmed

| Invariant | Status |
|-----------|--------|
| `evidence_score_v2` | **Not implemented** |
| `canonical_v1` | **Active** — sole baseline for `total_score` and ranking |
| `total_score` | **Unchanged** |
| Ranking order | **Unchanged** |
| Evidence quality → scoring | **Not wired** |
| Backend application code (Phase 9) | **Unchanged** |
| Frontend application code (Phase 9) | **Unchanged** |
| Migrations | **None** |
| Runtime v2 env vars | **None added** |
| Real LLM / scraping / pilot loop | **Not added** |
| Future rollout | **Disabled by default · shadow-first** (documented) |

## 8. Issues carried forward

| ID | Severity | Description | When to address |
|----|----------|-------------|-----------------|
| **P9-AUD-001** | P2 | [EVIDENCE_SCORING_V2_PROPOSAL.md](../design/EVIDENCE_SCORING_V2_PROPOSAL.md) §7.2 still contains superseded pre-P1 formula (`S_raw = max(S_mock, S_real × O)`). P1 resolution is normative; align §7.2 in Phase 10 planning or first implementation PR. | Phase 10 |
| **P9-AUD-003** | P1 (pre-implementation) | Export/claim guard tests (P8B-AUD-008) must be specified before v2 affects dossier/report/export paths. | Phase 10 implementation spec |
| **P9-AUD-004** | P2 | Golden `canonical_v1` baseline capture not automated yet; required for REG-V2-001+. | First Phase 10 implementation task |
| **P9-AUD-005** | P2 | Score distribution / observation-level prohibited override edge cases (P8B-AUD-009/010) — workshop before experimental mode. | Before `experimental` rollout |

## 9. `evidence_score_v2` and Phase 10 status

- **`evidence_score_v2` remains unimplemented.** Production and mock pipelines continue to use **`canonical_v1`** only for `total_score` and ranking.
- **Phase 10 has not started.** Any implementation of v2 scoring requires a separate phase, implementation gate satisfaction (see P1 resolution doc), and sign-off before changing ranks or totals.

## 10. Next step (not started)

**Phase 10** — implementation planning and/or shadow-mode engineering only after explicit approval. Do not merge v2 into `total_score` or ranking without separate sign-off.

---

*References: [PHASE_9_PLANNING.md](PHASE_9_PLANNING.md) · [EVIDENCE_SCORING_V2_P1_RESOLUTION.md](../design/EVIDENCE_SCORING_V2_P1_RESOLUTION.md) · [PHASE_8_OPTION_B_SIGNOFF.md](PHASE_8_OPTION_B_SIGNOFF.md)*
