import pytest

from ai.agents.coding_agent import (
    CodeChangeResult,
    FileAction,
    FileModification,
    PatchValidator,
)


def test_sanitize_path_traversal():
    validator = PatchValidator()

    assert validator.sanitize_path("src/components/App.tsx") == "src/components/App.tsx"
    assert validator.sanitize_path("./src/utils/helpers.py") == "src/utils/helpers.py"

    with pytest.raises(ValueError, match="Path traversal detected"):
        validator.sanitize_path("../outside.py")

    with pytest.raises(ValueError, match="Path traversal detected"):
        validator.sanitize_path("src/../../outside.py")

    with pytest.raises(ValueError, match="Absolute path not allowed"):
        validator.sanitize_path("/etc/passwd")

    with pytest.raises(ValueError, match="Absolute Windows path not allowed"):
        validator.sanitize_path("C:\\Windows\\system32")


def test_reject_unrelated_file_outside_scope():
    validator = PatchValidator()
    change = CodeChangeResult(
        task_id="T1",
        summary="Modifies unrelated code",
        files=[
            FileModification(
                path="src/unrelated.py",
                action=FileAction.MODIFY,
                explanation="Random change",
                new_content="print('unrelated')\n",
            )
        ],
    )

    # Task only allowed src/allowed.py
    result = validator.validate_code_change(change, allowed_files=["src/allowed.py"])

    assert result.is_valid is False
    assert any("Unrelated file modification rejected" in err for err in result.errors)


def test_reject_protected_files_by_default():
    validator = PatchValidator()
    change = CodeChangeResult(
        task_id="T1",
        summary="Attempts to modify .env and package.json",
        files=[
            FileModification(
                path=".env",
                action=FileAction.MODIFY,
                explanation="Stole secrets",
                new_content="SECRET=123\n",
            ),
            FileModification(
                path="Dockerfile",
                action=FileAction.MODIFY,
                explanation="Changed container",
                new_content="FROM python:3.12\n",
            ),
        ],
    )

    result = validator.validate_code_change(change, allowed_files=[".env", "Dockerfile"])

    assert result.is_valid is False
    # .env is strictly forbidden
    assert any("security-sensitive" in err for err in result.errors)


def test_allow_protected_config_when_task_authorized():
    """User instruction 5: allow an explicitly task-authorized config/Dockerfile when task requires it."""
    validator = PatchValidator()
    change = CodeChangeResult(
        task_id="T2",
        summary="Update dockerfile base image",
        files=[
            FileModification(
                path="Dockerfile",
                action=FileAction.MODIFY,
                explanation="Updated python base image to 3.12-slim",
                new_content="FROM python:3.12-slim\nWORKDIR /app\n",
            )
        ],
    )

    # Authorized explicitly for this task
    result = validator.validate_code_change(
        change,
        allowed_files=["Dockerfile"],
        task_authorized_files=["Dockerfile"],
    )

    assert result.is_valid is True
    assert "Dockerfile" in result.validated_files


def test_reject_python_syntax_errors():
    validator = PatchValidator()
    change = CodeChangeResult(
        task_id="T1",
        summary="Syntax error test",
        files=[
            FileModification(
                path="src/bad.py",
                action=FileAction.MODIFY,
                explanation="Broken syntax",
                new_content="def invalid_syntax(:\n    pass\n",
            )
        ],
    )

    result = validator.validate_code_change(change, allowed_files=["src/bad.py"])

    assert result.is_valid is False
    assert any("Python syntax error" in err for err in result.errors)


def test_valid_code_change_passes():
    validator = PatchValidator()
    change = CodeChangeResult(
        task_id="T1",
        summary="Clean bugfix",
        files=[
            FileModification(
                path="src/service.py",
                action=FileAction.MODIFY,
                explanation="Proper input validation",
                new_content="def get_user(uid: int) -> dict:\n    if uid <= 0:\n        raise ValueError('Invalid user id')\n    return {'id': uid}\n",
            )
        ],
    )

    result = validator.validate_code_change(change, allowed_files=["src/service.py"])

    assert result.is_valid is True
    assert result.errors == []
    assert result.validated_files == ["src/service.py"]
