# Functional app — definition of done

Three finish lines. Do not confuse them.

---

## A. Internal Local MVP

**What it is:** A working internal R&D dashboard that runs the research pipeline end-to-end on a developer machine, with honest mock/heuristic labelling. Suitable for exploring workflows and UI — **not** for ingredient or claim decisions.

### Must-have features

- Run Phase 1 (`POST /api/runs`) and Phase 2 (`POST /api/runs/phase2`) pipelines to completion
- View ranked ingredients, formulas, dossiers, report, and scientific evidence in the Next.js dashboard
- Seed data and product brief loaded from `docs/`
- `canonical_v1` scoring and ranking with stable `/ranked` API shape
- Mock/demo labels visible in UI and artefacts
- Backend + frontend tests pass locally
- CI workflows present for backend and frontend
- Documentation states mock/heuristic nature and deferred agents

### Not required

- Real LLM
- Real retrieval as default (`RETRIEVAL_MODE=mock` is acceptable)
- Consumer Insight or Pilot agents in active pipeline
- Production deployment
- OAuth/JWT
- Customer-facing export approval
- Evidence-based ranking changes

### Required tests

```bash
cd backend && alembic upgrade head && pytest -v
cd frontend && npm run build && npm run lint && npm run typecheck && npm test
```

REG-V2 golden batches should pass (canonical_v1 invariants).

### Required docs

- [PRODUCT_COMPLETION_ROADMAP.md](PRODUCT_COMPLETION_ROADMAP.md)
- [ORIGINAL_PLAN_TRACEABILITY_MATRIX.md](ORIGINAL_PLAN_TRACEABILITY_MATRIX.md)
- [PHASE_18_MVP_FREEZE.md](../build/PHASE_18_MVP_FREEZE.md) + sign-off if audit passes

### Exit criteria

- All Internal Local MVP must-haves work without manual code changes
- README and product docs do not overclaim clinical, regulatory, or market validity
- Phase 18 audit checklist passes

### Not allowed to claim

- “Clinically proven” or regulatory approval from app output
- Rankings reflect real-world evidence strength (they use heuristic `canonical_v1` + mock agents)
- Consumer demand is validated (Consumer Insight deferred)
- Pilot learnings are incorporated (Pilot deferred)
- Safe for public or customer use without auth and compliance review

---

## B. Internal Evidence MVP

**What it is:** Same as Internal Local MVP, plus **real retrieved evidence** visible and usable for internal screening — still **without** changing `total_score`, ranking, or customer-facing claims.

### Must-have features (in addition to A)

- Controlled real retrieval (PubMed / ClinicalTrials.gov) available as a **documented, opt-in or default-internal** mode
- Scientific Evidence Agent output shows real sources with quality/limitation flags
- UI clearly distinguishes mock vs live sources
- Mock fallback when retrieval fails or is disabled
- Export guards available when enabled (not required default-on)
- Internal auth available for shared staging (`REQUIRE_AUTH` when not local)

### Not required

- LLM-generated dossiers/reports from real evidence
- Wiring retrieval or v2 into `total_score` / ranking
- Consumer scraping or pilot loop
- Production deployment

### Required tests

- All A tests
- Live retrieval integration tests (opt-in marker) where applicable
- AUTH-REG + REG-V2 still pass; ranking golden unchanged

### Exit criteria

- Internal users can run a Phase 2 run and inspect **real** bibliographic/registry metadata for ingredients
- Documentation states retrieval does not change ranking
- No customer-facing claim generation from shadow v2

### Not allowed to claim

- Evidence MVP scores justify product claims or formula launch
- `evidence_score_v2` preview substantiates marketing (shadow-only unless explicitly approved later)

---

## C. Production Product

**What it is:** Deployed, authenticated, monitored system with compliance workflow — only after Internal Evidence MVP and explicit legal/regulatory sign-off.

### Must-have features (in addition to B)

- Staging/production deployment with secrets management
- User identity (JWT/OAuth or enterprise IdP) — not shared tokens only
- Network and CORS restrictions
- Compliance review workflow for exports/claims
- Monitoring, alerting, audit trails for artefact access
- Documented release and rollback process
- Human-in-the-loop approval before customer-facing materials

### Not required (unless business demands)

- `canonical_v2` or v2-in-ranking
- Vector DB
- Automated therapeutic claim generation
- Consumer web scraping

### Exit criteria

- Security review checklist satisfied
- DEPLOYMENT_BLOCKERS cleared
- No public route without auth
- Regulatory owner signs off on claim workflow

### Not allowed to claim

- Automated regulatory approval
- FSANZ/TGA compliance from software alone

---

## Summary table

| Criterion | Internal Local MVP | Internal Evidence MVP | Production Product |
|-----------|:------------------:|:---------------------:|:------------------:|
| End-to-end pipeline | Yes | Yes | Yes |
| Dashboard | Yes | Yes | Yes |
| Mock-labelled | Required | Required where mock | N/A |
| Real retrieval default path | No | Yes (controlled) | Yes |
| Real LLM | No | Optional internal | As approved |
| Ranking changes from evidence | No | No | Only if explicitly approved |
| Public deployment | No | Internal staging only | Yes |
| OAuth/JWT | No | Optional | Yes |
