from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.engineering_plan import EngineeringPlan
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository
from app.models.user import User
from app.models.workflow import WorkflowRun
from app.services.notification_service import NotificationService


async def _seed_application(*, suffix: str):
    async with AsyncSessionLocal() as db:
        user = User(email=f"day6-{suffix}@example.test", username=f"day6_{suffix}")
        db.add(user)
        await db.flush()
        account = GitHubAccount(
            user_id=user.id, github_id=uuid4().int % 2_000_000_000,
            github_username=f"github_{suffix}", access_token=f"test-{suffix}",
        )
        db.add(account)
        await db.flush()
        repository = Repository(
            github_account_id=account.id, github_id=uuid4().int % 2_000_000_000,
            name="app", full_name=f"acme-{suffix}/app", owner=f"acme-{suffix}",
            visibility="private", default_branch="main", html_url="https://example.test/repo",
        )
        db.add(repository)
        await db.flush()
        db.add(ProjectConfiguration(
            repository_id=repository.id, configured_branch="main",
            ai_analysis_enabled=True, automatic_issue_analysis_enabled=False,
            draft_pull_requests_enabled=False,
        ))
        issue = Issue(
            repository_id=repository.id, github_id=uuid4().int % 2_000_000_000,
            number=6, title="Persisted Day 6 issue", state="open",
            html_url="https://example.test/issue", labels=["bug"],
        )
        db.add(issue)
        await db.flush()
        analysis = IssueAnalysis(
            issue_id=issue.id, status="completed", model_used="mock",
            problem_summary="Summary", affected_areas=[], recommendations=[],
        )
        db.add(analysis)
        await db.flush()
        plan = EngineeringPlan(
            issue_id=issue.id, analysis_id=analysis.id, status="completed",
            approval_status="approved", model_used="mock", summary="Plan",
            tasks=[], testing_strategy=[],
        )
        db.add(plan)
        await db.flush()
        run = WorkflowRun(
            repository_id=repository.id, issue_id=issue.id, plan_id=plan.id,
            status="completed", stage_status={"coding": "completed"},
            tasks=[
                {"id": "T1", "status": "completed", "branch": "devpilot/legacy", "code_change": {"files": []}},
                {"id": "T2", "status": "failed"},
            ], context={}, errors=[],
        )
        db.add(run)
        await db.flush()
        service = NotificationService(db)
        await service.emit(
            user.id, event_key=f"workflow:{run.id}:completed", kind="workflow_completed",
            title="Workflow completed", message="Stored result", resource_url=f"/issues/{repository.id}/6/workflow",
        )
        await service.emit(
            user.id, event_key=f"workflow:{run.id}:completed", kind="workflow_completed",
            title="Workflow completed", message="Stored result", resource_url=f"/issues/{repository.id}/6/workflow",
        )
        await db.commit()
        return {
            "user_id": user.id, "repository_id": repository.id, "run_id": run.id,
            "token": create_access_token(str(user.id)),
        }


def _auth(seed):
    return {"Authorization": f"Bearer {seed['token']}"}


@pytest.mark.asyncio
async def test_dashboard_reports_settings_and_profile_use_owned_persisted_data(client: AsyncClient):
    owner = await _seed_application(suffix=uuid4().hex[:8])
    await _seed_application(suffix=uuid4().hex[:8])

    dashboard = await client.get("/api/v1/dashboard", headers=_auth(owner))
    assert dashboard.status_code == 200
    assert dashboard.json()["repository_count"] == 1
    assert dashboard.json()["open_issue_count"] == 1
    assert dashboard.json()["workflow_count"] == 1
    assert dashboard.json()["recent_workflows"][0]["code_changes"] == 1

    reports = await client.get("/api/v1/reports", params={"status": "coding_complete"}, headers=_auth(owner))
    assert reports.status_code == 200
    assert reports.json()["pagination"]["total_count"] == 1
    assert reports.json()["runs"][0]["failed_tasks"] == 1
    assert reports.json()["runs"][0]["repository_id"] == str(owner["repository_id"])
    assert reports.json()["successful_run_count"] == 0
    assert reports.json()["terminal_run_count"] == 0
    assert reports.json()["success_rate_percent"] is None
    assert reports.json()["failed_run_count"] == 1
    assert reports.json()["average_duration_seconds"] is None
    assert reports.json()["stage_counts"] == {"not_started": 1}
    assert reports.json()["trend"][0]["total"] == 1
    assert reports.json()["runs"][0]["validation_status"] is None

    searched = await client.get(
        "/api/v1/reports",
        params={"search": "Persisted Day 6", "sort_by": "issue", "sort_direction": "asc"},
        headers=_auth(owner),
    )
    assert searched.status_code == 200
    assert searched.json()["pagination"]["total_count"] == 1

    no_search_match = await client.get(
        "/api/v1/reports", params={"search": "does-not-exist"}, headers=_auth(owner)
    )
    assert no_search_match.status_code == 200
    assert no_search_match.json()["runs"] == []

    empty = await client.get("/api/v1/reports", params={"status": "failed"}, headers=_auth(owner))
    assert empty.status_code == 200 and empty.json()["runs"] == []

    invalid_dates = await client.get(
        "/api/v1/reports",
        params={"date_from": "2026-10-10", "date_to": "2026-10-01"},
        headers=_auth(owner),
    )
    assert invalid_dates.status_code == 400

    settings = await client.get("/api/v1/settings", headers=_auth(owner))
    assert settings.status_code == 200
    assert settings.json()["repositories"][0]["configured_branch"] == "main"
    assert settings.json()["repositories"][0]["automatic_issue_analysis_enabled"] is False
    assert settings.json()["repositories"][0]["workflow_notifications_enabled"] is True

    profile = await client.get("/api/v1/auth/me", headers=_auth(owner))
    assert profile.status_code == 200
    assert profile.json()["onboarding_completed"] is True


@pytest.mark.asyncio
async def test_notifications_are_deduplicated_persisted_and_owner_scoped(client: AsyncClient):
    owner = await _seed_application(suffix=uuid4().hex[:8])
    stranger = await _seed_application(suffix=uuid4().hex[:8])

    listed = await client.get("/api/v1/notifications", headers=_auth(owner))
    assert listed.status_code == 200
    assert listed.json()["pagination"]["total_count"] == 1
    assert listed.json()["unread_count"] == 1
    assert listed.json()["summary"] == {
        "total": 1,
        "unread": 1,
        "failures": 0,
        "approvals": 0,
        "categories": {"workflow": 1, "plan": 0, "publication": 0},
    }
    notification_id = listed.json()["notifications"][0]["id"]

    forbidden = await client.post(
        f"/api/v1/notifications/{notification_id}/read", headers=_auth(stranger)
    )
    assert forbidden.status_code == 404

    marked = await client.post(
        f"/api/v1/notifications/{notification_id}/read", headers=_auth(owner)
    )
    assert marked.status_code == 200 and marked.json()["is_read"] is True

    refreshed = await client.get("/api/v1/notifications", headers=_auth(owner))
    assert refreshed.json()["unread_count"] == 0
    assert refreshed.json()["summary"]["unread"] == 0
    assert refreshed.json()["notifications"][0]["read_at"] is not None


@pytest.mark.asyncio
async def test_notification_summary_and_supported_filters_use_owned_saved_kinds(client: AsyncClient):
    owner = await _seed_application(suffix=uuid4().hex[:8])
    stranger = await _seed_application(suffix=uuid4().hex[:8])

    async with AsyncSessionLocal() as db:
        service = NotificationService(db)
        await service.emit(
            owner["user_id"], event_key=f"notification:{uuid4()}:failure",
            kind="workflow_failed", title="Workflow failed", message="Saved failure",
            resource_url="/notifications",
        )
        await service.emit(
            owner["user_id"], event_key=f"notification:{uuid4()}:approval",
            kind="plan_approved", title="Plan approved", message="Saved approval",
            resource_url="/notifications",
        )
        await service.emit(
            owner["user_id"], event_key=f"notification:{uuid4()}:publication",
            kind="workflow_published", title="Draft published", message="Saved publication",
            resource_url="/notifications",
        )
        await db.commit()

    listed = await client.get("/api/v1/notifications", headers=_auth(owner))
    assert listed.status_code == 200
    assert listed.json()["summary"] == {
        "total": 4,
        "unread": 4,
        "failures": 1,
        "approvals": 1,
        "categories": {"workflow": 2, "plan": 1, "publication": 1},
    }

    publication = await client.get(
        "/api/v1/notifications", params={"category": "publication"}, headers=_auth(owner)
    )
    assert publication.status_code == 200
    assert publication.json()["pagination"]["total_count"] == 1
    assert [item["kind"] for item in publication.json()["notifications"]] == ["workflow_published"]
    assert publication.json()["summary"]["total"] == 4

    plan = await client.get(
        "/api/v1/notifications", params={"category": "plan"}, headers=_auth(owner)
    )
    assert plan.status_code == 200
    assert [item["kind"] for item in plan.json()["notifications"]] == ["plan_approved"]

    invalid_dates = await client.get(
        "/api/v1/notifications",
        params={"date_from": "2026-10-22", "date_to": "2026-10-01"},
        headers=_auth(owner),
    )
    assert invalid_dates.status_code == 400
    assert invalid_dates.json()["error"]["code"] == "NOTIFICATION_DATE_RANGE_INVALID"

    stranger_list = await client.get("/api/v1/notifications", headers=_auth(stranger))
    assert stranger_list.status_code == 200
    assert stranger_list.json()["summary"]["total"] == 1


@pytest.mark.asyncio
async def test_repository_notification_preference_controls_new_events(client: AsyncClient):
    owner = await _seed_application(suffix=uuid4().hex[:8])

    async with AsyncSessionLocal() as db:
        configuration = (await db.execute(
            select(ProjectConfiguration).where(
                ProjectConfiguration.repository_id == owner["repository_id"]
            )
        )).scalar_one()
        configuration.workflow_notifications_enabled = False
        await NotificationService(db).emit(
            owner["user_id"], event_key=f"preference:{uuid4()}:off",
            kind="workflow_completed", title="Suppressed", message="Suppressed",
            resource_url="/notifications", repository_id=owner["repository_id"],
        )
        await db.commit()

    disabled = await client.get("/api/v1/notifications", headers=_auth(owner))
    assert disabled.status_code == 200
    assert disabled.json()["pagination"]["total_count"] == 1

    async with AsyncSessionLocal() as db:
        configuration = (await db.execute(
            select(ProjectConfiguration).where(
                ProjectConfiguration.repository_id == owner["repository_id"]
            )
        )).scalar_one()
        configuration.workflow_notifications_enabled = True
        await NotificationService(db).emit(
            owner["user_id"], event_key=f"preference:{uuid4()}:on",
            kind="workflow_completed", title="Visible", message="Visible",
            resource_url="/notifications", repository_id=owner["repository_id"],
        )
        await db.commit()

    enabled = await client.get("/api/v1/notifications", headers=_auth(owner))
    assert enabled.status_code == 200
    assert enabled.json()["pagination"]["total_count"] == 2


@pytest.mark.asyncio
async def test_application_endpoints_require_authentication(client: AsyncClient):
    for path in ("/api/v1/dashboard", "/api/v1/profile/analytics", "/api/v1/reports", "/api/v1/notifications", "/api/v1/settings"):
        response = await client.get(path)
        assert response.status_code == 401
