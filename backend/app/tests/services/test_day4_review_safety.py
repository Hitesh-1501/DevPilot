import asyncio
from unittest.mock import patch

import pytest

from app.database.session import AsyncSessionLocal
from app.models.engineering_plan import EngineeringPlan
from app.services.engineering_plan_service import EngineeringPlanService, EngineeringPlanApprovalError
from app.services.issue_analysis_service import IssueAnalysisService
from app.services.workflow_service import WorkflowService, WorkflowStartError
from app.tests.services.test_engineering_plan_service import _create_repo_issue_and_analysis, _FakeLLMClient


@pytest.mark.asyncio
async def test_decisions_race_with_preloaded_stale_objects():
    async with AsyncSessionLocal() as db:
        repo, issue, analysis = await _create_repo_issue_and_analysis(db)
        plan = await EngineeringPlanService(db).generate_plan(repo, issue, analysis)
        plan_id = plan.id
        await db.commit()

    ready = asyncio.Barrier(2)
    async def decide(approve):
        async with AsyncSessionLocal() as db:
            stale_plan = await db.get(EngineeringPlan, plan_id)
            await ready.wait()
            service = EngineeringPlanService(db)
            try:
                result = await (service.approve_plan(stale_plan) if approve else service.reject_plan(stale_plan))
                await asyncio.sleep(.05)  # Keep winner's lock until commit.
                await db.commit()
                return result.approval_status
            except EngineeringPlanApprovalError:
                await db.rollback()
                return "conflict"
    results = await asyncio.gather(decide(True), decide(False))
    assert results.count("conflict") == 1
    async with AsyncSessionLocal() as db:
        stored = await db.get(EngineeringPlan, plan_id)
        assert stored.approval_status in results


@pytest.mark.asyncio
async def test_regeneration_invalidates_previously_approved_plan_for_execution():
    async with AsyncSessionLocal() as db:
        repo, issue, analysis = await _create_repo_issue_and_analysis(db)
        service = EngineeringPlanService(db)
        old = await service.generate_plan(repo, issue, analysis)
        await service.approve_plan(old)
        new = await service.generate_plan(repo, issue, analysis, regenerate=True)
        assert new.approval_status == "awaiting_approval"
        with pytest.raises(WorkflowStartError, match="stale"):
            await WorkflowService(db).start_run(repo, None, issue, old, analysis)
        await db.rollback()


@pytest.mark.asyncio
async def test_new_analysis_blocks_old_plan_and_stale_generation():
    async with AsyncSessionLocal() as db:
        repo, issue, analysis = await _create_repo_issue_and_analysis(db)
        service = EngineeringPlanService(db)
        old = await service.generate_plan(repo, issue, analysis)
        await IssueAnalysisService(db).analyze_issue(repo, issue)
        with pytest.raises(EngineeringPlanApprovalError, match="stale"):
            await service.approve_plan(old)
        with pytest.raises(EngineeringPlanApprovalError, match="stale"):
            await service.generate_plan(repo, issue, analysis)
        await db.rollback()


@pytest.mark.asyncio
async def test_rejected_plan_cannot_execute_or_be_reapproved():
    async with AsyncSessionLocal() as db:
        repo, issue, analysis = await _create_repo_issue_and_analysis(db)
        service = EngineeringPlanService(db)
        plan = await service.generate_plan(repo, issue, analysis)
        await service.reject_plan(plan)
        with pytest.raises(EngineeringPlanApprovalError, match="already"):
            await service.approve_plan(plan)
        with pytest.raises(WorkflowStartError, match="approved"):
            await WorkflowService(db).start_run(repo, None, issue, plan, analysis)
        await db.rollback()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["legacy", "cycle", "protected"])
async def test_invalid_persisted_plan_cannot_be_approved(change):
    async with AsyncSessionLocal() as db:
        repo, issue, analysis = await _create_repo_issue_and_analysis(db)
        service = EngineeringPlanService(db)
        plan = await service.generate_plan(repo, issue, analysis)
        if change == "legacy":
            plan.review_details = None
        elif change == "cycle":
            plan.tasks = [{**plan.tasks[0], "dependencies": ["T1"]}]
        else:
            plan.review_details = {**plan.review_details, "required_files": [{"path": "a/.env", "rationale": "Bad", "provenance": "ai_suggestion"}]}
        await db.flush()
        with pytest.raises(EngineeringPlanApprovalError, match="invalid"):
            await service.approve_plan(plan)
        await db.rollback()


@pytest.mark.asyncio
async def test_factory_and_malformed_output_failures_are_persisted():
    async with AsyncSessionLocal() as db:
        repo, issue, analysis = await _create_repo_issue_and_analysis(db)
        with patch("app.services.engineering_plan_service.get_llm_client", side_effect=RuntimeError("private provider body")):
            failed = await EngineeringPlanService(db).generate_plan(repo, issue, analysis)
        assert failed.status == "failed" and "private" not in failed.error_message
        malformed = await EngineeringPlanService(db, llm_client=_FakeLLMClient(result={"unexpected": "secret"})).generate_plan(
            repo, issue, analysis, regenerate=True
        )
        assert malformed.status == "failed" and "invalid structured output" in malformed.error_message
        with patch("app.services.issue_analysis_service.get_llm_client", side_effect=RuntimeError("secret")):
            failed_analysis = await IssueAnalysisService(db).analyze_issue(repo, issue)
        assert failed_analysis.status == "failed" and "secret" not in failed_analysis.error_message
        assert len(await EngineeringPlanService(db).list_plans(issue.id)) == 2
        await db.rollback()
