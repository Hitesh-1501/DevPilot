"""Deterministic review data. No live model or repository claims."""
REVIEW_DETAILS = {
    "business_impact": "[fixture] Large uploads block users from saving work.",
    "implementation_risk": "medium",
    "risk_rationale": "[fixture] Streaming changes error handling; repository code is unverified.",
    "rollback_plan": "[fixture] Revert the isolated patch, restore the prior release, and retest uploads.",
    "required_files": [{"path": "src/upload.py", "provenance": "ai_suggestion", "action": "modify",
                        "rationale": "[fixture] Candidate only; locate the actual upload handler first."}],
    "estimated_effort": "[fixture] Medium complexity; unmeasured, depends on repository inspection.",
}
