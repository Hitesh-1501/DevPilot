import pytest
from ai.agents.coding_agent import (
    CodingAgent,
    CodeChangeResult,
    FileAction,
    FileModification,
    PatchValidationResult,
    generate_unified_diff,
)
from ai.llm.mock_client import MockLLMClient


def test_file_modification_schema_validation():
    mod = FileModification(
        path="src/utils/helpers.py",
        action=FileAction.MODIFY,
        explanation="Add null check to helper function",
        new_content="def helper(x):\n    if x is None:\n        return ''\n    return str(x)\n",
        original_content="def helper(x):\n    return str(x)\n",
    )
    assert mod.path == "src/utils/helpers.py"
    assert mod.action == FileAction.MODIFY
    assert mod.new_content is not None
    assert mod.patch is None


def test_code_change_result_schema_validation():
    result = CodeChangeResult(
        task_id="T1",
        summary="Fixed edge case in helper function",
        files=[
            FileModification(
                path="src/utils/helpers.py",
                action=FileAction.MODIFY,
                explanation="Added input guard",
                new_content="def helper(): pass\n",
            )
        ],
        risk_notes="Low risk change",
        dependencies_added=[],
    )
    assert result.task_id == "T1"
    assert len(result.files) == 1
    assert result.files[0].path == "src/utils/helpers.py"


def test_patch_validation_result_schema():
    p_valid = PatchValidationResult(is_valid=True, validated_files=["src/a.py"])
    assert p_valid.is_valid is True
    assert p_valid.errors == []

    p_invalid = PatchValidationResult(
        is_valid=False,
        errors=["Path traversal detected: ../secret.txt"],
    )
    assert p_invalid.is_valid is False
    assert len(p_invalid.errors) == 1


def test_generate_unified_diff():
    original = "line 1\nline 2\n"
    modified = "line 1\nline 2 modified\n"
    diff = generate_unified_diff("test.txt", original, modified)

    assert "--- a/test.txt" in diff
    assert "+++ b/test.txt" in diff
    assert "-line 2" in diff
    assert "+line 2 modified" in diff


@pytest.mark.asyncio
async def test_coding_agent_with_mock_client():
    agent = CodingAgent(MockLLMClient())
    assert agent.model_name == "mock"

    context = {
        "repository": {"full_name": "owner/repo", "language": "Python", "default_branch": "main"},
        "issue": {"number": 42, "title": "Fix crash on empty input"},
        "task": {
            "id": "task-42",
            "title": "Fix crash in helpers",
            "description": "Handle empty inputs gracefully",
            "expected_outcome": "Returns empty string on None",
            "related_files": ["src/example.py"],
        },
        "files": [
            {
                "path": "src/example.py",
                "role": "Helper module",
                "reason": "Contains helper function",
                "content": "# original\n",
            }
        ],
    }

    result = await agent.generate_code_change(context)

    assert isinstance(result, CodeChangeResult)
    assert result.task_id == "task-42"
    assert len(result.files) > 0
    # Unified diff should have been enriched
    assert result.files[0].patch is not None
    assert "+++ b/src/example.py" in result.files[0].patch
