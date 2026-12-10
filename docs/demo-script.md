# VeriFact AI OpenBuild demo

## Before recording
- Open https://veri-fact-ai.vercel.app/health and confirm both Tavily and Bifrost are configured.
- Open https://veri-fact-ai.vercel.app/ui/ in a clean browser session.
- Do not record secrets, private provider dashboards, or personal data.

## Three-minute walkthrough
1. Introduce the problem: a single AI answer can mix current facts, stale claims, and unsupported statements.
2. Load the built-in Node.js 18 support example: "Node.js 18 is currently supported and receives security updates."
3. Run verification. Show model-assisted extraction, the claim-level verdict, source coverage, and passage-level evidence mapping.
4. Open the official Node.js EOL page returned by search. Explain why a retrieval timestamp is not a publication date.
5. Load or paste an ambiguous claim. Show that the system stays inconclusive when evidence cannot be mapped to a supporting or contradicting passage.
6. Export the JSON report and show that verdicts can be audited by evidence ID.

## What to say about limitations
- Search results are candidate evidence, not proof.
- Domain diversity is a coverage signal, not proof of independent ownership.
- Freshness and confidence estimates are uncalibrated.
- No benchmark accuracy is claimed until a sufficiently large human-labeled set is evaluated.
- High-impact claims require qualified human review.
