import pytest

from ai.execution.docker_runner import DockerExecutionError, DockerTestRunner, _summary_count


def test_allowlist_accepts_exact_javascript_and_typescript_commands():
    artifacts = {
        "src/app.js": "export const value = 1;\n",
        "src/app.ts": "export const value: number = 1;\n",
        "tsconfig.json": '{"compilerOptions":{"strict":true}}',
    }
    DockerTestRunner._validate_command(["node", "--check", "src/app.js"], artifacts)
    DockerTestRunner._validate_command(
        [
            "tsc", "--noEmit", "--pretty", "false", "--incremental", "false",
            "--project", "tsconfig.json",
        ],
        artifacts,
    )


@pytest.mark.parametrize("command", [
    ["npm", "install"],
    ["npm", "test"],
    ["node", "src/app.js"],
    ["tsc", "--project", "../tsconfig.json"],
])
def test_allowlist_rejects_install_scripts_and_unbounded_commands(command):
    with pytest.raises(DockerExecutionError, match="not allowlisted"):
        DockerTestRunner._validate_command(
            command,
            {"src/app.js": "export const value = 1;\n", "tsconfig.json": "{}"},
        )


def test_pytest_summary_counts_are_only_recorded_when_present():
    output = "2 failed, 7 passed, 1 skipped in 0.12s"
    assert _summary_count(output, "passed") == 7
    assert _summary_count(output, "failed") == 2
    assert _summary_count(output, "skipped") == 1
    assert _summary_count("syntax ok", "passed") is None
