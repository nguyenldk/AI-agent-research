# Robin Architecture Summary

**Source:** `robin_multi_agent_scientific_discovery.pdf` (Nature, Future House — parsed successfully via text extraction, 36 pages).

**Purpose of this file:** Local reference for how Robin maps to the fasting-drink ingredient discovery system.

---

## What Robin is

Robin is a **multi-agent system** that automates the iterative scientific loop:

1. **Observation** — review existing knowledge  
2. **Hypothesis generation** — propose testable ideas  
3. **Experimentation** — run lab protocols  
4. **Data analysis** — interpret results  
5. **Refinement** — update hypotheses and repeat  

It integrates **literature search agents** with **data analysis agents** so hypotheses, experiments, analyses, and follow-up hypotheses can run in a **semi-autonomous, lab-in-the-loop** workflow. The published demonstration applied this to therapeutic discovery (e.g. dry AMD): literature-driven hypotheses, in vitro validation, follow-up RNA-seq analysis, and mechanism elucidation — with human lab execution between AI steps.

---

## Robin architectural patterns (from the paper)

| Pattern | Description |
|---------|-------------|
| **Specialised literature agents** | Dedicated agents for search, review, and synthesis — not one generic “research” prompt |
| **Specialised analysis agents** | Dedicated agents for interpreting experimental datasets (e.g. RNA-seq, assay readouts) |
| **Hypothesis ranking / judging** | Candidates evaluated and prioritised before expensive experiments |
| **Structured handoffs** | Machine-readable outputs passed between agents with traceability |
| **Lab-in-the-loop** | AI proposes; humans run physical experiments; results feed back into the system |
| **Iterative refinement** | Failed or ambiguous results trigger revised hypotheses, not a single-shot answer |
| **End-to-end traceability** | Hypotheses, protocols, figures, and analyses linked to sources and run history |

Public descriptions of the Future House stack name agents such as **Crow** (literature), **Falcon** (candidate evaluation), **Finch** (data analysis), and others for synthesis and planning — all orchestrated under Robin.

---

## Mapping to our fasting-drink system

| Robin concept | Our system |
|---------------|------------|
| Drug / therapeutic candidate | **Ingredient** (electrolyte, botanical, amino acid, etc.) |
| Literature hypothesis | **Ingredient–benefit hypothesis** (hydration, focus, adherence, …) |
| Preclinical / in vitro assay | **Formulation feasibility** (solubility, taste, stability, serve size) |
| Clinical / lab experiment | **Pilot sensory & tolerance study** (CSV: hunger, energy, GI, taste, …) |
| Regulatory / safety gate | **Safety Agent** + **Australian Compliance Agent** |
| Market signal (not proof) | **Consumer Insight Agent** |
| Rank hypotheses | **Ingredient Ranking Judge** (canonical scoring rubric) |
| Prototype treatment | **Formula Builder** (powder drink variants) |
| Final paper / report | **Research Report Generator** + **ingredient dossiers** |

Our pipeline is **Robin-inspired**, not a port of Robin’s biology stack: we replace molecule discovery with **CPG ingredient research**, and wet-lab assays with **formulation checks and pilot drink testing**.

---

## PDF parse status

The reference PDF at `docs/reference/robin_multi_agent_scientific_discovery.pdf` **can be parsed reliably** (text extraction confirmed). Use this summary for architecture decisions; cite the PDF for scientific attribution to Ghareeb et al. / Future House.
