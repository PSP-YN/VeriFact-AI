# VeriFact Evidence Intelligence architecture

```mermaid
flowchart TD
    A[AI answer] --> X[Model-assisted atomic claim extraction]
    X -->|unavailable| F[Disclosed sentence split fallback]
    X --> C[Atomic claims]
    F --> C
    C --> S[Tavily evidence search]
    S --> E[Candidate passages with IDs, URLs, dates and domains]
    E --> M[Bifrost evidence-constrained assessment]
    M --> V[Deterministic evidence-ID and relation validation]
    V -->|no matching passage| I[Inconclusive]
    V -->|mapped evidence| R[Claim verdict + rationale + evidence map]
    R --> UI[Review dashboard and JSON export]
    D[Human-labeled examples] --> T[Evaluation metrics and tests]
```

## Pipeline
1. Extract independent, externally checkable claims. The API returns whether extraction used the model or deterministic sentence splitting.
2. Retrieve candidate passages for each claim. Each passage receives a stable evidence ID, source URL, normalized domain, snippet, publication date when supplied, retrieval timestamp, and a conservative source-type hint.
3. Ask the configured model to assess the claim using only the supplied passages. Evidence content is treated as untrusted data, not instructions.
4. Require the model to map each relied-upon passage to supports, contradicts, or context_only.
5. Deterministically downgrade supported/contradicted verdicts to inconclusive when the required matching evidence relation is absent or references an unknown evidence ID.
6. Report distinct source domains as a coverage diagnostic. Domain diversity is not proof of source independence or authority.

## Verdict semantics
- supported: at least one mapped passage directly supports the material claim.
- contradicted: at least one mapped passage directly establishes an incompatible fact for the same scope and time.
- potentially_stale: the claim is time-sensitive and evidence indicates possible change without decisive refutation.
- inconclusive: evidence is insufficient, ambiguous, conflicting, or unmapped.

## Important boundaries
Search relevance is not proof. A source-type hint is not a credibility score. Missing publication dates remain missing. Retrieval timestamps are never substituted for publication dates. Freshness and confidence values from the model are explicitly uncalibrated. No aggregate truth score is displayed. High-impact claims require human review.

## Runtime
FastAPI serves the API and static UI. Tavily and Bifrost credentials are server-side environment variables. API responses are non-cacheable. The interface does not persist submitted answer text or verification history.
