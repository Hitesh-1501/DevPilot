import pytest

from ai.agents.coding_agent import CodeChangeResult, PatchValidator, generate_unified_diff


def change(path="src/helper.py", action="modify", original="x = 1\n", proposed="x = 2\n", **extra):
    patch = generate_unified_diff(path, original, None if action == "delete" else proposed)
    return CodeChangeResult.model_validate({
        "task_id": extra.pop("task_id", "T1"), "summary": "Change helper",
        "files": [{"path": path, "action": action, "explanation": "Required change",
                   "new_content": None if action == "delete" else proposed,
                   "original_content": original, "patch": patch}],
        "risk_notes": None, "dependencies_added": extra.pop("dependencies_added", []), **extra,
    })


def validate(value, **kwargs):
    return PatchValidator().validate_code_change(
        value, expected_task_id="T1", allowed_files={"src/helper.py"},
        trusted_originals={"src/helper.py": "x = 1\n"}, **kwargs)


@pytest.mark.parametrize("path", ["../secret.py", "/tmp/x.py", "C:/x.py", "src\\x.py", "src/%2e%2e/x.py"])
def test_rejects_unsafe_paths(path):
    result = PatchValidator().validate_code_change(
        change(path=path), expected_task_id="T1", allowed_files={path}, trusted_originals={path: "x = 1\n"})
    assert not result.is_valid


@pytest.mark.parametrize("path", [".env", "src/.env.local", "nested/.git/config", "x/.github/workflows/a.yml", "x/.ssh/key", "x/.aws/credentials"])
def test_rejects_protected_paths_at_every_depth(path):
    result = PatchValidator().validate_code_change(
        change(path=path), expected_task_id="T1", allowed_files={path}, trusted_originals={path: "x = 1\n"})
    assert not result.is_valid


def test_rejects_scope_create_duplicate_original_diff_and_syntax_failures():
    assert not validate(change(path="src/other.py")).is_valid
    created = change(action="create", original=None, proposed="x = 1\n")
    assert not validate(created).is_valid
    wrong_original = change(original="invented\n")
    assert not validate(wrong_original).is_valid
    bad_diff = change(); bad_diff.files[0].patch = "fake"
    assert not validate(bad_diff).is_valid
    bad_syntax = change(proposed="def broken(:\n")
    assert not validate(bad_syntax).is_valid


def test_rejects_duplicate_paths_wrong_task_and_dependency_claims():
    duplicate = change(); duplicate.files.append(duplicate.files[0].model_copy())
    assert not validate(duplicate).is_valid
    assert not validate(change(task_id="T2")).is_valid
    assert not validate(change(dependencies_added=["new-package"])).is_valid


def test_valid_modify_and_delete_pass():
    assert validate(change()).is_valid
    assert validate(change(action="delete", proposed=None)).is_valid


def test_legacy_delete_header_requires_exact_trusted_removals():
    legacy = change(action="delete", proposed=None)
    legacy.files[0].patch = legacy.files[0].patch.replace("+++ /dev/null", "+++ b/src/helper.py")
    assert validate(legacy).is_valid
    legacy.files[0].patch = legacy.files[0].patch.replace("-x = 1", "-x = 9")
    assert not validate(legacy).is_valid


def test_empty_file_edges_require_a_real_diff():
    from_empty = change(original="", proposed="x = 1\n")
    result = PatchValidator().validate_code_change(
        from_empty, expected_task_id="T1", allowed_files={"src/helper.py"},
        trusted_originals={"src/helper.py": ""},
    )
    assert result.is_valid

    empty_create = change(action="create", original=None, proposed="")
    result = PatchValidator().validate_code_change(
        empty_create, expected_task_id="T1", allowed_files={"src/helper.py"},
        trusted_originals={}, authorized_create_files={"src/helper.py"},
    )
    assert not result.is_valid
    assert "diff" in " ".join(result.errors)


def test_rejects_malformed_xml_content():
    original = '<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android" />\n'
    change = CodeChangeResult.model_validate({
        "task_id": "T1",
        "summary": "Update the approved layout.",
        "files": [{
            "path": "res/layout/main.xml",
            "action": "modify",
            "explanation": "Add the required view.",
            "original_content": original,
            "new_content": "<LinearLayout><TextView></LinearLayout>",
            "patch": generate_unified_diff(
                "res/layout/main.xml",
                original,
                "<LinearLayout><TextView></LinearLayout>",
            ),
        }],
        "requirement_evidence": [{
            "requirement": "Update layout",
            "paths": ["res/layout/main.xml"],
            "explanation": "Updates the approved layout.",
        }],
    })
    result = PatchValidator().validate_code_change(
        change,
        expected_task_id="T1",
        allowed_files={"res/layout/main.xml"},
        trusted_originals={"res/layout/main.xml": original},
    )
    assert not result.is_valid
    assert any("Invalid supported syntax" in error for error in result.errors)


def test_explicit_create_scope_is_supported_but_configuration_is_still_protected():
    created = change(path="src/new_helper.py", action="create", original=None, proposed="x = 1\n")
    result = PatchValidator().validate_code_change(
        created, expected_task_id="T1", allowed_files={"src/new_helper.py"}, trusted_originals={},
        authorized_create_files={"src/new_helper.py"})
    assert result.is_valid
    config = change(path="package.json", original="{}", proposed='{"x": 1}')
    result = PatchValidator().validate_code_change(
        config, expected_task_id="T1", allowed_files={"package.json"}, trusted_originals={"package.json": "{}"})
    assert not result.is_valid
