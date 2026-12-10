# VeriFact — Evidence Intelligence

**Trust what AI tells you. Verify it claim by claim.**

VeriFact turns an AI-generated answer into an auditable evidence review. It extracts individual factual claims, retrieves current candidate sources, and uses an AI model to map each verdict to the exact passages that support or contradict it. When evidence is missing, ambiguous, or unmapped, the system abstains instead of inventing certainty.

## Live demo
- Dashboard: https://veri-fact-ai.vercel.app/ui/
- Health: https://veri-fact-ai.vercel.app/health
- API docs: https://veri-fact-ai.vercel.app/docs
- Repository: https://github.com/PSP-YN/VeriFact-AI

## What makes it different
- Claim-level, not answer-level, verification.
- Evidence IDs connect each model rationale to specific retrieved passages.
- Deterministic guardrails downgrade categorical verdicts that lack matching evidence mappings.
- Source-domain diversity is shown as a coverage diagnostic, never a truth score.
- Missing publication dates remain unknown; retrieval time is not treated as publication time.
- No aggregate truth/confidence score is displayed.

## Workflow
1. Paste an AI-generated answer.
2. Decompose it into independently reviewable claims.
3. Retrieve candidate evidence for each claim using Tavily.
4. Assess each claim with the configured Bifrost model.
5. Inspect the claim verdict, mapped passages, source domains, publication dates, and limitations.
6. Export the JSON report for reproducibility.

## Stack
Python 3.12, FastAPI, Pydantic, HTTPX, Tavily Search API, Bifrost model gateway, HTML/CSS/JavaScript, pytest, GitHub Actions, Vercel.

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add TAVILY_API_KEY and BIFROST_BASE_URL / BIFROST_MODEL / BIFROST_API_KEY
uvicorn app.main:app --reload --env-file .env
```
Open http://localhost:8000/ui/ and http://localhost:8000/docs.

## Tests
```bash
pytest -q
```

## Limitations
Model verdicts are not truth guarantees. Search relevance is not proof. Source labels are conservative hints, not credibility ratings. Freshness and confidence estimates are uncalibrated. No benchmark accuracy is claimed until the system is evaluated on a sufficiently large independently labeled dataset. Consequential claims require human review.

## AI OpenBuild
See [docs/AI_OPENBUILD.md](docs/AI_OPENBUILD.md) for the competition framing, AI contribution, demo, testing, limitations, and distinction between pre-existing and event work.
