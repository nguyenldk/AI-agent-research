> ## ⚠ Historical charter — not the active implementation plan
>
> This document is **original / historical charter material**. It does **not** override phase-gated implementation.
>
> **Active work must follow:** [README.md](../../README.md), phase sign-offs under `docs/build/`, REG-V2 golden tests (`docs/testing/REG_V2_GOLDEN_BASELINE_PLAN.md`), and current guardrails.
>
> **Do not implement** unless separately approved in a **signed future phase:**
> - Real LLM agents (default remains `AGENT_MODE=mock`)
> - Web scraping / consumer forum harvesting
> - Pilot CSV upload loop (`ENABLE_PILOT_UPLOAD` remains off by default)
> - pgvector / vector DB
> - `canonical_v2`, `evidence_adjusted_experimental`, or v2-wired claim generation
> - Wiring `evidence_score_v2` into **canonical ranking**, `/ranked` API, DB persistence, reports, exports, formula building, dossiers, or **customer-facing claims** (preview API/UI is already gated and shadow-only — do not expand scope without a signed phase)
>
> **Current evidence v2 status (Phase 13):** `evidence_score_v2` has a **gated internal shadow preview** (`GET /api/runs/{run_id}/evidence-v2-preview`, Evidence page panel). It remains **disabled by default**, **non-ranking, non-persistent**, and is **not** used by formulas, dossiers, reports, exports, or claims. Production ranking uses **`canonical_v1`** only. See [README.md](../../README.md) “Evidence v2 status”.

---

Act as a senior full-stack AI engineer, product architect, food-compliance-aware agent designer, and scientific evidence workflow engineer.

I want you to build a Robin-inspired multi-agent AI discovery system for identifying, ranking, testing, and improving ingredients for a fasting-compatible drink.

The system should be inspired by the uploaded paper “A multi-agent system for automating scientific discovery”, where Robin uses specialised literature agents, data analysis agents, and iterative lab-in-the-loop feedback to generate hypotheses, analyse experimental results, and refine the next round of hypotheses.

My version should focus on fasting drink ingredient discovery.

PRODUCT CONTEXT

The product is a fasting-compatible powder drink or beverage for adults doing intermittent fasting.

Target benefits:
- Appetite control support
- Hydration
- Clean energy
- Mental clarity
- Fasted training support
- Fasting adherence
- Low or no sugar
- Minimal insulin/glucose impact
- Suitable for Australian market first

The system must NOT make unsafe medical claims such as:
- Treats diabetes
- Cures obesity
- Reverses insulin resistance
- Detoxes the liver
- Prevents disease
- Burns fat without diet
- Guarantees weight loss

The system must classify claim risk and suggest safer food-style wording.

CORE OBJECTIVE

Build a complete multi-agent system that can:

1. Generate candidate fasting drink ingredients
2. Search and summarise scientific evidence
3. Search and summarise consumer/user-reported claims
4. Evaluate ingredient safety
5. Evaluate Australian regulatory and claim risk
6. Evaluate formulation feasibility
7. Score and rank ingredients
8. Generate ingredient evidence dossiers
9. Generate formula hypotheses
10. Accept lab/pilot test data later
11. Analyse test data
12. Recommend improved formula versions

SYSTEM ARCHITECTURE

Build the system using a modular architecture.

Suggested stack:
- Next.js frontend
- Python FastAPI backend OR Node/TypeScript backend if simpler
- PostgreSQL database
- pgvector or vector database for evidence retrieval
- Agent orchestration using a clean modular workflow
- LLM provider abstraction so models can be swapped later
- File upload support for PDFs, CSVs, lab results, taste-test results, and regulatory notes

If you choose a different stack, explain why before implementing.

AGENTS TO CREATE

Create the following AI agents as separate modules with clear prompts, inputs, outputs, and tests.

1. Ingredient Discovery Agent

Purpose:
Generate candidate ingredients relevant to fasting drinks.

Inputs:
- Product goal
- Target benefit
- Exclusion list
- Country/market
- Dietary constraints

Outputs:
- Candidate ingredient list
- Ingredient category
- Proposed function
- Initial rationale
- Known risks
- Suggested next research action

Ingredient categories should include:
- Electrolytes
- Caffeine and stimulant sources
- Calm-focus ingredients
- Appetite/satiety ingredients
- Fibre/prebiotic ingredients
- Botanicals
- Polyphenols
- Acids/vinegar-related ingredients
- Sweeteners/flavour support
- Fasted training ingredients

2. Scientific Evidence Agent

Purpose:
Research human evidence for each ingredient.

For each ingredient, produce:
- Mechanism of action
- Human clinical evidence
- Systematic reviews/meta-analyses if available
- Dose used in studies
- Duration
- Population tested
- Outcome relevance to fasting
- Evidence strength
- Evidence limitations
- Whether the evidence is acute or chronic
- Whether dose is realistic in a drink

Evidence grading:
- Strong
- Moderate
- Emerging
- Weak
- Mixed
- Unsupported
- Contradicted

3. Consumer Insight Agent

Purpose:
Analyse real-world consumer claims from forums, reviews, Reddit-like discussions, product reviews, social media comments, and manually uploaded CSV/text data.

For each ingredient or benefit, extract:
- Claimed benefit
- Claimed problem solved
- Frequency of claim
- Positive/negative sentiment
- Exact user language
- Pain point category
- Whether claim matches scientific evidence
- Whether claim appears hype-driven

Important:
Do not treat consumer claims as proof.
Use them as market signal only.

4. Safety Agent

Purpose:
Evaluate ingredient safety.

For each ingredient, assess:
- Common side effects
- Dose concerns
- Upper intake concerns
- Medication interactions
- Pregnancy/breastfeeding caution
- Children caution
- Caffeine/stimulant stacking risk
- GI tolerance risk
- Allergy risk
- Long-term daily use concern
- Recommended caution statement

Output:
- Safety score
- Safe dose range estimate
- Red flags
- Whether to exclude, limit, or allow

5. Australian Compliance and Claims Agent

Purpose:
Review ingredients and marketing claims for Australian food/TGA/FSANZ risk.

The agent must classify every proposed claim as:
- Nutrition content claim
- General-level health claim
- High-level health claim
- Therapeutic claim risk
- Disease claim risk
- Misleading/unsubstantiated risk

For each claim:
- Explain why it is safe or risky
- Suggest safer alternative wording
- Flag TGA food-medicine boundary risk
- Flag FSANZ health-claim substantiation concerns
- Flag weight-loss advertising risk
- Flag sports food classification risk if relevant

Important:
This system is not legal advice.
Always recommend professional regulatory review before commercial launch.

6. Formulation Feasibility Agent

Purpose:
Assess whether an ingredient can realistically work in a powder drink.

Evaluate:
- Taste
- Bitterness
- Solubility
- Colour
- Odour
- Stability
- pH compatibility
- Clumping risk
- GI tolerance
- Dose size
- Cost impact
- Supplier availability
- Whether it suits sachet, tub, RTD, or tablet format

Output:
- Formulation feasibility score
- Recommended format
- Main formulation challenge
- Suggested mitigation

7. Ingredient Ranking Judge Agent

Purpose:
Score and rank ingredients using a weighted scoring model.

Default scoring:
- Human evidence strength: 25%
- Fasting relevance: 20%
- Does-not-break-fast fit: 15%
- Safety: 15%
- Australian regulatory/claim safety: 10%
- Formulation feasibility: 10%
- Market/consumer demand: 5%

For each ingredient, output:
- Total score out of 100
- Rank
- Best use case
- Recommended prototype version: V1, V2, later, reject
- Hero ingredient or supporting ingredient
- Best claim angle
- Claim wording to avoid
- Confidence score

8. Formula Builder Agent

Purpose:
Generate formula concepts from the ranked ingredients.

For each formula:
- Formula name
- Target user
- Target use case
- Ingredient list
- Dose per serve
- Functional role of each ingredient
- Expected taste issues
- Compliance risk
- Cost risk
- Why this combination makes sense
- What to test first

Formula types:
- Clean fasting hydration
- Calm energy fasting
- Appetite support fasting
- Fasted training
- Night-before fasting support
- Morning fasting support

9. Pilot Data Analysis Agent

Purpose:
Analyse uploaded pilot test data.

Input data may include:
- Taste score
- Hunger score
- Energy score
- Mental clarity score
- Craving score
- GI symptoms
- Fasting completion rate
- Repeat purchase intent
- pH
- Brix
- solubility score
- sedimentation score
- stability data
- optional CGM glucose data
- optional ketone data
- optional wearable data

Outputs:
- Which formula performed best
- Which ingredient may be causing negative effects
- Statistical summary
- Visual charts if possible
- Recommended formula change
- Next experiment design

10. Research Report Generator Agent

Purpose:
Generate clean reports for human review.

Report types:
- Ingredient dossier
- Top 10 ingredient ranking
- Formula recommendation report
- Compliance risk report
- Pilot test analysis report
- Investor/product development summary

DATABASE DESIGN

Create database tables for:

ingredients
- id
- name
- category
- proposed_function
- target_benefit
- typical_dose
- max_safe_dose
- fasting_fit_notes
- formulation_notes
- regulatory_notes
- status

studies
- id
- ingredient_id
- title
- authors
- year
- study_type
- population
- dose
- duration
- outcome
- effect_direction
- evidence_quality
- citation_url
- summary

consumer_claims
- id
- ingredient_id
- source
- claim_text
- benefit_category
- sentiment
- frequency_count
- credibility_score
- evidence_alignment

safety_reviews
- id
- ingredient_id
- side_effects
- interactions
- dose_warnings
- vulnerable_groups
- safety_score
- recommendation

claim_reviews
- id
- ingredient_id
- proposed_claim
- claim_classification
- risk_level
- safer_wording
- reason
- review_status

formulation_tests
- id
- formula_version
- ingredient_id
- dose
- solubility_score
- taste_score
- bitterness_score
- aftertaste_score
- pH
- brix
- stability_notes
- result_summary

ingredient_scores
- id
- ingredient_id
- evidence_score
- fasting_relevance_score
- fasting_fit_score
- safety_score
- compliance_score
- formulation_score
- consumer_demand_score
- total_score
- confidence_score
- recommendation

formula_versions
- id
- name
- target_user
- use_case
- ingredient_json
- total_dose
- claim_angle
- compliance_risk
- formulation_risk
- version_status

pilot_results
- id
- formula_version
- participant_id_anonymised
- hunger_score
- energy_score
- mental_clarity_score
- cravings_score
- gi_symptoms
- taste_score
- fasting_completed
- repeat_use_intent
- notes

USER INTERFACE

Create a clean dashboard with these sections:

1. Ingredient Explorer
- Search ingredient
- View evidence score
- View safety score
- View compliance score
- View formulation score
- View total ranking

2. Research Run
- Start new research run
- Choose target benefit
- Choose market: Australia
- Choose dietary restrictions
- Generate candidate ingredients
- Run evidence review
- Run safety review
- Run compliance review
- Rank ingredients

3. Ingredient Dossier Page
Show:
- Summary
- Evidence
- Mechanism
- Dose
- Safety
- Claim risk
- Formulation notes
- Consumer insights
- Final recommendation

4. Formula Builder
- Generate formula from top-ranked ingredients
- Compare formula versions
- Flag risky claims
- Export formula report

5. Pilot Data Upload
- Upload CSV
- Map columns
- Analyse results
- Generate recommendation

6. Reports
- Export Markdown/PDF reports

WORKFLOW

Implement this workflow:

Step 1:
User creates a research run:
“Find best ingredients for fasting-compatible drink for appetite support, hydration, clean energy, mental clarity, and fasted training in Australia.”

Step 2:
Ingredient Discovery Agent generates candidate ingredients.

Step 3:
Scientific Evidence Agent creates evidence summaries.

Step 4:
Consumer Insight Agent summarises market pain points and user claims.

Step 5:
Safety Agent reviews risks.

Step 6:
Australian Compliance Agent reviews claim safety.

Step 7:
Formulation Agent checks practical drink feasibility.

Step 8:
Ranking Judge scores and ranks all ingredients.

Step 9:
Formula Builder creates 3 formula options.

Step 10:
Report Generator creates a human-readable report.

Step 11:
Later, user uploads pilot data.

Step 12:
Pilot Data Analysis Agent analyses results and recommends next formula iteration.

IMPORTANT ENGINEERING REQUIREMENTS

- Use structured JSON outputs between agents.
- Store all agent outputs in the database.
- Add citations/source URLs wherever possible.
- Add confidence scores.
- Add warning when evidence is weak.
- Add warning when claim language is high risk.
- Never present AI output as legal, medical, or regulatory advice.
- Include audit trail for each agent run.
- Include ability to rerun only one agent for an ingredient.
- Include ability to manually override scores.
- Include test data/seeds.
- Include unit tests for scoring logic.
- Include integration tests for the full workflow.
- Include clear README with setup instructions.
- Include .env.example.
- Do not hard-code API keys.
- Do not expose secrets to frontend.
- Create a modular architecture so each agent can be improved later.

SCORING LOGIC

Create a scoring function:

total_score =
0.25 * evidence_score +
0.20 * fasting_relevance_score +
0.15 * fasting_fit_score +
0.15 * safety_score +
0.10 * compliance_score +
0.10 * formulation_score +
0.05 * consumer_demand_score

Each score should be 0–100.

Add confidence_score separately.

OUTPUT FORMAT FOR EACH INGREDIENT

Each ingredient dossier should include:

{
  "ingredient": "",
  "category": "",
  "best_use_case": "",
  "mechanism": "",
  "human_evidence_summary": "",
  "evidence_grade": "",
  "effective_dose_range": "",
  "drink_feasibility": "",
  "fasting_fit": "",
  "safety_summary": "",
  "regulatory_claim_risk": "",
  "safe_claim_wording": "",
  "claims_to_avoid": [],
  "consumer_insight_summary": "",
  "formulation_challenges": "",
  "scores": {
    "evidence": 0,
    "fasting_relevance": 0,
    "fasting_fit": 0,
    "safety": 0,
    "compliance": 0,
    "formulation": 0,
    "consumer_demand": 0,
    "total": 0,
    "confidence": 0
  },
  "recommendation": "",
  "citations": []
}

MVP INGREDIENTS TO SEED

Seed the database with these candidate ingredients:

- Sodium chloride
- Potassium citrate
- Magnesium glycinate
- Magnesium citrate
- Caffeine
- Green tea extract
- Matcha
- L-theanine
- Apple cider vinegar powder
- Glucomannan
- Inulin
- Psyllium husk
- Moringa
- Cinnamon
- Chromium
- Monk fruit
- Stevia
- Lemon/lime flavour acids
- Ginger
- Peppermint
- BHB ketones
- Taurine
- Creatine
- Electrolyte blend

FIRST BUILD TARGET

Build the MVP first.

MVP must include:
- Ingredient database
- Agent prompt files
- Agent orchestration workflow
- Ingredient scoring engine
- Ingredient dossier generator
- Formula concept generator
- Basic dashboard
- CSV upload for pilot data
- Report export as Markdown
- README and setup guide

Do not overbuild.
Make it working, testable, and modular.

Before coding:
1. Read all uploaded documents.
2. Summarise your understanding.
3. Propose file structure.
4. Propose database schema.
5. Propose agent flow.
6. Identify missing information.
7. Then implement in small tested steps.

Use a test-driven development style:
- Create schema
- Create seed data
- Create scoring functions
- Create agent output schemas
- Create mock agent responses
- Create workflow runner
- Create frontend pages
- Add real LLM integration last

At the end, provide:
- What was created
- How to run it
- What still needs manual review
- What documents/sources are required next