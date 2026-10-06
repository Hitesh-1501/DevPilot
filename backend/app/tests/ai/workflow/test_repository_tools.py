"""Pure-Python tests (no pytest fixtures): parser, excerpts, ranking."""

from ai.agents.repository_analyzer.candidates import (
    build_keywords,
    is_candidate,
    is_relevant_path,
    rank_paths,
)
from ai.tools.code_parser import (
    build_import_edges,
    extract_imports,
    extract_symbols,
    resolve_import,
)
from ai.tools.content_budget import allocate_budgets, select_excerpt
from ai.tools.repository_source import TreeEntry
from ai.tools.tokens import tokenize, tokens_match

KEYWORDS = {"password": 3.0, "login": 3.0, "crash": 2.0}


def test_tokenize_splits_camel_and_snake_case():
    assert tokenize("LoginScreen auth_service") == ["login", "screen", "auth", "service"]
    assert tokens_match("login", "logins") and not tokens_match("log", "login")


def test_ignored_and_generated_paths_are_not_relevant():
    for path in (
        "node_modules/x/index.js", "dist/app.min.js", "package-lock.json",
        "logo.png", "types/api.d.ts", "vendor/lib/a.py", "src/__pycache__/a.pyc",
    ):
        assert not is_relevant_path(path), path

    assert is_relevant_path("src/app/main.py")


def test_oversized_and_non_source_files_are_not_candidates():
    assert not is_candidate(TreeEntry("src/big.ts", 90 * 1024))
    assert not is_candidate(TreeEntry("README.md", 100))
    assert is_candidate(TreeEntry("src/ok.ts", 1000))


def test_ranking_prefers_issue_related_paths_and_respects_limit():
    entries = [
        TreeEntry("src/components/AuthForm.tsx", 500),
        TreeEntry("src/screens/LoginScreen.tsx", 500),
        TreeEntry("src/utils/date.ts", 500),
        TreeEntry("src/payments/stripe.ts", 500),
        TreeEntry("src/huge/auth_dump.ts", 90 * 1024),
    ]
    context = {
        "issue": {"title": "Login screen crashes after password entry"},
        "affected_areas": ["auth form"],
    }

    ranked = rank_paths(entries, build_keywords(context), limit=3)
    paths = [e.path for e in ranked]

    assert len(paths) == 3
    assert set(paths[:2]) == {"src/components/AuthForm.tsx", "src/screens/LoginScreen.tsx"}
    assert "src/huge/auth_dump.ts" not in paths


def test_python_symbols_and_imports():
    source = (
        "import os\nfrom .services import auth\nfrom app.core.config import settings\n\n"
        "class Login:\n    def submit(self):\n        return 1\n\n"
        "def helper():\n    return 2\n"
    )
    symbols = {s.name: s for s in extract_symbols("backend/app/api/login.py", source)}

    assert symbols["Login"].kind == "class" and symbols["submit"].depth == 1
    assert symbols["helper"].start == 9

    known = {"backend/app/api/services/auth.py", "backend/app/core/config.py"}
    imports = extract_imports("backend/app/api/login.py", source)

    assert resolve_import("backend/app/api/login.py", ".services.auth", known) == "backend/app/api/services/auth.py"
    assert resolve_import("backend/app/api/login.py", "app.core.config", known) == "backend/app/core/config.py"
    assert "os" in imports


def test_typescript_imports_resolve_to_real_files_only():
    known = {"src/a.tsx", "src/services/authService.ts", "src/store/authStore.ts"}
    source = (
        'import React from "react";\n'
        'import { login } from "./services/authService";\n'
        "import store from '@/store/authStore'\n"
    )

    edges = build_import_edges(
        {"src/a.tsx": source, "src/services/authService.ts": "", "src/store/authStore.ts": ""},
        known,
    )

    assert {(e.source, e.target) for e in edges} == {
        ("src/a.tsx", "src/services/authService.ts"),
        ("src/a.tsx", "src/store/authStore.ts"),
    }


def test_import_edges_ignore_files_outside_the_selected_set():
    known = {"src/a.ts", "src/b.ts"}

    assert build_import_edges({"src/a.ts": 'import x from "./b"'}, known) == []


def test_budget_allocation_respects_caps_and_redistributes_surplus():
    budgets = allocate_budgets([500, 2000] + [9000] * 10, 6000, 40000)

    assert budgets[0] == 500 and budgets[1] == 2000
    assert all(b <= 6000 for b in budgets)
    assert sum(budgets) <= 40000
    assert budgets[2] > 3333  # surplus from the small files flowed to large ones


def test_small_file_is_sent_whole():
    excerpt = select_excerpt("a.py", "x = 1\n", 1000, KEYWORDS)

    assert excerpt.strategy == "full" and not excerpt.truncated


def test_excerpt_keeps_relevant_function_even_at_end_of_a_large_file():
    parts = ["import os\nimport json\n"]
    for i in range(250):
        parts.append(f"def unrelated_{i}(x):\n    value = x * {i}\n    return value\n")
    parts.append(
        "def handle_password_submit(form):\n"
        "    if form.password is None:\n"
        "        raise TypeError('password crash')\n"
        "    return login_user(form.password)\n"
    )
    source = "\n".join(parts)

    assert "handle_password_submit" not in source[:6000]  # naive cut would miss it

    excerpt = select_excerpt("backend/auth.py", source, 6000, KEYWORDS)

    assert excerpt.truncated and len(excerpt.text) <= 6000
    assert "handle_password_submit" in excerpt.text and "login_user" in excerpt.text
    assert "import os" in excerpt.text  # header kept


def test_excerpt_windows_around_the_match_inside_one_huge_function():
    body = "\n".join(f"    step_{i} = compute({i})" for i in range(800))
    body += "\n    if password is None:\n        raise TypeError('crash')\n"
    body += "\n".join(f"    after_{i} = {i}" for i in range(300))

    excerpt = select_excerpt("x.py", "def huge():\n" + body + "\n", 3000, KEYWORDS)

    assert len(excerpt.text) <= 3000 and "password is None" in excerpt.text


def test_excerpt_without_keyword_hits_keeps_structure_within_budget():
    source = "\n".join(f"def f{i}():\n    return {i}\n" for i in range(400))

    excerpt = select_excerpt("m.py", source, 1200, {"zebra": 1.0})

    assert excerpt.strategy == "structure" and len(excerpt.text) <= 1200
