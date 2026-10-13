"""Loopback-only Day 9.1 publication reconciliation browser fixture.

Uses the dedicated Day 4 test database/Redis allocation and deterministic
GitHub responses. It never performs an external GitHub or AI request.
"""
import asyncio
import os
from urllib.parse import urlencode

from verify_day4 import configure, migrate

target = configure()
os.environ["CORS_ORIGINS"] = "http://localhost:5174"
os.environ["FRONTEND_OAUTH_CALLBACK_URL"] = "http://localhost:5174/auth/github/callback"
migrate(target)
os.environ["REDIS_URL"] = os.environ["TEST_REDIS_URL"]

from fastapi.responses import HTMLResponse, RedirectResponse
from httpx import ASGITransport, AsyncClient

from app.core.redis import redis_client
from app.database.session import AsyncSessionLocal, engine
from app.main import app
from app.models.github_account import GitHubAccount
from app.models.publication import WorkflowPublication
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository
from app.services.auth_service import AuthService
from app.services.github_account_client_service import GitHubAccountClientService
from app.services.oauth_handoff_service import OAuthHandoffService
from app.tests.ai.workflow.helpers import AUTH_FORM
from app.tests.api.test_publication_api import DeterministicGitHub, _completed_post_change, _draft
from app.tests.api.test_workflows_api import _auth
from github.utils.exceptions import GitHubConnectionError, GitHubNotFoundError

mode = "success"
seed: dict = {}
fixture: dict = {}


class BrowserGitHub(DeterministicGitHub):
    async def get(self, endpoint, *, params=None):
        if mode == "slow" and "/git/commits/" + "c" * 40 in endpoint:
            await asyncio.sleep(1.5)
        if mode == "timeout" and "/git/commits/" + "c" * 40 in endpoint:
            raise GitHubConnectionError("[fixture] GitHub request timed out.")
        if mode == "missing" and "/branches/" in endpoint:
            raise GitHubNotFoundError("[fixture] publication branch missing", status_code=404)
        if mode == "mismatch" and "/compare/" in endpoint:
            return {"files": [{"filename": AUTH_FORM}, {"filename": "unexpected.txt"}]}
        return await super().get(endpoint, params=params)


github = BrowserGitHub()
github.head = "c" * 40
github.pr = {
    "number": 42,
    "html_url": "https://github.com/acme/shop/pull/42",
    "head": {"sha": "c" * 40},
    "base": {"ref": "main"},
}
GitHubAccountClientService.create_client = staticmethod(lambda *args, **kwargs: github)


async def reset_publication(value: str) -> None:
    global mode
    mode = value
    async with AsyncSessionLocal() as db:
        row = await db.get(WorkflowPublication, fixture["publication_id"])
        row.status = "needs_reconciliation"
        row.commit_sha = None
        row.branch_sha = None
        row.pr_number = None
        row.pr_url = None
        row.error_code = "PUBLICATION_RECONCILIATION_REQUIRED"
        row.error_message = "[fixture] Remote publication outcome requires verification."
        row.remote_state = {}
        await db.commit()


async def prepare():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        seeded, run = await _completed_post_change(client)
        url = f"/api/v1/workflows/{run['id']}/publication"
        review = await client.put(
            f"{url}/review",
            json={"decision": "approved", "rationale": "The deterministic browser proposal is bounded."},
            headers=_auth(seeded),
        )
        assert review.status_code == 200, review.text
        draft = await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seeded))
        assert draft.status_code == 200, draft.text
        prepared = await client.post(
            f"{url}/prepare",
            json={"commit_message": "Guard authentication handling"},
            headers=_auth(seeded),
        )
        assert prepared.status_code == 200, prepared.text
        publication = prepared.json()["publication"]
        async with AsyncSessionLocal() as db:
            repository = await db.get(Repository, seeded["repository"])
            account = await db.get(GitHubAccount, repository.github_account_id)
            db.add(ProjectConfiguration(
                repository_id=repository.id,
                configured_branch=repository.default_branch,
            ))
            await db.commit()
        seed.update(seeded, user_id=account.user_id)
        fixture.update(
            run_id=run["id"], publication_id=publication["id"],
            repository_id=str(seeded["repository"]), approval_digest=publication["approval_digest"],
        )
    await reset_publication("success")
    await engine.dispose()


@app.get("/__test__", response_class=HTMLResponse)
async def controls():
    workflow = f"http://localhost:5174/issues/{fixture['repository_id']}/5/workflow?runId={fixture['run_id']}"
    return f"""<h1>Day 9.1 isolated fixture</h1>
    <p>Deterministic GitHub only. Current mode: {mode}.</p>
    <a href='/__test__/login'>Sign in</a><br><a href='{workflow}'>Open workflow</a><br>
    <a href='/__test__/mode/success'>Success</a> · <a href='/__test__/mode/slow'>Slow success</a> ·
    <a href='/__test__/mode/missing'>Missing branch</a> · <a href='/__test__/mode/mismatch'>Mismatched files</a> ·
    <a href='/__test__/mode/timeout'>Timeout</a>"""


@app.get("/__test__/mode/{value}")
async def set_mode(value: str):
    assert value in {"success", "slow", "missing", "mismatch", "timeout"}
    await reset_publication(value)
    return RedirectResponse("/__test__")


@app.get("/__test__/login")
async def fixture_login():
    async with AsyncSessionLocal() as db:
        tokens = await AuthService(db).create_authentication_tokens(str(seed["user_id"]))
        code = await OAuthHandoffService(redis_client).create_handoff(**tokens.model_dump())
        await db.commit()
    return RedirectResponse(
        "http://localhost:5174/auth/github/callback?" + urlencode({"code": code})
    )


if __name__ == "__main__":
    asyncio.run(prepare())
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8014, access_log=False)
