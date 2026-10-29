from datetime import datetime, timezone
from types import SimpleNamespace
import uuid
import pytest

from app.services.publication_service import PublicationLifecycleError, PublicationService
from app.services.source_identity_service import SourceIdentityError, SourceIdentityService
from github.publication import GitHubPublisher
from github.utils.exceptions import GitHubNotFoundError


def repository(default_branch: str = "main") -> SimpleNamespace:
    return SimpleNamespace(
        id="repository-id", owner="acme", name="app", default_branch=default_branch
    )


def run_immediate(coroutine):
    """Drive an async unit that only awaits deterministic in-memory fakes."""

    try:
        coroutine.send(None)
    except StopIteration as completed:
        return completed.value
    raise AssertionError("The unit test unexpectedly attempted asynchronous I/O")


class ConfigurationLookup:
    def __init__(self, configuration):
        self.configuration = configuration

    async def get_by_repository_id(self, _repository_id):
        return self.configuration


class RefClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.paths: list[str] = []

    async def get(self, path):
        self.paths.append(path)
        if self.error:
            raise self.error
        if isinstance(self.response, list):
            return self.response.pop(0)
        return self.response


def source_service(configuration) -> SourceIdentityService:
    service = SourceIdentityService.__new__(SourceIdentityService)
    service.configurations = ConfigurationLookup(configuration)
    return service


def test_configured_branch_is_authoritative_for_new_source_identity():
    service = source_service(SimpleNamespace(configured_branch="develop"))
    client = RefClient(response={"object": {"sha": "d" * 40}})

    identity = run_immediate(service.resolve(repository(), client))

    assert identity.branch == "develop"
    assert identity.revision == "d" * 40
    assert identity.configured is True
    assert "/git/ref/heads/develop" in client.paths[0]


def test_default_branch_is_used_only_when_configuration_is_absent():
    service = source_service(None)
    client = RefClient(response={"object": {"sha": "a" * 40}})

    identity = run_immediate(service.resolve(repository(), client))

    assert identity.branch == "main"
    assert identity.configured is False


def test_legacy_blank_configuration_uses_the_documented_default_fallback():
    service = source_service(SimpleNamespace(configured_branch="  "))
    client = RefClient(response={"object": {"sha": "a" * 40}})

    identity = run_immediate(service.resolve(repository(), client))

    assert identity.branch == "main"
    assert identity.configured is False


def test_missing_configured_branch_fails_without_default_substitution():
    service = source_service(SimpleNamespace(configured_branch="deleted"))
    client = RefClient(error=GitHubNotFoundError("missing"))

    with pytest.raises(SourceIdentityError, match="Configured branch 'deleted'"):
        run_immediate(service.resolve(repository(), client))

    assert len(client.paths) == 1


def test_publication_requires_explicit_historical_branch_and_revision():
    run = SimpleNamespace(context={"source_revision": "a" * 40})
    with pytest.raises(PublicationLifecycleError) as captured:
        PublicationService._source_identity(run)
    assert captured.value.code == "PUBLICATION_SOURCE_IDENTITY_MISSING"


def test_publication_uses_saved_run_identity_not_current_repository_default():
    run = SimpleNamespace(
        context={"source_branch": "develop", "source_revision": "d" * 40},
        repository=SimpleNamespace(default_branch="main"),
    )
    assert PublicationService._source_identity(run) == ("develop", "d" * 40)


def test_publication_approval_binding_includes_complete_testing_evidence_digest():
    service = PublicationService.__new__(PublicationService)
    run = SimpleNamespace(
        id=uuid.uuid4(),
        context={"source_branch": "develop", "source_revision": "d" * 40},
        repository=SimpleNamespace(full_name="acme/app"),
    )
    draft = SimpleNamespace(version=2)
    review = SimpleNamespace(
        id=uuid.uuid4(),
        decision="approved",
        rationale="Evidence reviewed.",
        updated_at=datetime(2026, 10, 27, tzinfo=timezone.utc),
    )

    common = {
        "proposal_digest": "p" * 64,
        "draft": draft,
        "review": review,
        "head_branch": "devpilot/issue-7-publication",
        "commit_message": "Apply approved proposal",
        "testing_status": "passed",
    }
    first = service._approval_binding(
        run,
        **common,
        testing_evidence_digest=service._digest({"status": "passed", "image": "sha256:" + "a" * 64}),
    )
    changed = service._approval_binding(
        run,
        **common,
        testing_evidence_digest=service._digest({"status": "passed", "image": "sha256:" + "b" * 64}),
    )

    assert first["base_branch"] == "develop"
    assert first["base_sha"] == "d" * 40
    assert service._digest(first) != service._digest(changed)


def test_publication_readiness_verifies_the_saved_non_default_base_branch():
    client = RefClient(response=[
        {"default_branch": "main", "permissions": {"push": True}},
        {"object": {"sha": "d" * 40}},
    ])

    run_immediate(GitHubPublisher(client).verify_readiness(
        "acme", "app",
        base_branch="develop",
        base_sha="d" * 40,
        head_branch="devpilot/issue-7-publication",
    ))

    assert client.paths[1].endswith("/git/ref/heads/develop")
