"""Validated contracts for the post-patch workflow agents."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DependencyChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    manifest: str = Field(min_length=1, max_length=240)
    dependency: str = Field(min_length=1, max_length=240)
    action: Literal["added", "removed", "changed"]
    before: str | None = Field(default=None, max_length=240)
    after: str | None = Field(default=None, max_length=240)


class AffectedComponent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    component: str = Field(min_length=1, max_length=240)
    changed_path: str = Field(min_length=1, max_length=240)
    evidence_path: str = Field(min_length=1, max_length=240)
    relationship: str = Field(min_length=1, max_length=1000)


class ImpactEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fact: str = Field(min_length=1, max_length=1000)
    source: Literal["validated_change", "repository_relationship", "manifest_diff"]
    paths: list[str] = Field(min_length=1, max_length=20)


class ManifestAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=240)
    format: str = Field(min_length=1, max_length=40)
    status: Literal["parsed", "malformed", "unsupported"]
    before_count: int | None = Field(default=None, ge=0)
    after_count: int | None = Field(default=None, ge=0)
    diagnostic: str | None = Field(default=None, max_length=1000)


class ImpactAnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changed_files: list[str] = Field(default_factory=list, max_length=100)
    modified_modules: list[str] = Field(default_factory=list, max_length=100)
    affected_components: list[AffectedComponent] = Field(default_factory=list, max_length=100)
    dependency_changes: list[DependencyChange] = Field(default_factory=list, max_length=100)
    manifest_analyses: list[ManifestAnalysis] = Field(default_factory=list, max_length=30)
    risk_level: Literal["low", "medium", "high"] = "low"
    risk_rationale: str = Field(default="No elevated impact evidence was derived.", min_length=1, max_length=4000)
    compatibility_assessment: str = Field(default="Compatibility was not independently verified.", min_length=1, max_length=4000)
    regression_recommendations: list[str] = Field(default_factory=list, max_length=30)
    evidence: list[ImpactEvidence] = Field(default_factory=list, max_length=100)
    unsupported_manifests: list[str] = Field(default_factory=list, max_length=30)
    warnings: list[str] = Field(default_factory=list, max_length=20)


class TestCommandResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command: str = Field(min_length=1, max_length=1000)
    status: Literal["passed", "failed", "timed_out", "cancelled"]
    exit_code: int | None = None
    duration_ms: int = Field(ge=0)
    output: str = Field(default="", max_length=20_000)
    phase: Literal[
        "compilation", "pytest", "syntax", "node_test", "typecheck", "typescript_test",
        "java_test", "kotlin_test", "go_test", "rust_test", "c_test", "cpp_test",
    ] | None = None
    language: Literal["python", "javascript", "typescript", "java", "kotlin", "go", "rust", "c", "cpp"] | None = None
    argv: list[str] = Field(default_factory=list, max_length=30)
    selected_files: list[str] = Field(default_factory=list, max_length=20)
    output_truncated: bool = False
    output_bytes: int | None = Field(default=None, ge=0)
    cleanup_attempted: bool = False
    cleanup_succeeded: bool | None = None
    cleanup_error: str | None = Field(default=None, max_length=1000)
    passed_count: int | None = Field(default=None, ge=0)
    failed_count: int | None = Field(default=None, ge=0)
    skipped_count: int | None = Field(default=None, ge=0)


class LanguageTestingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str = Field(min_length=1, max_length=40)
    status: Literal["not_run", "passed", "failed"]
    reason_code: Literal[
        "completed", "compile_error", "test_failure", "runtime_error", "runner_unavailable",
        "unsupported_language", "dependency_unavailable", "timed_out", "cancelled", "no_tests",
        "invalid_configuration",
        "unsupported_project", "budget_exceeded",
    ]
    summary: str = Field(min_length=1, max_length=2000)
    detected_files: list[str] = Field(default_factory=list, max_length=20)
    config_files: list[str] = Field(default_factory=list, max_length=10)
    runtime_profile_id: str | None = Field(default=None, max_length=100)
    runtime_profile_version: str | None = Field(default=None, max_length=40)
    verified_image_digest: str | None = Field(default=None, pattern=r"^sha256:[0-9a-f]{64}$")
    toolchain: str | None = Field(default=None, max_length=200)
    runner_available: bool = False
    compile_status: Literal["not_run", "passed", "failed", "timed_out", "cancelled"] = "not_run"
    test_status: Literal["not_run", "passed", "failed", "timed_out", "cancelled"] = "not_run"
    phases: list[TestCommandResult] = Field(default_factory=list, max_length=20)
    limitations: list[str] = Field(default_factory=list, max_length=20)


class TestingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["not_run", "passed", "failed"]
    summary: str = Field(min_length=1, max_length=4000)
    recommended_tests: list[str] = Field(default_factory=list, max_length=30)
    commands: list[TestCommandResult] = Field(default_factory=list, max_length=20)
    coverage_percent: float | None = Field(default=None, ge=0, le=100)
    coverage_tool: str | None = Field(default=None, max_length=100)
    regression_status: Literal["not_run", "passed", "failed"]
    execution_environment: str = Field(min_length=1, max_length=1000)
    execution_availability: Literal["available", "unavailable"] = "unavailable"
    proposal_verification: Literal["verified", "failed", "not_run"] = "not_run"
    source_revision: str | None = Field(default=None, min_length=40, max_length=40)
    workspace_digest: str | None = Field(default=None, min_length=64, max_length=64)
    verified_files: list[str] = Field(default_factory=list, max_length=100)
    limitations: list[str] = Field(default_factory=list, max_length=20)
    evidence_schema_version: int = Field(default=1, ge=1, le=10)
    runtime_profile_id: str | None = Field(default=None, max_length=100)
    runtime_profile_version: str | None = Field(default=None, max_length=40)
    verified_image_digest: str | None = Field(default=None, pattern=r"^sha256:[0-9a-f]{64}$")
    compile_phase: TestCommandResult | None = None
    test_phase: TestCommandResult | None = None
    runner_unavailable_reason: str | None = Field(default=None, max_length=2000)
    cancellation_reason: str | None = Field(default=None, max_length=1000)
    language_results: list[LanguageTestingResult] = Field(default_factory=list, max_length=12)


class ReviewFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["security", "performance", "maintainability"]
    severity: Literal["low", "medium", "high", "critical"]
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(min_length=1, max_length=4000)
    path: str = Field(min_length=1, max_length=240)
    recommendation: str = Field(min_length=1, max_length=4000)


class ReviewAgentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=4000)
    findings: list[ReviewFinding] = Field(default_factory=list, max_length=50)
    maintainability_score: int = Field(ge=1, le=10)
    maintainability_rationale: str = Field(min_length=1, max_length=4000)


class ReviewResult(ReviewAgentOutput):
    analysis_mode: Literal["ai", "mock"]
    model_used: str = Field(min_length=1, max_length=200)
    limitations: list[str] = Field(default_factory=list, max_length=10)


class DocumentationAgentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pr_title: str = Field(min_length=1, max_length=200)
    pr_description: str = Field(min_length=1, max_length=12_000)
    changelog: str = Field(min_length=1, max_length=4000)


class DocumentationResult(DocumentationAgentOutput):
    model_used: str = Field(min_length=1, max_length=200)
    publication_status: Literal["preview_only"] = "preview_only"


class PostChangeResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["completed", "failed"]
    impact: ImpactAnalysisResult | None = None
    testing: TestingResult | None = None
    review: ReviewResult | None = None
    documentation: DocumentationResult | None = None
    error: str | None = Field(default=None, max_length=4000)
    error_code: str | None = Field(default=None, max_length=100)
    error_retryable: bool | None = None
    error_http_status: int | None = Field(default=None, ge=100, le=599)
    failed_stage: Literal["review", "documentation"] | None = None
