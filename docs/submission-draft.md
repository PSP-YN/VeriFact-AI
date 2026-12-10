# VeriFact — AI OpenBuild submission draft

> Draft only. Final submission must match the merged code, tested behavior, and publicly accessible deployment.

## Project title
VeriFact — Evidence Intelligence

## One-line description
An evidence-first AI reliability engine that breaks AI-generated answers into claims, retrieves current sources, and links every model-assisted verdict to the exact passages used.

## Problem
A fluent AI answer can combine correct, outdated, unsupported, and contradictory statements. Reviewing the whole answer as one unit hides these differences, while a confident model-generated label is not proof.

## Solution
VeriFact decomposes an answer into individual claims, retrieves candidate evidence for each claim, and asks an AI model to assess the passages. The model must map its assessment to specific evidence IDs. Deterministic validation downgrades categorical verdicts when the required evidence mapping is missing or invalid. Ambiguous and conflicting cases remain inconclusive.

## Core experience
- Paste an AI-generated answer.
- Inspect extracted factual claims.
- Review supported, contradicted, potentially stale, and inconclusive findings.
- Inspect passage-level evidence IDs and source URLs.
- Compare source domains and publication dates.
- Export the complete JSON report for audit.

## AI integration
- Bifrost-hosted model for atomic claim extraction.
- Bifrost-hosted model for evidence-constrained claim assessment.
- Tavily Search API for live candidate evidence retrieval.
- Deterministic Python validation for evidence IDs, verdict relations, source URLs, and source coverage.

AI is used for decomposition and contextual evidence reasoning. The API applies deterministic checks to the returned structure. Search relevance is not treated as truth.

## Technology
Python 3.12, FastAPI, Pydantic, HTTPX, Tavily Search API, Bifrost OpenAI-compatible gateway, HTML, CSS, JavaScript, pytest, GitHub Actions, Vercel.

## Repository and demo
- Repository: https://github.com/PSP-YN/VeriFact-AI
- Dashboard: https://veri-fact-ai.vercel.app/ui/
- Health: https://veri-fact-ai.vercel.app/health
- API docs: https://veri-fact-ai.vercel.app/docs

## Testing
Automated tests cover provider output validation, unknown evidence references, unsupported categorical verdicts, URL safety, lookalike domains, source-domain diversity, and temporal-sensitivity triage. Report only the test results observed on the final submission commit. Do not claim benchmark accuracy without a sufficiently large independently labeled dataset.

## Limitations
- Search results are candidate evidence, not proof.
- Domain diversity does not prove source independence.
- Publication dates may be absent and are never inferred from retrieval timestamps.
- Freshness and confidence values are uncalibrated model estimates, not probabilities.
- The model can misread evidence; high-impact claims require qualified human review.
- Live verification depends on the availability and quotas of Tavily and the configured Bifrost model.

## Pre-existing work and event contribution
Pre-existing work: initial FastAPI service, Tavily retrieval, Bifrost gateway, first dashboard, initial CI and tests.

AI OpenBuild contribution: evidence-ID assessment contract, deterministic verdict guardrails, domain-diversity diagnostics, claim-level review interface, JSON export, expanded safety tests, and event-specific documentation.

## Team
List each actual participant and their role in Devpost. Do not infer or fabricate team members.

## Submission assets still required
- [ ] Verify the production health endpoint in a clean browser session.
- [ ] Record a short walkthrough showing live verification and the evidence map.
- [ ] Add screenshots of the actual deployed build.
- [ ] Confirm the repository and demo are accessible to judges without a permission request.
- [ ] Confirm the final project description reflects only implemented features.
