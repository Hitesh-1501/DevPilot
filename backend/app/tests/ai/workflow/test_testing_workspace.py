from copy import deepcopy

import pytest

from ai.agents.coding_agent import CodeChangeResult, generate_unified_diff
from ai.agents.testing_agent import (
    TestingWorkspaceError,
    materialize_testing_workspace,
    proposal_digest,
)


def _change(task_id, path, action, original, proposed):
    return CodeChangeResult.model_validate({
        "task_id": task_id,
        "summary": f"{action} {path}",
        "files": [{
            "path": path,
            "action": action,
            "explanation": "Deterministic fixture",
            "original_content": original,
            "new_content": proposed,
            "patch": generate_unified_diff(path, original, proposed),
        }],
    }).model_dump(mode="json")


def test_materializes_create_modify_delete_in_saved_order():
    changes = [
        _change("T1", "src/app.py", "modify", "value = 1\n", "value = 2\n"),
        _change("T2", "tests/test_app.py", "create", None, "def test_value():\n    assert True\n"),
        _change("T3", "src/old.py", "delete", "legacy = True\n", None),
    ]
    result = materialize_testing_workspace(
        changes,
        pinned_files={"src/app.py": "value = 1\n", "src/old.py": "legacy = True\n"},
        authorized_paths={"src/app.py", "src/old.py", "tests/test_app.py"},
        expected_digests={change["task_id"]: proposal_digest(change) for change in changes},
        dependencies_by_task={"T1": set(), "T2": {"T1"}, "T3": {"T1", "T2"}},
        source_revision="a" * 40,
    )

    assert result.files == {
        "src/app.py": "value = 2\n",
        "tests/test_app.py": "def test_value():\n    assert True\n",
    }
    assert result.changed_files == ["src/app.py", "tests/test_app.py", "src/old.py"]
    assert len(result.digest) == 64


def test_dependent_change_uses_prior_proposal_as_its_trusted_baseline():
    first = _change("T1", "src/app.py", "modify", "value = 1\n", "value = 2\n")
    second = _change("T2", "src/app.py", "modify", "value = 2\n", "value = 3\n")

    result = materialize_testing_workspace(
        [first, second],
        pinned_files={"src/app.py": "value = 1\n"},
        authorized_paths={"src/app.py"},
        expected_digests={"T1": proposal_digest(first), "T2": proposal_digest(second)},
        dependencies_by_task={"T1": set(), "T2": {"T1"}},
        source_revision="b" * 40,
    )

    assert result.files["src/app.py"] == "value = 3\n"


@pytest.mark.parametrize("failure", ["digest", "baseline", "scope"])
def test_rejects_changed_digest_baseline_and_unauthorized_scope(failure):
    change = _change("T1", "src/app.py", "modify", "value = 1\n", "value = 2\n")
    pinned = {"src/app.py": "value = 1\n"}
    paths = {"src/app.py"}
    digests = {"T1": proposal_digest(change)}
    if failure == "digest":
        changed = deepcopy(change)
        changed["summary"] = "tampered"
        change = changed
    elif failure == "baseline":
        pinned["src/app.py"] = "value = 9\n"
    else:
        paths = {"src/other.py"}

    with pytest.raises(TestingWorkspaceError):
        materialize_testing_workspace(
            [change],
            pinned_files=pinned,
            authorized_paths=paths,
            expected_digests=digests,
            dependencies_by_task={"T1": set()},
            source_revision="c" * 40,
        )


def test_rejects_overlapping_independent_task_proposals():
    first = _change("T1", "src/app.py", "modify", "value = 1\n", "value = 2\n")
    second = _change("T2", "src/app.py", "modify", "value = 2\n", "value = 3\n")

    with pytest.raises(TestingWorkspaceError, match="without a saved dependency order"):
        materialize_testing_workspace(
            [first, second],
            pinned_files={"src/app.py": "value = 1\n"},
            authorized_paths={"src/app.py"},
            expected_digests={"T1": proposal_digest(first), "T2": proposal_digest(second)},
            dependencies_by_task={"T1": set(), "T2": set()},
            source_revision="d" * 40,
        )
