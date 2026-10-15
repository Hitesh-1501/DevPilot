"""Apply deterministic patches to disposable files; never execute their contents."""
import shutil
import subprocess

import pytest

from ai.agents.coding_agent import generate_unified_diff


@pytest.mark.parametrize("original, proposed", [
    (None, 'fun render() = "created"\n'),
    ('fun render() = "old"\n', 'fun render() = "new"\n'),
    ('fun render() = "removed"\n', None),
    ('keep\nold', 'keep\nnew'),
    ('fun ageMinutes(days: Long): Long {\n    val unused = 0\n    return days * 24\n}\n', 'fun ageMinutes(days: Long): Long {\n    require(days >= 0)\n    return days * 24 * 60\n}\n'),
    ("".join(f"line{i}\n" for i in range(30)), "".join(f"changed{i}\n" if i in {2, 25} else f"line{i}\n" for i in range(30))),
], ids=["create", "modify", "delete", "missing-final-newline", "kotlin-validation-replacement-deletion", "multiple-hunks"])
def test_saved_patch_format_applies_to_trusted_fixture(tmp_path, original, proposed):
    git = shutil.which("git")
    assert git, "Git is required to verify Git-style patch integrity"
    target = tmp_path / "sample.kt"
    if original is not None:
        target.write_bytes(original.encode())
    patch = generate_unified_diff("sample.kt", original, proposed)
    checked = subprocess.run([git, "-c", "core.autocrlf=false", "apply", "--no-index", "--check", "-"], input=patch.encode(), cwd=tmp_path, capture_output=True, timeout=5)
    assert checked.returncode == 0, checked.stderr.decode()
    applied = subprocess.run([git, "-c", "core.autocrlf=false", "apply", "--no-index", "-"], input=patch.encode(), cwd=tmp_path, capture_output=True, timeout=5)
    assert applied.returncode == 0, applied.stderr.decode()
    assert target.read_bytes() == proposed.encode() if proposed is not None else not target.exists()
