"""Allowlisted public diagnostics; never persist exception bodies or prompts."""
MESSAGES = {
    "GITHUB_CLIENT_UNAVAILABLE": "GitHub client could not be initialized. Check the connected account before retrying.",
    "AI_TASK_MISMATCH": "AI output identified a different task. No proposal was accepted.",
    "AI_BASELINE_MISMATCH": "AI output disagreed with trusted source content or file existence. No proposal was accepted.",
    "AI_PATCH_MISMATCH": "AI output contained a patch inconsistent with trusted original and proposed content. No proposal was accepted.",
    "AI_TIMEOUT": "AI generation exceeded the bounded timeout. Retry when the provider is available.",
    "AI_OUTPUT_INVALID": "AI returned malformed structured output. No proposal was accepted.",
    "AI_PROVIDER_FAILED": "AI provider request failed. Check provider availability before retrying.",
    "AI_PROVIDER_BUSY": "AI provider is temporarily unavailable. Wait before retrying.",
    "AI_PROVIDER_UNAVAILABLE": "No usable AI provider is configured. Check the backend provider configuration.",
    "AI_PROVIDER_RATE_LIMITED": "AI provider rate limit reached. Wait before retrying.",
    "AI_PROVIDER_AUTH_FAILED": "AI provider authentication failed. Check the backend provider configuration.",
    "AI_GENERATION_FAILED": "AI generation failed or returned inconsistent proposal data. No proposal was accepted.",
    "PROPOSAL_NON_IMPLEMENTATION": "Proposal rejected: comments, documentation, whitespace or unsupported content alone do not implement this functional task.",
    "PROPOSAL_EVIDENCE_MISSING": "Proposal rejected: explain how every changed file addresses a quoted approved task requirement.",
    "PROPOSAL_EVIDENCE_INVALID": "Proposal rejected: requirement evidence did not match the approved task or changed file scope.",
    "PROPOSAL_UNSUPPORTED_TEST_CLAIM": "Proposal rejected: generated text claimed test success without an executed test result.",
    "TASK_CLARIFICATION_REQUIRED": "Clarification required: provide target behavior or UI specifications, acceptance checks and sufficient repository context in a revised approved plan.",
    "NON_CODE_TASK_UNSUPPORTED": "This inspection or requirements-gathering task cannot be completed by a file-change agent. Record findings and revise the approved plan into a specific implementation or documentation task.",
    "WORKFLOW_PLAN_STALE": "The saved plan is no longer current and approved. Review the current plan and start a new workflow.",
    "WORKFLOW_TASK_SNAPSHOT_INVALID": "The saved task identity, dependencies or authorized file scope no longer match this workflow. Start a new workflow from the approved plan.",
    "TASK_SCOPE_UNVERIFIED": "The task has no verified or explicitly authorized file scope. Revise the plan and repository context.",
    "TASK_SCOPE_REQUIRES_APPROVAL": "A unique repository path was found, but using it would change the approved scope. Generate a new plan version containing the full path, review it, and approve it before starting a new workflow.",
    "TASK_SCOPE_AMBIGUOUS": "The planned filename matches multiple repository files. Select the intended full path in a new plan version, then review and approve it.",
    "TASK_SCOPE_MISSING": "The planned file does not exist in the pinned repository tree. Correct the path or explicitly authorize a create action in a new approved plan.",
    "SOURCE_REVISION_MISSING": "The run has no valid pinned repository revision. Start a new workflow from the approved plan.",
    "SOURCE_CONTENT_UNAVAILABLE": "An authorized source file is unavailable at the pinned revision. Refresh repository evidence before coding.",
    "CODING_CONTEXT_INVALID": "Verified coding context does not match the authorized task scope or exceeds its limits.",
    "PATCH_VALIDATION_FAILED": "Proposal rejected by trusted-baseline, path, action or supported-syntax validation. No changes were accepted.",
    "GITHUB_PERMISSION_REQUIRED": "GitHub contents write permission is required for the proposed isolated branch.",
    "GITHUB_RATE_LIMITED": "GitHub rate limit prevented repository verification. Wait before retrying.",
    "REPOSITORY_NOT_FOUND": "GitHub could not find the repository or requested revision with the connected account. Verify repository access and the pinned revision.",
    "GITHUB_CONNECTION_FAILED": "GitHub could not be reached during repository verification. Check connectivity before retrying.",
    "REPOSITORY_REVISION_INVALID": "Repository branch or pinned revision validation failed. Refresh repository evidence before coding.",
    "CODING_EXECUTION_FAILED": "Coding execution failed safely. Check provider and repository access before retrying.",
}


def diagnostic(code: str, *, phase: str, retryable: bool = True, blocked: bool = False, http_status: int | None = None) -> dict:
    code = code if code in MESSAGES else "CODING_EXECUTION_FAILED"
    result = {"code": code, "message": MESSAGES[code], "phase": phase, "retryable": retryable, "blocked": blocked}
    if http_status in {400, 401, 403, 404, 408, 429, 500, 502, 503, 504}:
        result["provider_http_status"] = http_status
    return result
