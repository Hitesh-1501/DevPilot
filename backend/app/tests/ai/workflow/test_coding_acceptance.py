import pytest

from ai.agents.coding_agent import CodingAgent
from ai.agents.coding_agent.acceptance import CodingAcceptanceError
from app.tests.ai.workflow.test_coding_agent_contracts import CodingLLM, context, payload


@pytest.mark.asyncio
@pytest.mark.parametrize("new_content", [
    "# Guard missing values\ndef helper(value):\n    return value\n",
    'def helper(value):\n    """Handle missing values."""\n    return value\n',
    "def helper(value):\n\n    return value\n",
])
async def test_functional_task_rejects_comments_docstrings_and_whitespace(new_content):
    output = payload()
    output["files"][0]["new_content"] = new_content
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(context())
    assert caught.value.code == "PROPOSAL_NON_IMPLEMENTATION"


@pytest.mark.asyncio
async def test_documentation_task_can_change_comments():
    inputs = context()
    inputs["task"]["type"] = "documentation"
    inputs["task"]["title"] = "Document helper input"
    output = payload()
    output["files"][0]["new_content"] = "# Handle empty input\n" + inputs["files"][0]["content"]
    result = await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert result.outcome == "proposal"


@pytest.mark.asyncio
async def test_kotlin_comment_only_is_rejected_but_string_behavior_changes_are_not_comments():
    inputs = context()
    inputs["task"]["type"] = "frontend"
    inputs["files"][0].update(path="MainActivity.kt", content='val label = "https://old"\n')
    output = payload()
    output["files"][0].update(path="MainActivity.kt", new_content='/* nested /* note */ comment */\nval label = "https://old"\n')
    output["requirement_evidence"][0]["paths"] = ["MainActivity.kt"]
    with pytest.raises(CodingAcceptanceError, match="substantive"):
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    output["files"][0]["new_content"] = 'val label = "https://new"\n'
    assert (await CodingAgent(CodingLLM(output)).generate_code_change(inputs)).files


@pytest.mark.asyncio
async def test_inspection_does_not_call_provider_or_force_a_file_change():
    inputs = context()
    inputs["task"].update(title="Inspect repository structure", type="other")
    class NoCall(CodingLLM):
        async def generate_structured(self, **kwargs):
            pytest.fail("Inspection must not invoke generation")
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(NoCall(payload())).generate_code_change(inputs)
    assert caught.value.code == "NON_CODE_TASK_UNSUPPORTED" and caught.value.blocked


@pytest.mark.asyncio
async def test_missing_ui_specifications_can_return_clarification_without_changes():
    inputs = context()
    inputs["task"].update(title="Redesign the UI", description="Update the layout based on specifications that are not available.", type="frontend")
    output = payload(outcome="clarification_required", clarification_reason="missing_requirements", files=[], requirement_evidence=[])
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert caught.value.code == "TASK_CLARIFICATION_REQUIRED" and caught.value.blocked


@pytest.mark.asyncio
@pytest.mark.parametrize("task", [
    {"title": "Clarify modern UI redesign requirements and wireframes", "description": "Request acceptance criteria before making changes.", "type": "documentation"},
    {"title": "Redesign the UI", "description": "Improve the UI.", "type": "frontend"},
])
async def test_obvious_missing_requirements_block_even_if_mislabeled_documentation(task):
    inputs = context()
    inputs["task"].update(task)
    class NoCall(CodingLLM):
        async def generate_structured(self, **kwargs):
            pytest.fail("Missing requirements must not spend provider credits")
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(NoCall(payload())).generate_code_change(inputs)
    assert caught.value.blocked


@pytest.mark.asyncio
async def test_unrelated_evidence_and_missing_evidence_are_rejected():
    for evidence, code in [([], "PROPOSAL_EVIDENCE_MISSING"), ([{"requirement": "Invented requirement", "paths": ["src/helper.py"], "explanation": "Unrelated work"}], "PROPOSAL_EVIDENCE_INVALID")]:
        with pytest.raises(CodingAcceptanceError) as caught:
            await CodingAgent(CodingLLM(payload(requirement_evidence=evidence))).generate_code_change(context())
        assert caught.value.code == code


@pytest.mark.asyncio
async def test_functional_task_cannot_substitute_a_documentation_file():
    inputs = context()
    inputs["files"][0].update(path="README.md", content="# Existing documentation\n")
    output = payload()
    output["files"][0].update(path="README.md", new_content="# New documentation about a planned fix\n")
    output["requirement_evidence"][0]["paths"] = ["README.md"]
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert caught.value.code == "PROPOSAL_NON_IMPLEMENTATION"


@pytest.mark.asyncio
async def test_generated_proposal_cannot_claim_tests_were_executed():
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(payload(summary="All tests passed."))).generate_code_change(context())
    assert caught.value.code == "PROPOSAL_UNSUPPORTED_TEST_CLAIM"


@pytest.mark.asyncio
async def test_kotlin_import_only_does_not_satisfy_functional_task():
    inputs = context()
    inputs["files"][0].update(path="MainActivity.kt", content="package app\nfun minutes(days: Long) = days * 24\n")
    output = payload()
    output["files"][0].update(path="MainActivity.kt", new_content="package app\nimport java.time.LocalDate\nfun minutes(days: Long) = days * 24\n")
    output["requirement_evidence"][0]["paths"] = ["MainActivity.kt"]
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert caught.value.code == "PROPOSAL_NON_IMPLEMENTATION"


@pytest.mark.asyncio
@pytest.mark.parametrize("path,original,commented,changed", [
    ("src/view.ts", "export const minutes = (days: number) => days * 24;\n", "// Convert days\nexport const minutes = (days: number) => days * 24;\n", "export const minutes = (days: number) => days * 24 * 60;\n"),
    ("res/layout/view.xml", '<TextView text="Hours" />\n', '<!-- Convert label -->\n<TextView text="Hours" />\n', '<TextView text="Minutes" />\n'),
])
async def test_typescript_and_xml_reject_filler_but_accept_source_changes(path, original, commented, changed):
    inputs = context()
    inputs["task"]["type"] = "frontend"
    inputs["files"][0].update(path=path, content=original)
    output = payload()
    output["files"][0].update(path=path, new_content=commented)
    output["requirement_evidence"][0]["paths"] = [path]
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert caught.value.code == "PROPOSAL_NON_IMPLEMENTATION"
    output["files"][0]["new_content"] = changed
    assert (await CodingAgent(CodingLLM(output)).generate_code_change(inputs)).files


@pytest.mark.asyncio
async def test_valid_source_change_cannot_mask_a_second_comment_only_source_edit():
    inputs = context()
    inputs["files"].append({"path": "src/other.py", "content": "def other():\n    return 1\n"})
    output = payload()
    output["files"].append({"path": "src/other.py", "action": "modify", "explanation": "Filler", "new_content": "# Filler comment\ndef other():\n    return 1\n"})
    output["requirement_evidence"][0]["paths"].append("src/other.py")
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert caught.value.code == "PROPOSAL_NON_IMPLEMENTATION"


@pytest.mark.asyncio
@pytest.mark.parametrize("path,original,proposed", [
    ("MainActivity.kt", 'val label = "Age in minutes"\n', 'val label = "Age  in minutes"\n'),
    ("src/view.ts", 'export const label = "Age in minutes";\n', 'export const label = "Age  in minutes";\n'),
    ("res/layout/view.xml", '<TextView text="Age in minutes" />\n', '<TextView text="Age  in minutes" />\n'),
    ("src/helper.py", 'def helper():\n    return "Age in minutes"\n', 'def helper():\n    return "Age  in minutes"\n'),
    ("src/helper.py", 'def helper(value):\n    if value:\n        return 1\n    return 0\n', 'def helper(value):\n    if value:\n        return 1\n        return 0\n'),
])
async def test_significant_string_whitespace_and_python_indentation_are_not_filler(path, original, proposed):
    inputs = context()
    inputs["files"][0].update(path=path, content=original)
    output = payload()
    output["files"][0].update(path=path, new_content=proposed)
    output["requirement_evidence"][0]["paths"] = [path]
    result = await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert result.files[0].original_content == original
    assert result.files[0].new_content == proposed


@pytest.mark.asyncio
async def test_documentation_whitespace_only_still_rejected():
    inputs = context()
    inputs["task"].update(type="documentation", title="Document helper input")
    output = payload()
    output["files"][0]["new_content"] = "\n" + inputs["files"][0]["content"]
    with pytest.raises(CodingAcceptanceError) as caught:
        await CodingAgent(CodingLLM(output)).generate_code_change(inputs)
    assert caught.value.code == "PROPOSAL_NON_IMPLEMENTATION"
