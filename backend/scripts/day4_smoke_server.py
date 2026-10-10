"""Loopback-only deterministic browser fixture. Never imported by the production app.

Start from repo root with the backend venv; frontend uses VITE_API_URL=http://localhost:8014/api/v1.
Uses only devpilot_day4_20261009_test and Redis 13. No GitHub/LLM network calls.
"""
import asyncio
import os
from types import SimpleNamespace
from urllib.parse import urlencode

from verify_day4 import configure, migrate

target = configure()
os.environ["CORS_ORIGINS"] = "http://localhost:5174"
os.environ["FRONTEND_OAUTH_CALLBACK_URL"] = "http://localhost:5174/auth/github/callback"
migrate(target)
os.environ["REDIS_URL"] = os.environ["TEST_REDIS_URL"]

from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from app.main import app
from app.core.redis import redis_client
from app.database.session import AsyncSessionLocal, engine
from app.models.user import User
from app.models.repository import Repository
from app.models.project_configuration import ProjectConfiguration
from app.services.auth_service import AuthService
from app.services.oauth_handoff_service import OAuthHandoffService
from app.services import issue_analysis_service, engineering_plan_service
from app.services.github_account_client_service import GitHubAccountClientService
from app.tests.services.test_engineering_plan_service import _create_repo_issue_and_analysis
from app.tests.ai.agents.engineering_planner.test_main import _VALID_PLAN_PAYLOAD
from ai.llm.mock_client import MockLLMClient
from ai.llm.base import LLMGenerationError
from github.issues.fetcher import IssueFetcher

mode = "success"
seed = {}


class FixtureLLM(MockLLMClient):
    @property
    def model_name(self):
        return "deterministic-browser-fixture"

    async def generate_structured(self, *, response_model, **kwargs):
        await asyncio.sleep(.4)  # Makes loading/disabled behavior observable.
        if mode == "failure":
            raise LLMGenerationError("[fixture] AI provider unavailable. Please retry.")
        if mode == "malformed":
            return {"invalid": "fixture malformed output"}
        if "tasks" in response_model.model_fields:
            return response_model.model_validate(_VALID_PLAN_PAYLOAD)
        return response_model.model_validate({
            "problem_summary": "[fixture] Large file uploads fail before completion.",
            "possible_cause": "[fixture] A fixed-size buffer may be exhausted; source code has not been inspected.",
            "severity": "high", "affected_areas": ["Upload handling (unverified)"],
            "recommendations": ["Reproduce with a large file and inspect memory handling."], "confidence": .65,
        })


class NoNetworkGitHub:
    async def close(self):
        pass

    def __getattr__(self, name):
        raise RuntimeError("Live GitHub is disabled in the isolated browser fixture.")


async def fixture_comments(*args, **kwargs):
    return SimpleNamespace(comments=[{
        "id": 1, "body": "[fixture] Reproduced with a large upload; small files succeed.",
        "user": {"login": "fixture-reporter"}, "created_at": "2026-10-09T00:00:00Z",
    }], pagination=SimpleNamespace(has_next=False, has_previous=False, next=None, prev=None, first=None, last=None))


issue_analysis_service.get_llm_client = FixtureLLM
engineering_plan_service.get_llm_client = FixtureLLM
GitHubAccountClientService.create_client = staticmethod(lambda *args, **kwargs: NoNetworkGitHub())
IssueFetcher.list_issue_comments = fixture_comments


async def prepare():
    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.username == "day4_browser_fixture"))).scalar_one_or_none()
        if user is None:
            repo, issue, analysis = await _create_repo_issue_and_analysis(db)
            from app.models.github_account import GitHubAccount
            account = await db.get(GitHubAccount, repo.github_account_id)
            user = await db.get(User, account.user_id)
            user.username = "day4_browser_fixture"
            issue.title = "[fixture] Large file uploads fail before completion — deterministic review journey"
            issue.body = "[fixture] Uploading a large file fails. Small uploads succeed. No source files have been verified."
            issue.labels = ["bug", "priority:high"]
            issue.comments_count = 1
            db.add(ProjectConfiguration(repository_id=repo.id, configured_branch="main"))
            # The browser starts with no analysis so it exercises the whole journey.
            await db.delete(analysis)
            await db.commit()
        else:
            from app.models.github_account import GitHubAccount
            repo = (await db.execute(select(Repository).join(GitHubAccount).where(GitHubAccount.user_id == user.id))).scalar_one()
        seed.update(user_id=user.id, repository_id=repo.id)
    await engine.dispose()


@app.get("/__test__", response_class=HTMLResponse)
async def controls():
    return f"""<h1>Day 4 isolated fixture</h1><p>GitHub and AI are deterministic mocks. Current mode: {mode}.</p>
    <a href='/__test__/login'>Sign in as fixture user</a><br>
    <a href='http://localhost:5174/issues/{seed['repository_id']}/5'>Open fixture issue</a><br>
    <a href='/__test__/mode/success'>Success mode</a> · <a href='/__test__/mode/failure'>Provider failure mode</a> ·
    <a href='/__test__/mode/malformed'>Malformed output mode</a>"""


@app.get("/__test__/mode/{value}")
async def set_mode(value: str):
    global mode
    assert value in {"success", "failure", "malformed"}
    mode = value
    return RedirectResponse("/__test__")


@app.get("/__test__/login")
async def fixture_login():
    async with AsyncSessionLocal() as db:
        tokens = await AuthService(db).create_authentication_tokens(str(seed["user_id"]))
        code = await OAuthHandoffService(redis_client).create_handoff(**tokens.model_dump())
        await db.commit()
    return RedirectResponse("http://localhost:5174/auth/github/callback?" + urlencode({"code": code}))


if __name__ == "__main__":
    asyncio.run(prepare())
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8014, access_log=False)
