# AI OpenBuild — VeriFact Evidence Intelligence

## What it does
VeriFact decomposes an AI-generated answer into independently reviewable claims, retrieves current candidate evidence, and asks an AI model to map each verdict to exact evidence IDs. The API rejects a categorical supported/contradicted verdict when the model does not identify a matching passage. Unsupported or ambiguous claims remain inconclusive.

## Why it matters
AI answers can be fluent while containing stale, unsupported, or contradicted statements. Reviewing a long answer as one unit hides which sentence is reliable and which needs attention. VeriFact makes the unit of review the individual claim.

## AI contribution
- Model-assisted atomic claim extraction, with an explicitly disclosed sentence-splitting fallback.
- Evidence-constrained claim assessment through an OpenAI-compatible Bifrost gateway.
- Passage-level support, contradiction, or context-only mapping.
- Temporal-sensitivity triage and source-diversity reporting.
- Deterministic validation of model output and evidence references.

## Evidence and trust boundaries
Tavily search relevance is not truth. A domain classification is a provenance hint, not an endorsement. Publication dates are not inferred from retrieval timestamps. Model confidence and freshness fields are uncalibrated estimates and are not probabilities. Conflicting, insufficient, or unmapped evidence must remain inconclusive and be reviewed by a person.

## Stack
Python 3.12, FastAPI, Pydantic, HTTPX, Tavily Search API, Bifrost OpenAI-compatible model gateway, HTML/CSS/JavaScript, pytest, GitHub Actions, Vercel.

## Demo
1. Open the hosted dashboard and confirm both provider integrations are configured.
2. Load the stale Node.js 18 support example.
3. Verify it and inspect each claim's evidence map.
4. Open the official Node.js end-of-life source.
5. Run a second example with an intentionally ambiguous or unsupported claim and show that the system abstains.
6. Export the JSON report for inspection.

## Testing and limitations
Automated tests cover URL safety, source-domain lookalikes, source diversity, temporal triage, invalid model output, unknown evidence IDs, and downgrade-to-inconclusive behavior. The system has not been evaluated on a sufficiently large independently labeled benchmark; no accuracy or calibrated-confidence claim is made. Search coverage and model verdicts can fail, and high-impact claims require qualified human review.

## Pre-existing work vs event work
Pre-existing work includes the original FastAPI service, Tavily integration, Bifrost gateway integration, initial browser UI, CI, and baseline tests. AI OpenBuild work includes the evidence-ID contract, deterministic verdict guardrails, source-diversity diagnostics, redesigned review interface, additional test coverage, and event-specific documentation. Final submission must accurately reflect the merged implementation and actual test/deployment results.
