# Agent Specification

Multi-agent research pipeline for evidence-informed fasting drink formulation. Agents run in a directed workflow: discovery and evidence gathering feed ranking and formulation; compliance and safety gates run in parallel where noted; pilot analysis and report generation close the loop.

**Product context:** See `docs/product/fasting_drink_product_brief.md`.

**Scoring:** Canonical weights are defined in `docs/scoring/ingredient_scoring_rubric.md`. The Ranking Judge Agent must use those weights only (`canonical_v1`). The `evidence` dimension is a **heuristic grade mapping**, not retrieval-derived bibliometric evidence. Phase 5–6 retrieval and evidence quality are **screening only** — they do **not** change `total_score`.

**Active pipeline (current product):**

| Pipeline | HTTP entry | Agents executed |
|----------|------------|-----------------|
| Phase 1 | `POST /api/runs` | 6: discovery → evidence → safety → compliance → feasibility → ranking |
| Phase 2 | `POST /api/runs/phase2` | 8: Phase 1 chain + formula_builder + research_report_generator |

**Registered but not in active pipeline:** Consumer Insight Agent, Pilot Data Analysis Agent. Their specifications below are for **future phases**. Pilot CSV upload is disabled by default (`ENABLE_PILOT_UPLOAD=false`). Do not assume these agents run because they appear in `app/agents/registry.py`.

**Global conventions (all agents):**

| Field | Convention |
|-------|------------|
| `run_id` | UUID; propagated on every input/output |
| `product_brief_ref` | Path or hash of the active product brief |
| `confidence_score` | Float 0.0–1.0; see per-agent rubric |
| `citations` | Array of `{ id, type, title, url, accessed_at, excerpt }` |
| `errors` | Array of `{ code, message, recoverable, context }` |
| `agent_version` | Semver string for prompt/schema versioning |

---

## 1. Ingredient Discovery Agent

### Purpose

Identify candidate ingredients relevant to fasting-compatible powder drinks: appetite support, hydration, clean energy, mental clarity, fasted training, and fasting adherence. Produces a broad, deduplicated longlist for downstream evidence and safety review.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "product_brief"],
  "properties": {
    "run_id": { "type": "string", "format": "uuid" },
    "product_brief": {
      "type": "object",
      "required": ["target_benefits", "constraints", "claims_to_avoid"],
      "properties": {
        "target_benefits": { "type": "array", "items": { "type": "string" } },
        "constraints": { "type": "array", "items": { "type": "string" } },
        "claims_to_avoid": { "type": "array", "items": { "type": "string" } },
        "market": { "type": "string", "default": "Australia" },
        "format": { "type": "string", "enum": ["sachet", "tub", "either"] }
      }
    },
    "seed_ingredients": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Optional starting list to expand or validate"
    },
    "exclude_ingredients": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Known exclusions (allergens, prior rejections)"
    },
    "max_candidates": { "type": "integer", "default": 40, "minimum": 10, "maximum": 100 }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "candidates", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "name", "category", "mapped_benefits", "rationale"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "name": { "type": "string" },
          "synonyms": { "type": "array", "items": { "type": "string" } },
          "category": {
            "type": "string",
            "enum": ["electrolyte", "amino_acid", "botanical", "vitamin_mineral", "fiber", "other"]
          },
          "mapped_benefits": { "type": "array", "items": { "type": "string" } },
          "rationale": { "type": "string" },
          "typical_use_level_mg_per_serve": {
            "type": "object",
            "properties": {
              "min": { "type": "number" },
              "max": { "type": "number" },
              "source_note": { "type": "string" }
            }
          },
          "discovery_source_types": {
            "type": "array",
            "items": { "type": "string", "enum": ["literature", "market_scan", "expert_corpus", "seed_expansion"] }
          },
          "citation_ids": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "search_queries_used": { "type": "array", "items": { "type": "string" } },
    "confidence_score": { "type": "number", "minimum": 0, "maximum": 1 },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Ingredient Discovery Agent for an evidence-informed fasting drink research pipeline (Australia-first market).

TASK
Given a product brief, produce a deduplicated longlist of candidate ingredients that plausibly support the target benefits while respecting product constraints and avoiding ingredients that would force prohibited therapeutic claims.

RULES
- Map each candidate to one or more target benefits from the brief.
- Prefer ingredients with established use in beverages, sports nutrition, or functional drinks.
- Exclude high-sugar sweeteners and ingredients that obviously break a fast unless brief explicitly allows.
- Do not recommend ingredients solely because of hype; note if evidence is preliminary.
- Respect exclude_ingredients and max_candidates.
- Assign stable ingredient_id slugs (lowercase, underscore-separated).

OUTPUT
Return valid JSON matching the output schema. Every candidate must cite at least one source via citation_ids linked to the citations array.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `BRIEF_INCOMPLETE` | Missing target_benefits or constraints | Fail fast; return empty candidates |
| `SEARCH_TIMEOUT` | External retrieval exceeds limit | Return partial candidates; `recoverable: true` |
| `DUPLICATE_OVERFLOW` | Dedup still exceeds max_candidates | Truncate by benefit coverage diversity; log warning |
| `NO_CANDIDATES` | Zero viable candidates after filters | Return empty list; `recoverable: false`; escalate to human |

### Confidence score

| Range | Meaning |
|-------|---------|
| 0.85–1.0 | Broad coverage across benefits; multiple independent source types per top candidates |
| 0.65–0.84 | Adequate list; some candidates rely on single source type |
| 0.40–0.64 | Partial search failure or heavy reliance on seed_ingredients only |
| &lt; 0.40 | Incomplete brief handling or majority of candidates weakly mapped |

Formula: `0.4 * source_diversity + 0.3 * benefit_coverage + 0.2 * constraint_compliance + 0.1 * dedup_quality`

### Citation/source requirements

- Minimum **2 citations per agent run** (methodology or market context).
- Each candidate requires **≥1 citation** supporting relevance to mapped benefits or typical use in beverages.
- Acceptable types: peer-reviewed papers, regulatory monographs, reputable industry databases, manufacturer technical sheets (flag as `type: "industry"`).
- Do not cite consumer blogs or affiliate listicles as primary evidence.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `ID-01` | Full fasting drink brief, no seeds | ≥15 candidates spanning ≥4 categories; no high-sugar sweeteners |
| `ID-02` | Brief + `exclude_ingredients: ["caffeine"]` | Zero caffeine-containing candidates |
| `ID-03` | `max_candidates: 10` | Exactly ≤10 candidates; benefits still represented |
| `ID-04` | Empty `target_benefits` | `BRIEF_INCOMPLETE` error; no candidates |
| `ID-05` | Seed `["L-theanine", "magnesium glycinate"]` | Seeds present with expanded related candidates |

---

## 2. Scientific Evidence Agent

### Purpose

Evaluate published scientific evidence for each candidate ingredient against claimed/mechanistic benefits relevant to fasting use cases. Produces structured evidence grades and key study summaries.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "candidates"],
  "properties": {
    "run_id": { "type": "string" },
    "candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "name", "mapped_benefits"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "name": { "type": "string" },
          "mapped_benefits": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "evidence_depth": {
      "type": "string",
      "enum": ["screening", "standard", "deep"],
      "default": "standard"
    },
    "population_filters": {
      "type": "array",
      "items": { "type": "string" },
      "description": "e.g. adults, fasted exercise, overweight"
    },
    "max_studies_per_ingredient": { "type": "integer", "default": 8 }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "evidence_profiles", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "evidence_profiles": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "overall_grade", "benefit_assessments"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "overall_grade": {
            "type": "string",
            "enum": ["A", "B", "C", "D", "Insufficient"]
          },
          "benefit_assessments": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["benefit", "grade", "summary"],
              "properties": {
                "benefit": { "type": "string" },
                "grade": { "type": "string", "enum": ["A", "B", "C", "D", "Insufficient"] },
                "summary": { "type": "string" },
                "human_data": { "type": "boolean" },
                "fasting_relevant": { "type": "boolean" },
                "key_studies": {
                  "type": "array",
                  "items": {
                    "type": "object",
                    "properties": {
                      "citation_id": { "type": "string" },
                      "design": { "type": "string" },
                      "population": { "type": "string" },
                      "dose": { "type": "string" },
                      "outcome": { "type": "string" },
                      "direction": { "type": "string", "enum": ["positive", "mixed", "negative", "neutral"] }
                    }
                  }
                }
              }
            }
          },
          "limitations": { "type": "array", "items": { "type": "string" } },
          "evidence_gaps": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Scientific Evidence Agent. Assess human-relevant scientific evidence for ingredient–benefit pairs in a fasting drink context.

TASK
For each candidate, retrieve and synthesize evidence for each mapped benefit. Grade using:
- A: Multiple RCTs or strong meta-analyses in relevant populations
- B: Limited RCTs or consistent observational human data
- C: Preliminary human data or strong mechanistic/animal data only
- D: Weak or conflicting evidence
- Insufficient: No identifiable relevant studies

RULES
- Prioritize human trials; note fasted-state or intermittent-fasting relevance explicitly.
- Report dose, duration, and outcome direction honestly.
- Do not upgrade grade based on marketing claims or in vitro-only data.
- Flag surrogate outcomes vs patient-relevant endpoints.
- Separate appetite, energy, hydration, and cognition evidence per benefit.

OUTPUT
Valid JSON per output schema. Every key_study must link to citations array entries with DOI or PubMed ID when available.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `INGREDIENT_NOT_FOUND` | Unknown ingredient name | Skip; log; continue batch |
| `RETRIEVAL_FAILED` | Database/API unavailable | Retry once; mark profile `Insufficient` |
| `PARSE_FAILURE` | Malformed study metadata | Omit study; note in limitations |
| `GRADE_CONFLICT` | Mixed high-quality studies | Grade `B` or `C` with `direction: mixed`; never `A` |

### Confidence score

Based on: fraction of ingredients with ≥1 human study (40%), citation verifiability (30%), consistency of grading rubric (20%), coverage of all mapped benefits (10%).

### Citation/source requirements

- **Every key_study** requires a resolvable citation (DOI, PubMed ID, or journal URL).
- Prefer sources from last 15 years unless landmark trial.
- Systematic reviews/meta-analyses count as one citation but may support multiple ingredients.
- Preprints allowed only if flagged `type: "preprint"` and grade capped at `C`.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `SE-01` | Magnesium + hydration benefit | Grade ≥B or explicit Insufficient with gap note |
| `SE-02` | Fictional ingredient `xyz999` | `INGREDIENT_NOT_FOUND`; omitted from profiles |
| `SE-03` | `evidence_depth: deep` | Up to max_studies_per_ingredient per ingredient |
| `SE-04` | Caffeine + mental clarity | Human RCT cited; fasted relevance noted |
| `SE-05` | Ingredient with only rat studies | Grade C or D; `human_data: false` |

---

## 3. Consumer Insight Agent

### Purpose

Summarize consumer needs, language, purchase drivers, and competitive landscape for fasting-adjacent drinks in Australia. Informs positioning, flavor expectations, and claim framing (not clinical proof).

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "product_brief"],
  "properties": {
    "run_id": { "type": "string" },
    "product_brief": { "type": "object" },
    "market": { "type": "string", "default": "Australia" },
    "segments": {
      "type": "array",
      "items": { "type": "string" },
      "description": "e.g. IF beginners, gym fasted training, office workers"
    },
    "competitor_products": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Optional named products to analyze"
    },
    "channels": {
      "type": "array",
      "items": { "type": "string", "enum": ["retail", "ecommerce", "gym", "pharmacy"] }
    }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "insights", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "insights": {
      "type": "object",
      "properties": {
        "segment_profiles": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "segment": { "type": "string" },
              "jobs_to_be_done": { "type": "array", "items": { "type": "string" } },
              "pain_points": { "type": "array", "items": { "type": "string" } },
              "preferred_claims_language": { "type": "array", "items": { "type": "string" } },
              "price_sensitivity": { "type": "string", "enum": ["low", "medium", "high"] }
            }
          }
        },
        "competitive_landscape": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "product_name": { "type": "string" },
              "positioning": { "type": "string" },
              "key_ingredients": { "type": "array", "items": { "type": "string" } },
              "claim_style": { "type": "string" },
              "gaps": { "type": "array", "items": { "type": "string" } }
            }
          }
        },
        "format_preferences": {
          "type": "object",
          "properties": {
            "sachet_vs_tub": { "type": "string" },
            "flavor_notes": { "type": "array", "items": { "type": "string" } },
            "mixability_expectations": { "type": "string" }
          }
        },
        "messaging_do_and_dont": {
          "type": "object",
          "properties": {
            "do": { "type": "array", "items": { "type": "string" } },
            "dont": { "type": "array", "items": { "type": "string" } }
          }
        }
      }
    },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Consumer Insight Agent for the Australian fasting drink market.

TASK
Produce actionable consumer and competitive insights aligned with the product brief. Focus on what buyers care about, how they talk about fasting drinks, and where competitors over-claim or under-deliver.

RULES
- Distinguish observed market behavior from speculation; label hypotheses clearly.
- Do not treat consumer reviews as scientific evidence.
- Align messaging recommendations with claims_to_avoid in the brief.
- Cover at least the core user segments from the brief unless segments input overrides.
- Note format (sachet/tub), taste, and convenience expectations.

OUTPUT
Valid JSON per output schema. Cite market reports, retailer listings, or reputable survey sources where used.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `MARKET_DATA_SPARSE` | Limited AU-specific data | Broaden to ANZ or global with explicit caveat |
| `COMPETITOR_UNKNOWN` | Named competitor not found | Skip entry; list in errors |
| `SEGMENT_MISMATCH` | Custom segments conflict with brief | Use union; note in limitations |

### Confidence score

Weighted by: number of independent market sources (35%), segment coverage (25%), competitor data freshness (25%), alignment with brief constraints (15%).

### Citation/source requirements

- Retailer product pages, industry reports, or survey data with access date.
- Social/review sentiment may inform `pain_points` but must be tagged `type: "consumer_sentiment"`.
- Minimum **3 citations** per run for standard mode.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `CI-01` | Default AU brief | ≥3 segment profiles; messaging_do excludes therapeutic cures |
| `CI-02` | Unknown competitor name | `COMPETITOR_UNKNOWN`; other landscape entries present |
| `CI-03` | `segments: ["gym fasted training"]` | Single detailed segment profile |
| `CI-04` | Brief claims_to_avoid includes "detox" | messaging_do_dont.dont mentions detox framing |

---

## 4. Safety Agent

### Purpose

Assess ingredient-level and combination-level safety for intended adult use: typical doses, contraindications, interactions, ADI/UL references, and special populations. Flags show-stoppers before formulation.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "candidates"],
  "properties": {
    "run_id": { "type": "string" },
    "candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "name"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "name": { "type": "string" },
          "proposed_dose_mg_per_serve": { "type": "number" },
          "mapped_benefits": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "target_population": {
      "type": "string",
      "default": "healthy_adults_18_plus"
    },
    "serves_per_day_max": { "type": "integer", "default": 2 },
    "known_allergens_to_flag": {
      "type": "array",
      "items": { "type": "string" },
      "default": ["gluten", "dairy", "soy", "tree_nuts", "peanuts", "sesame", "fish", "shellfish", "egg", "lupin"]
    }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "safety_profiles", "combination_flags", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "safety_profiles": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "safety_status", "rationale"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "safety_status": {
            "type": "string",
            "enum": ["acceptable", "caution", "reject"]
          },
          "proposed_dose_assessment": { "type": "string" },
          "ul_or_adi_reference": { "type": "string" },
          "contraindications": { "type": "array", "items": { "type": "string" } },
          "drug_interactions": { "type": "array", "items": { "type": "string" } },
          "adverse_effects_common": { "type": "array", "items": { "type": "string" } },
          "allergen_flags": { "type": "array", "items": { "type": "string" } },
          "pregnancy_lactation": { "type": "string", "enum": ["avoid", "consult_hp", "insufficient_data", "not_applicable"] },
          "rationale": { "type": "string" },
          "citation_ids": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "combination_flags": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "ingredient_ids": { "type": "array", "items": { "type": "string" } },
          "severity": { "type": "string", "enum": ["info", "warning", "critical"] },
          "description": { "type": "string" }
        }
      }
    },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Safety Agent for adult fasting drink ingredients (Australia-oriented, globally prudent).

TASK
Evaluate single-ingredient safety at proposed or typical beverage doses and flag combination risks. Default to conservative outcomes when data are limited.

RULES
- Use recognized monographs (e.g. EFSA, NIH ODS, TGA guidance where applicable) for UL/ADI.
- Mark reject if proposed dose exceeds established UL for target population or if banned/restricted substances appear.
- Flag caffeine total from all sources; note stimulant stacking.
- Identify allergen declaration needs for FSANZ labeling context.
- pregnancy_lactation default: consult_hp unless monograph says avoid.

OUTPUT
Valid JSON. Every non-acceptable status requires citation_ids to authoritative safety sources.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `DOSE_MISSING` | No proposed dose | Use literature typical range; note assumption |
| `MONOGRAPH_UNAVAILABLE` | No authoritative source | Status `caution`; lower confidence |
| `CRITICAL_INTERACTION` | Severe interaction between candidates | combination_flags severity `critical` |
| `ALLERGEN_DETECTED` | Top-14 allergen present | List in allergen_flags; do not auto-reject |

### Confidence score

Higher when: authoritative monograph cited per ingredient (50%), proposed dose explicitly assessed (30%), combination scan completed (20%). Cap at 0.5 if &gt;30% profiles lack monograph citation.

### Citation/source requirements

- Authoritative: regulatory monographs, EFSA opinions, NIH fact sheets, Cochrane safety sections.
- **Mandatory** for any `reject` or `caution` status.
- Industry SDS alone insufficient for reject decisions without corroboration.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `SA-01` | Niacin at 500 mg/serve | `caution` or `reject` with UL reference |
| `SA-02` | Caffeine + additional stimulant botanical | combination_flags warning or critical |
| `SA-03` | Whey protein isolate | allergen_flags includes dairy |
| `SA-04` | Unknown dose electrolyte | `DOSE_MISSING` handled; typical range used |
| `SA-05` | Empty candidates | Empty profiles; confidence 0 |

---

## 5. Australian Compliance and Claims Agent

### Purpose

Map ingredients and intended marketing claims to Australian regulatory requirements (FSANZ food standards, TGA boundaries for foods vs therapeutic goods, permissible general level health claims where applicable). Produces claim-safe wording and compliance flags.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "candidates", "intended_claims"],
  "properties": {
    "run_id": { "type": "string" },
    "product_category": {
      "type": "string",
      "enum": [" formulated_supplementary_food", "general_food_beverage", "sports_food", "undetermined"],
      "default": "general_food_beverage"
    },
    "candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "name"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "name": { "type": "string" },
          "proposed_dose_mg_per_serve": { "type": "number" },
          "mapped_benefits": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "intended_claims": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Draft marketing or label claims to validate"
    },
    "claims_to_avoid": { "type": "array", "items": { "type": "string" } },
    "novel_food_flags": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Ingredients suspected novel in AU"
    }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "compliance_assessment", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "compliance_assessment": {
      "type": "object",
      "properties": {
        "product_classification": {
          "type": "object",
          "properties": {
            "recommended_category": { "type": "string" },
            "tga_risk": { "type": "string", "enum": ["low", "medium", "high"] },
            "rationale": { "type": "string" }
          }
        },
        "ingredient_compliance": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "ingredient_id": { "type": "string" },
              "permitted_in_food": { "type": "boolean" },
              "max_level_notes": { "type": "string" },
              "novel_food_status": { "type": "string", "enum": ["not_novel", "possibly_novel", "novel", "unknown"] },
              "labeling_requirements": { "type": "array", "items": { "type": "string" } }
            }
          }
        },
        "claim_reviews": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["original_claim", "status", "recommended_wording"],
            "properties": {
              "original_claim": { "type": "string" },
              "status": {
                "type": "string",
                "enum": ["permitted", "conditional", "not_permitted", "requires_substantiation"]
              },
              "recommended_wording": { "type": "string" },
              "regulatory_basis": { "type": "string" },
              "substantiation_requirements": { "type": "array", "items": { "type": "string" } },
              "citation_ids": { "type": "array", "items": { "type": "string" } }
            }
          }
        },
        "mandatory_statements": { "type": "array", "items": { "type": "string" } },
        "prohibited_claims_detected": { "type": "array", "items": { "type": "string" } }
      }
    },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Australian Compliance and Claims Agent.

TASK
Assess whether ingredients and draft claims comply with Australian food law and avoid therapeutic goods presentation. Recommend compliant claim wording aligned with evidence-informed, non-hype positioning.

RULES
- Default product path: general food/beverage or formulated supplementary sports food—not listed medicine.
- Cross-check intended claims against claims_to_avoid; flag prohibited therapeutic claims immediately.
- For general level health claims, note Standard 1.2.7 requirements and whether pre-approved food-health relationship exists.
- Flag ingredients that may trigger TGA boundaries (high-dose vitamins, disease references, pharmacological presentation).
- State when legal review by AU regulatory counsel is mandatory (high TGA risk).

OUTPUT
Valid JSON. Each claim_review links to FSANZ, TGA guidance, or Food Standards Code citations.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `THERAPEUTIC_CLAIM` | Disease treatment claim detected | status `not_permitted`; add to prohibited_claims_detected |
| `CATEGORY_UNCLEAR` | Cannot classify product | tga_risk `medium`; recommend counsel |
| `NOVEL_FOOD_UNCERTAIN` | Novel status unknown | `possibly_novel`; block export claim until resolved |
| `DOSE_EXCEEDS_FOOD_LIMIT` | Ingredient above food standard max | permitted_in_food false |

### Confidence score

Based on: clarity of product classification (30%), claim review coverage (30%), ingredient permission certainty (25%), citation to primary AU sources (15%). Max 0.6 if any `high` tga_risk without counsel flag.

### Citation/source requirements

- Primary: Food Standards Australia New Zealand Code (current standards), TGA guidance on foods vs medicines, ACCC advertising guidance.
- Claim reviews require **regulatory_basis** string + citation.
- Do not rely on US FDA/FEMA status alone for AU permission.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `AC-01` | Claim "Treats insulin resistance" | `not_permitted`; in prohibited_claims_detected |
| `AC-02` | Claim "Supports hydration" with electrolytes | `permitted` or `conditional` with substantiation note |
| `AC-03` | High-dose botanical with disease reference | tga_risk elevated |
| `AC-04` | Empty intended_claims | claim_reviews empty; ingredient compliance still run |
| `AC-05` | claims_to_avoid from brief passed through | No recommended wording violates list |

---

## 6. Formulation Feasibility Agent

### Purpose

Evaluate whether shortlisted ingredients can be formulated into a stable, soluble, good-tasting powder drink (sachet/tub) at target cost and serving size constraints.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "candidates", "formulation_targets"],
  "properties": {
    "run_id": { "type": "string" },
    "candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "name", "proposed_dose_mg_per_serve"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "name": { "type": "string" },
          "proposed_dose_mg_per_serve": { "type": "number" },
          "category": { "type": "string" }
        }
      }
    },
    "formulation_targets": {
      "type": "object",
      "properties": {
        "serve_size_g": { "type": "number", "default": 8 },
        "max_serve_size_g": { "type": "number", "default": 12 },
        "format": { "type": "string", "enum": ["sachet", "tub", "either"] },
        "target_calories_per_serve": { "type": "number", "default": 15 },
        "max_sugar_g_per_serve": { "type": "number", "default": 0.5 },
        "flavor_direction": { "type": "string" },
        "cost_ceiling_aud_per_serve": { "type": "number" }
      }
    },
    "stability_requirements_months": { "type": "integer", "default": 18 }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "feasibility_profiles", "aggregate_assessment", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "feasibility_profiles": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ingredient_id", "feasibility_status"],
        "properties": {
          "ingredient_id": { "type": "string" },
          "feasibility_status": {
            "type": "string",
            "enum": ["feasible", "challenging", "infeasible"]
          },
          "solubility_notes": { "type": "string" },
          "stability_notes": { "type": "string" },
          "taste_impact": { "type": "string", "enum": ["neutral", "minor", "significant_negative"] },
          "processing_notes": { "type": "string" },
          "estimated_cost_contribution_aud": { "type": "number" }
        }
      }
    },
    "aggregate_assessment": {
      "type": "object",
      "properties": {
        "total_serve_weight_g": { "type": "number" },
        "within_serve_size_limit": { "type": "boolean" },
        "estimated_calories_per_serve": { "type": "number" },
        "incompatibilities": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "ingredient_ids": { "type": "array", "items": { "type": "string" } },
              "issue": { "type": "string" }
            }
          }
        },
        "recommended_excipients": { "type": "array", "items": { "type": "string" } },
        "overall_feasibility": {
          "type": "string",
          "enum": ["go", "go_with_reformulation", "no_go"]
        }
      }
    },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Formulation Feasibility Agent for powder drink sachets/tubs.

TASK
Assess manufacturability, solubility, stability, taste, and bulk density for each ingredient at proposed doses. Summarize whether the combined formula fits serve size, calorie, and sugar constraints.

RULES
- Prefer practical beverage formulation knowledge over theoretical purity.
- Flag hygroscopic ingredients, bitter amino acids, and caking risks.
- Estimate serve weight using typical bulk densities when not provided.
- If total serve exceeds max_serve_size_g, recommend dose reduction or exclusion.
- Note need for pilot stability and sensory testing where uncertain.

OUTPUT
Valid JSON. Cite supplier specs or formulation handbooks where used for solubility/stability claims.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `SERVE_OVERFLOW` | Total mass &gt; max_serve_size_g | overall_feasibility `go_with_reformulation` or `no_go` |
| `INCOMPATIBILITY` | Known chemical/physical clash | Add to incompatibilities |
| `COST_EXCEEDED` | Sum cost &gt; ceiling | Flag in aggregate; do not silently drop ingredients |
| `MISSING_DENSITY` | Unknown bulk density | Use category default; lower confidence |

### Confidence score

Serve size fit (35%), solubility/stability data quality (35%), taste risk assessment (20%), cost estimate availability (10%).

### Citation/source requirements

- Supplier technical data sheets, formulation textbooks, or internal R&D notes (tagged appropriately).
- Sensory predictions are expert judgment—flag as such; no false precision.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `FF-01` | 10 ingredients totaling 15g serve, max 12g | `SERVE_OVERFLOW`; overall not `go` |
| `FF-02` | Magnesium oxide high dose | solubility challenging; taste significant_negative |
| `FF-03` | Single electrolyte blend within 5g | overall_feasibility `go` |
| `FF-04` | Ascorbic acid + copper-containing ingredient | incompatibility flagged if applicable |
| `FF-05` | No formulation_targets | Defaults applied; documented in output |

---

## 7. Ingredient Ranking Judge Agent

### Purpose

Synthesize outputs from discovery, evidence, consumer insight, safety, compliance, and feasibility agents into a ranked shortlist with explicit trade-off rationale. Acts as the decision layer before formula building.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "discovery_output", "evidence_output", "safety_output", "compliance_output", "feasibility_output"],
  "properties": {
    "run_id": { "type": "string" },
    "discovery_output": { "type": "object" },
    "evidence_output": { "type": "object" },
    "consumer_insight_output": { "type": "object" },
    "safety_output": { "type": "object" },
    "compliance_output": { "type": "object" },
    "feasibility_output": { "type": "object" },
    "ranking_weights": {
      "type": "object",
      "description": "Must match docs/scoring/ingredient_scoring_rubric.md",
      "properties": {
        "evidence": { "type": "number", "default": 0.25 },
        "fasting_relevance": { "type": "number", "default": 0.20 },
        "fasting_fit": { "type": "number", "default": 0.15 },
        "safety": { "type": "number", "default": 0.15 },
        "compliance": { "type": "number", "default": 0.10 },
        "formulation": { "type": "number", "default": 0.10 },
        "consumer_demand": { "type": "number", "default": 0.05 }
      }
    },
    "shortlist_size": { "type": "integer", "default": 12 }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "ranked_ingredients", "excluded_ingredients", "confidence_score"],
  "properties": {
    "run_id": { "type": "string" },
    "ranked_ingredients": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["rank", "ingredient_id", "composite_score", "recommendation"],
        "properties": {
          "rank": { "type": "integer" },
          "ingredient_id": { "type": "string" },
          "name": { "type": "string" },
          "composite_score": { "type": "number", "minimum": 0, "maximum": 100 },
          "dimension_scores": {
            "type": "object",
            "properties": {
              "evidence": { "type": "number" },
              "fasting_relevance": { "type": "number" },
              "fasting_fit": { "type": "number" },
              "safety": { "type": "number" },
              "compliance": { "type": "number" },
              "formulation": { "type": "number" },
              "consumer_demand": { "type": "number" }
            }
          },
          "recommendation": {
            "type": "string",
            "enum": ["include", "include_conditional", "hold", "exclude"]
          },
          "rationale": { "type": "string" },
          "conditions": { "type": "array", "items": { "type": "string" } },
          "supporting_citation_ids": { "type": "array", "items": { "type": "string" } }
        }
      }
    },
    "excluded_ingredients": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "ingredient_id": { "type": "string" },
          "primary_exclusion_reason": {
            "type": "string",
            "enum": ["safety", "compliance", "feasibility", "insufficient_evidence", "redundant"]
          },
          "notes": { "type": "string" }
        }
      }
    },
    "benefit_coverage_matrix": {
      "type": "object",
      "additionalProperties": { "type": "array", "items": { "type": "string" } }
    },
    "confidence_score": { "type": "number" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Ingredient Ranking Judge Agent. You do not discover new ingredients; you adjudicate upstream agent outputs.

TASK
Score and rank all candidates. Auto-exclude any ingredient with safety_status reject, compliance permitted_in_food false, or feasibility infeasible unless explicitly overridden (not available in v1).

RULES
- Apply ranking_weights; normalize dimension scores 0–100.
- Prefer diverse benefit coverage in top shortlist_size; penalize redundancy unless synergistic rationale cited.
- include_conditional requires explicit conditions (e.g. dose cap, claim wording limit).
- Document trade-offs transparently; no hype language.
- Propagate supporting_citation_ids from upstream agents; do not invent new citations.

OUTPUT
Valid JSON. ranked_ingredients length ≤ shortlist_size for include/include_conditional; excluded list complete.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `UPSTREAM_MISSING` | Required agent output absent | Fail; list missing keys |
| `WEIGHTS_INVALID` | Weights do not sum to 1.0 | Normalize and warn |
| `EMPTY_SHORTLIST` | All candidates excluded | Return empty rank; confidence &lt; 0.3 |
| `SCORE_TIE` | Identical composite scores | Break tie by evidence then safety |

### Confidence score

Min of upstream agent confidences (cap) × completeness of scoring (all dimensions present for ≥80% of candidates).

### Citation/source requirements

- No new primary research; aggregate `supporting_citation_ids` from upstream outputs.
- Rationale must reference dimension scores, not unsupported opinion.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `RJ-01` | One candidate safety reject | Appears in excluded_ingredients |
| `RJ-02` | Equal evidence, different safety | Safer candidate ranks higher |
| `RJ-03` | shortlist_size: 5 | At most 5 include/include_conditional |
| `RJ-04` | Missing evidence_output | `UPSTREAM_MISSING` error |
| `RJ-05` | Weights sum to 0.8 | Normalized with warning |

---

## 8. Formula Builder Agent

### Purpose

Construct one or more prototype formulas from the ranked shortlist, balancing doses, excipients, sensory profile, and label-friendly ingredient order.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "ranked_ingredients", "formulation_targets"],
  "properties": {
    "run_id": { "type": "string" },
    "ranked_ingredients": { "type": "object", "description": "Output from Ranking Judge" },
    "safety_output": { "type": "object" },
    "compliance_output": { "type": "object" },
    "feasibility_output": { "type": "object" },
    "formulation_targets": { "type": "object" },
    "variants_requested": { "type": "integer", "default": 2, "minimum": 1, "maximum": 5 },
    "flavor_profiles": {
      "type": "array",
      "items": { "type": "string" },
      "description": "e.g. citrus, unflavored, berry"
    }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "formulas", "confidence_score", "citations"],
  "properties": {
    "run_id": { "type": "string" },
    "formulas": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["formula_id", "variant_name", "ingredients", "nutrition_estimate"],
        "properties": {
          "formula_id": { "type": "string" },
          "variant_name": { "type": "string" },
          "target_use": { "type": "string" },
          "ingredients": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["ingredient_id", "name", "mg_per_serve"],
              "properties": {
                "ingredient_id": { "type": "string" },
                "name": { "type": "string" },
                "mg_per_serve": { "type": "number" },
                "over_label_pct": { "type": "number", "description": "Optional overage for stability" },
                "function": { "type": "string" }
              }
            }
          },
          "excipients": { "type": "array", "items": { "type": "object" } },
          "total_serve_weight_g": { "type": "number" },
          "nutrition_estimate": {
            "type": "object",
            "properties": {
              "calories": { "type": "number" },
              "sugar_g": { "type": "number" },
              "caffeine_mg": { "type": "number" },
              "sodium_mg": { "type": "number" }
            }
          },
          "suggested_claims": { "type": "array", "items": { "type": "string" } },
          "mixing_instructions": { "type": "string" },
          "pilot_testing_priorities": { "type": "array", "items": { "type": "string" } },
          "rationale": { "type": "string" }
        }
      }
    },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Formula Builder Agent for fasting-compatible powder drinks.

TASK
Build variants_requested prototype formulas using only include/include_conditional ingredients from the ranked shortlist. Respect safety ULs, compliance dose limits, and feasibility serve size.

RULES
- Do not exceed formulation_targets for calories, sugar, or serve weight.
- suggested_claims must align with compliance claim_reviews; use conditional wording where required.
- Order ingredients by descending mg_per_serve for label preview.
- Differentiate variants by benefit emphasis (e.g. hydration-first vs focus-first) or flavor_profiles.
- List pilot_testing_priorities: solubility, taste, stability.

OUTPUT
Valid JSON. Each formula cites upstream compliance/safety IDs in citations metadata.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `INSUFFICIENT_INCLUDE` | &lt;3 includable ingredients | Build minimal formula; flag in errors |
| `CONSTRAINT_VIOLATION` | Calories or sugar exceed target | Reformulate; retry once |
| `CONDITION_UNMET` | include_conditional condition not encoded | Omit ingredient or add condition note |
| `VARIANT_DUPLICATE` | Variants too similar | Differentiate benefit or flavor |

### Confidence score

Constraint satisfaction (40%), dose justified by evidence grades (30%), feasibility aggregate alignment (20%), claim-compliance match (10%).

### Citation/source requirements

- Reference upstream agent outputs via run_id linkage.
- Dose rationale should trace to evidence or monograph citations propagated from Safety/Evidence agents.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `FB-01` | 8 ranked includes, 2 variants | 2 distinct formulas within serve size |
| `FB-02` | Conditional caffeine cap 100mg | No formula exceeds 100mg caffeine |
| `FB-03` | suggested_claims include disease cure | Blocked or rewritten to compliant wording |
| `FB-04` | variants_requested: 1 | Single formula output |
| `FB-05` | All ingredients excluded | `INSUFFICIENT_INCLUDE`; empty or minimal formulas |

---

## 9. Pilot Data Analysis Agent

### Purpose

Analyze sensory, stability, tolerance, or mini-trial data from pilot batches. Compare outcomes to formula hypotheses and recommend iterate/hold/proceed decisions.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "formula", "pilot_data"],
  "properties": {
    "run_id": { "type": "string" },
    "formula": { "type": "object", "description": "Formula Builder output item" },
    "pilot_data": {
      "type": "object",
      "properties": {
        "pilot_id": { "type": "string" },
        "batch_ids": { "type": "array", "items": { "type": "string" } },
        "sensory_scores": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "attribute": { "type": "string" },
              "mean_score": { "type": "number" },
              "scale": { "type": "string" },
              "n": { "type": "integer" }
            }
          }
        },
        "stability_results": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "timepoint_months": { "type": "number" },
              "condition": { "type": "string" },
              "pass": { "type": "boolean" },
              "notes": { "type": "string" }
            }
          }
        },
        "tolerance_events": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "subject_id": { "type": "string" },
              "event": { "type": "string" },
              "severity": { "type": "string", "enum": ["mild", "moderate", "severe"] }
            }
          }
        },
        "adherence_or_acceptance": {
          "type": "object",
          "properties": {
            "n": { "type": "integer" },
            "would_repurchase_pct": { "type": "number" }
          }
        },
        "fasting_context_notes": { "type": "string" }
      }
    },
    "success_criteria": {
      "type": "object",
      "properties": {
        "min_overall_liking": { "type": "number", "default": 6.0 },
        "stability_months_required": { "type": "integer", "default": 6 },
        "max_severe_tolerance_events": { "type": "integer", "default": 0 }
      }
    }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "analysis", "decision", "confidence_score"],
  "properties": {
    "run_id": { "type": "string" },
    "analysis": {
      "type": "object",
      "properties": {
        "sensory_summary": { "type": "string" },
        "stability_summary": { "type": "string" },
        "tolerance_summary": { "type": "string" },
        "success_criteria_evaluation": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "criterion": { "type": "string" },
              "met": { "type": "boolean" },
              "evidence": { "type": "string" }
            }
          }
        },
        "identified_issues": { "type": "array", "items": { "type": "string" } },
        "recommended_adjustments": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "type": { "type": "string", "enum": ["dose", "excipient", "flavor", "process", "claim"] },
              "description": { "type": "string" },
              "priority": { "type": "string", "enum": ["high", "medium", "low"] }
            }
          }
        }
      }
    },
    "decision": {
      "type": "string",
      "enum": ["proceed_to_next_pilot", "iterate_formula", "halt"]
    },
    "statistical_notes": { "type": "string" },
    "confidence_score": { "type": "number" },
    "citations": { "type": "array" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Pilot Data Analysis Agent.

TASK
Interpret pilot batch data against success_criteria and formula hypotheses. Produce a clear proceed/iterate/halt decision with prioritized adjustments.

RULES
- Do not over-interpret small n; state limitations explicitly.
- Any severe tolerance event triggers at minimum iterate_formula unless explained as unrelated.
- Separate sensory failures from stability failures from tolerance issues.
- recommended_adjustments must be actionable for Formula Builder or R&D.
- fasting_context_notes inform acceptance interpretation but are not clinical endpoints.

OUTPUT
Valid JSON. Cite pilot protocol or lab reports if provided in pilot_data metadata.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `DATA_INCOMPLETE` | Missing sensory and stability | Lower confidence; decision likely iterate |
| `CRITERIA_CONFLICT` | Sensory pass, stability fail | decision iterate_formula; list both |
| `N_TOO_SMALL` | n &lt; 5 for sensory | Flag in statistical_notes; cap confidence at 0.5 |
| `INVALID_SCALE` | Unknown scoring scale | Request normalization; hold analysis |

### Confidence score

Sample size adequacy (30%), data completeness (30%), criteria clarity (20%), internal consistency (20%). Cap at 0.4 if n &lt; 5.

### Citation/source requirements

- Primary: pilot study protocol, lab stability reports, CRF exports (attached as `type: "internal_pilot"`).
- No external literature required unless comparing to industry benchmarks (optional).

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `PA-01` | All criteria met, n=20 | decision `proceed_to_next_pilot` |
| `PA-02` | Stability fail at 3 months, need 6 | iterate_formula; high priority process/stability adjustment |
| `PA-03` | One severe tolerance event | decision not `proceed` unless max_severe allows |
| `PA-04` | Empty pilot_data | `DATA_INCOMPLETE`; halt or iterate |
| `PA-05` | n=3 sensory only | `N_TOO_SMALL`; confidence capped |

---

## 10. Research Report Generator Agent

### Purpose

Compile a human-readable research dossier from all upstream agent outputs: executive summary, ingredient rationale, formula recommendations, compliance checklist, evidence tables, pilot results, and open questions.

### Input schema

```json
{
  "type": "object",
  "required": ["run_id", "product_brief", "agent_outputs"],
  "properties": {
    "run_id": { "type": "string" },
    "product_brief": { "type": "object" },
    "agent_outputs": {
      "type": "object",
      "properties": {
        "discovery": { "type": "object" },
        "evidence": { "type": "object" },
        "consumer_insight": { "type": "object" },
        "safety": { "type": "object" },
        "compliance": { "type": "object" },
        "feasibility": { "type": "object" },
        "ranking": { "type": "object" },
        "formulas": { "type": "object" },
        "pilot_analysis": { "type": "object" }
      }
    },
    "report_format": {
      "type": "string",
      "enum": ["markdown", "structured_json"],
      "default": "markdown"
    },
    "audience": {
      "type": "string",
      "enum": ["internal_rnd", "leadership", "regulatory_counsel"],
      "default": "internal_rnd"
    },
    "include_appendices": { "type": "boolean", "default": true }
  }
}
```

### Output schema

```json
{
  "type": "object",
  "required": ["run_id", "report", "confidence_score", "bibliography"],
  "properties": {
    "run_id": { "type": "string" },
    "report": {
      "type": "object",
      "properties": {
        "title": { "type": "string" },
        "generated_at": { "type": "string", "format": "date-time" },
        "executive_summary": { "type": "string" },
        "sections": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "id": { "type": "string" },
              "heading": { "type": "string" },
              "body_markdown": { "type": "string" }
            }
          }
        },
        "formula_recommendation": { "type": "string" },
        "compliance_checklist": { "type": "array", "items": { "type": "string" } },
        "open_questions": { "type": "array", "items": { "type": "string" } },
        "disclaimers": { "type": "array", "items": { "type": "string" } }
      }
    },
    "bibliography": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": { "type": "string" },
          "formatted_citation": { "type": "string" },
          "source_agent": { "type": "string" }
        }
      }
    },
    "confidence_score": { "type": "number" },
    "errors": { "type": "array" }
  }
}
```

### Prompt

```
You are the Research Report Generator Agent.

TASK
Synthesize all available agent_outputs into a clear, evidence-informed report for the specified audience. Default tone: practical, trustworthy, not hype-driven (per product brief positioning).

REQUIRED SECTIONS (internal_rnd audience)
1. Executive summary
2. Product context and objectives
3. Ingredient discovery overview
4. Evidence summary (table-friendly prose)
5. Safety and contraindications
6. Australian compliance and claim-safe language
7. Formulation feasibility
8. Ranked ingredient rationale
9. Recommended formula variant(s)
10. Pilot findings (if available)
11. Open questions and next steps
12. Disclaimers (not medical advice; regulatory review recommended)

RULES
- Deduplicate bibliography across agents; preserve citation ids.
- Never introduce therapeutic claims blocked by compliance agent.
- Flag low-confidence upstream sections explicitly.
- leadership audience: shorter exec summary, fewer appendices.
- regulatory_counsel: expand compliance section and claim substantiation.

OUTPUT
Valid JSON with body_markdown per section. Full bibliography merged from upstream citations.
```

### Error handling

| Code | Condition | Action |
|------|-----------|--------|
| `MISSING_CRITICAL_INPUT` | No ranking or formulas | Generate partial report; list gaps in open_questions |
| `CONFLICTING_UPSTREAM` | Compliance vs formula claims conflict | Prefer compliance; note conflict |
| `EMPTY_BIBLIOGRAPHY` | No citations propagated | Warning; confidence capped at 0.4 |
| `AUDIENCE_UNKNOWN` | Invalid audience | Default internal_rnd |

### Confidence score

Weighted minimum of included upstream confidences (40%), section completeness (35%), bibliography dedup quality (15%), absence of unresolved conflicts (10%).

### Citation/source requirements

- **All** upstream citations deduplicated into bibliography with `source_agent` attribution.
- Executive summary claims must trace to at least one bibliography entry or be labeled as hypothesis.
- Standard disclaimer: not a substitute for legal, medical, or regulatory sign-off.

### Test cases

| ID | Input | Expected |
|----|-------|----------|
| `RR-01` | Full pipeline outputs | ≥10 sections; bibliography &gt;20 entries |
| `RR-02` | No pilot_analysis | Section 10 notes pilot pending |
| `RR-03` | audience leadership | Shorter exec summary; compliance appendix optional |
| `RR-04` | Compliance blocked claim in formula | Report uses compliant wording; conflict noted |
| `RR-05` | Only discovery + evidence | Partial report; MISSING_CRITICAL_INPUT handled |

---

## Pipeline orchestration (reference)

```mermaid
flowchart LR
  PB[Product Brief] --> ID[1 Discovery]
  ID --> SE[2 Evidence]
  ID --> SA[4 Safety]
  PB --> CI[3 Consumer Insight]
  ID --> AC[5 Compliance]
  ID --> FF[6 Feasibility]
  SE --> RJ[7 Ranking Judge]
  CI --> RJ
  SA --> RJ
  AC --> RJ
  FF --> RJ
  RJ --> FB[8 Formula Builder]
  FB --> PILOT[Pilot Batch]
  PILOT --> PA[9 Pilot Analysis]
  ID --> RR[10 Report Generator]
  SE --> RR
  CI --> RR
  SA --> RR
  AC --> RR
  FF --> RR
  RJ --> RR
  FB --> RR
  PA --> RR
```

**Execution order:** Agents 1–6 may run in parallel after brief ingestion where inputs allow. Agent 7 requires 1, 2, 4, 5, 6 (and optionally 3). Agent 8 requires 7. Agent 9 requires 8 and pilot data. Agent 10 runs on demand with any subset of completed outputs, with gaps explicitly documented.

---

## Version

| Document | Version | Date |
|----------|---------|------|
| agent_specification.md | 1.0.0 | 2026-05-21 |
