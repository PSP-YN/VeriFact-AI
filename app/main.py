from pathlib import Path
import asyncio
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.verify import extract_atomic_claims, temporal_sensitivity, search_evidence, source_coverage
from app.verifier import BifrostVerificationError, assess_claim

MAX_CLAIMS_PER_REQUEST = 12
MAX_CONCURRENT_CLAIMS = 3

app = FastAPI(
    title="VeriFact — Evidence Intelligence",
    version="1.0.0",
    description="Claim-level evidence retrieval, freshness triage and explainable AI assessment.",
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "img-src 'self' data: https:; font-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'",
    )
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    response.headers.setdefault("X-Permitted-Cross-Domain-Policies", "none")
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class VerifyRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=20000)
    max_results_per_claim: int = Field(default=5, ge=1, le=10)


@app.get("/")
def root():
    return RedirectResponse(url="/ui/")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "VeriFact AI",
        "version": "1.0.0",
        "tavily_configured": bool(os.getenv("TAVILY_API_KEY")),
        "bifrost_configured": bool(os.getenv("BIFROST_BASE_URL") and os.getenv("BIFROST_MODEL")),
        "verification_mode": "evidence_plus_model" if (
            os.getenv("TAVILY_API_KEY") and os.getenv("BIFROST_BASE_URL") and os.getenv("BIFROST_MODEL")
        ) else "degraded_or_unconfigured",
    }


@app.post("/api/v1/verify")
async def verify_answer(request: VerifyRequest):
    claims, extraction_method = await extract_atomic_claims(request.answer)
    if not claims:
        raise HTTPException(status_code=422, detail="No verifiable claims found in answer")
    if len(claims) > MAX_CLAIMS_PER_REQUEST:
        raise HTTPException(
            status_code=413,
            detail=f"Answer split into {len(claims)} claims. Limit is {MAX_CLAIMS_PER_REQUEST} per request; shorten or split the answer.",
        )

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_CLAIMS)

    async def verify_one(index: int, claim: str) -> dict:
        async with semaphore:
            try:
                evidence = await search_evidence(claim, request.max_results_per_claim)
            except RuntimeError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            except Exception as exc:
                raise HTTPException(status_code=502, detail=f"Evidence search failed: {type(exc).__name__}") from exc

            assessment_failed = False
            try:
                assessment = await assess_claim(claim, evidence)
            except BifrostVerificationError:
                assessment_failed = True
                assessment = None

            if assessment is None:
                assessment = {
                    "verdict": "inconclusive",
                    "rationale": (
                        "Evidence was retrieved but the configured model assessment is unavailable. "
                        "No automated verdict is issued."
                    ),
                    "evidence_assessments": [],
                    "evidence_mapping_status": "not_assessed",
                    "freshness_score": None,
                    "freshness_score_status": "not_assessed",
                    "confidence": None,
                    "confidence_status": "not_assessed",
                    "model": None,
                }

            coverage = source_coverage(evidence)
            return {
                "claim_id": f"claim-{index}",
                "claim": claim,
                "temporal_sensitivity": temporal_sensitivity(claim),
                "assessment_status": (
                    "failed" if assessment_failed
                    else "not_configured" if assessment.get("model") is None
                    else "assessed"
                ),
                **assessment,
                "evidence": evidence,
                "source_coverage": coverage,
                "review_required": (
                    assessment.get("verdict") == "inconclusive"
                    or not coverage["has_multiple_domains"]
                    or assessment.get("evidence_mapping_status") != "mapped"
                ),
            }

    results = await asyncio.gather(
        *(verify_one(index, claim) for index, claim in enumerate(claims, start=1))
    )
    assessed_count = sum(result["assessment_status"] == "assessed" for result in results)
    verification_status = (
        "model_assessed" if assessed_count == len(results)
        else "partially_assessed" if assessed_count > 0
        else "evidence_only"
    )
    verdict_counts = {
        key: sum(item["verdict"] == key for item in results)
        for key in ("supported", "contradicted", "potentially_stale", "inconclusive")
    }
    return {
        "claims": results,
        "claim_count": len(results),
        "claim_extraction_method": extraction_method,
        "verification_status": verification_status,
        "assessed_claim_count": assessed_count,
        "verdict_counts": verdict_counts,
        "review_required_count": sum(item["review_required"] for item in results),
        "assessment_warning": (
            "Verdicts are model-assisted assessments of retrieved passages, not guarantees of truth. "
            "Search relevance is not proof; verify source context and dates. Freshness and confidence "
            "values are uncalibrated and must not be interpreted as probabilities."
        ),
    }


app.mount(
    "/ui",
    StaticFiles(directory=Path(__file__).resolve().parent.parent / "static", html=True),
    name="ui",
)
