import pytest

from ai.agents.coding_agent import CodingAgent, CodeChangeResult, generate_unified_diff
from ai.llm.base import LLMClient, LLMGenerationError


class CodingLLM(LLMClient):
    def __init__(self, payload): self.payload = payload
    @property
    def model_name(self): return "deterministic-coding"
    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        return response_model.model_validate(self.payload)


def payload(**overrides):
    value = {
        "task_id": "T1", "summary": "Update the helper.",
        "files": [{"path": "src/helper.py", "action": "modify", "explanation": "Handle empty input.",
                   "new_content": "def helper(value):\n    return value or ''\n", "patch": None, "original_content": None}],
        "risk_notes": "Review callers.", "dependencies_added": [],
        "requirement_evidence": [{"requirement": "Handle empty input", "paths": ["src/helper.py"], "explanation": "Return an empty string when the input is missing."}],
    }
    value.update(overrides)
    return value


def context():
    return {"repository": {"full_name": "acme/app", "default_branch": "main"},
            "source_revision": "a" * 40, "issue": {"number": 1, "title": "Crash"},
            "task": {"id": "T1", "title": "Fix helper", "description": "Handle empty input",
                     "expected_outcome": "No crash", "related_files": ["src/helper.py"]},
            "files": [{"path": "src/helper.py", "role": "helper", "reason": "target",
                       "content": "def helper(value):\n    return value\n"}]}


@pytest.mark.asyncio
async def test_agent_derives_diff_from_trusted_original():
    result = await CodingAgent(CodingLLM(payload())).generate_code_change(context())
    assert result.files[0].original_content == "def helper(value):\n    return value\n"
    assert result.files[0].patch == generate_unified_diff(
        "src/helper.py", result.files[0].original_content, result.files[0].new_content)


@pytest.mark.asyncio
async def test_agent_rejects_wrong_task_and_untrusted_original():
    with pytest.raises(LLMGenerationError, match="different task"):
        await CodingAgent(CodingLLM(payload(task_id="T2"))).generate_code_change(context())
    bad = payload()
    bad["files"][0]["original_content"] = "invented"
    with pytest.raises(LLMGenerationError, match="does not match"):
        await CodingAgent(CodingLLM(bad)).generate_code_change(context())


@pytest.mark.asyncio
async def test_agent_rejects_inconsistent_model_patch_and_missing_original():
    bad = payload()
    bad["files"][0]["patch"] = "fake diff"
    with pytest.raises(LLMGenerationError, match="inconsistent"):
        await CodingAgent(CodingLLM(bad)).generate_code_change(context())
    missing = context(); missing["files"] = []
    with pytest.raises(LLMGenerationError, match="trusted original"):
        await CodingAgent(CodingLLM(payload())).generate_code_change(missing)


def test_structured_contract_rejects_extra_fields():
    with pytest.raises(Exception):
        CodeChangeResult.model_validate({**payload(), "unexpected": True})


def test_unified_diff_preserves_removals_context_and_missing_final_newlines():
    diff = generate_unified_diff("src/helper.py", "keep\nold", "keep\nnew")
    assert " keep\n-old\n\\ No newline at end of file\n+new\n\\ No newline at end of file\n" in diff
    assert diff.startswith("--- a/src/helper.py\n+++ b/src/helper.py\n@@")


@pytest.mark.asyncio
async def test_agent_can_create_an_explicit_context_file():
    create = payload()
    create["files"] = [{
        "path": "devpilot-publication-smoke.md", "action": "create",
        "explanation": "Add the approved smoke marker.",
        "new_content": "# DevPilot publication smoke test\n",
        "patch": None, "original_content": None,
    }]
    create_context = context()
    create_context["task"]["type"] = "documentation"
    create_context["task"]["description"] = "Add the approved Markdown smoke marker."
    create["requirement_evidence"] = [{"requirement": "Add the approved Markdown smoke marker.", "paths": ["devpilot-publication-smoke.md"], "explanation": "Add the requested Markdown marker."}]
    create_context["task"]["related_files"] = ["devpilot-publication-smoke.md"]
    create_context["files"] = [{
        "path": "devpilot-publication-smoke.md", "role": "human-approved new file",
        "reason": "Approved plan scope", "content": None, "authorized_create": True,
    }]

    result = await CodingAgent(CodingLLM(create)).generate_code_change(create_context)

    assert result.files[0].original_content is None
    assert result.files[0].patch.startswith("--- /dev/null\n+++ b/devpilot-publication-smoke.md\n")
