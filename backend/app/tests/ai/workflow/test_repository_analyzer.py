import pytest

from ai.agents.repository_analyzer.main import RepositoryAnalyzerAgent
from ai.agents.repository_analyzer.limits import MAX_CANDIDATE_FILES, MAX_TOTAL_CHARS
from ai.agents.repository_analyzer.schemas import (
    CandidateFile,
    CandidateSelectionResult,
    RepositoryAnalysisResult,
)
from ai.graph.state import WorkflowStage
from ai.llm.base import LLMGenerationError
from ai.llm.mock_client import MockLLMClient
from ai.memory.context_manager import ContextManager
from ai.tools.repository_source import (
    RepositoryRateLimited,
    RepositorySourceError,
    TreeEntry,
)
from app.tests.ai.workflow.helpers import (
    AUTH_FORM,
    AUTH_SERVICE,
    AUTH_STORE,
    FILES,
    LOGIN_SCREEN,
    REPOSITORY,
    FakeSource,
    ScriptedLLM,
    good_analysis,
    good_selection,
    make_state,
)


def _context():
    return ContextManager().for_stage(WorkflowStage.REPOSITORY_ANALYSIS, make_state())


async def _run(source=None, llm=None, reason=None):
    return await RepositoryAnalyzerAgent().understand(
        REPOSITORY,
        context=_context(),
        source=source,
        llm=llm,
        unavailable_reason=reason,
    )


@pytest.mark.asyncio
async def test_ai_pipeline_produces_verified_structured_understanding():
    source = FakeSource()
    llm = ScriptedLLM(good_selection(), good_analysis())

    outcome = await _run(source, llm)
    understanding = outcome.understanding

    assert understanding.analysis_mode == "ai"
    assert understanding.model_used == "scripted-model"
    assert understanding.fallback_reason is None
    assert understanding.confidence == 0.82
    assert understanding.files_read == 4

    # Invented path dropped; ordered high -> low relevance.
    paths = [f.path for f in understanding.relevant_files]
    assert "src/ghost.ts" not in paths
    assert paths[:2] == [AUTH_FORM, AUTH_SERVICE]
    assert paths[-1] == AUTH_STORE
    assert all(f.role and f.reason for f in understanding.relevant_files)

    # Deduplicated, trimmed affected areas.
    assert understanding.affected_areas == ["login flow", "auth state"]
    assert understanding.summary.startswith("Login UI calls")


@pytest.mark.asyncio
async def test_only_candidate_files_are_fetched_never_the_whole_repository():
    source = FakeSource()

    await _run(source, ScriptedLLM(good_selection(), good_analysis()))

    assert set(source.fetched) == {LOGIN_SCREEN, AUTH_FORM, AUTH_SERVICE, AUTH_STORE}
    assert len(source.fetched) <= MAX_CANDIDATE_FILES
    assert "node_modules/x/index.js" not in source.fetched
    assert "src/screens/HomeScreen.tsx" not in source.fetched


@pytest.mark.asyncio
async def test_plan_basename_is_resolved_and_read_but_not_silently_authorized():
    full_path = "app/src/main/java/com/example/MainActivity.kt"
    source = FakeSource({**FILES, full_path: "class MainActivity { fun validateAge() = Unit }"})
    context = _context()
    context["tasks"][0]["proposed_files"] = ["MainActivity.kt"]

    outcome = await RepositoryAnalyzerAgent().understand(
        REPOSITORY,
        context=context,
        source=source,
        llm=None,
        unavailable_reason="Deterministic test without a provider.",
    )

    evidence = outcome.understanding.task_scope_resolutions["T1"][0]
    assert evidence == {
        "requested_path": "MainActivity.kt",
        "status": "unique_basename",
        "resolved_path": full_path,
        "matches": [full_path],
    }
    assert full_path in source.fetched
    assert outcome.understanding.task_files.get("T1") is None
    assert any("new plan version" in note for note in outcome.notes)


@pytest.mark.asyncio
async def test_relationships_must_be_backed_by_real_imports():
    outcome = await _run(FakeSource(), ScriptedLLM(good_selection(), good_analysis()))
    edges = {(r.source, r.target) for r in outcome.understanding.relationships}

    assert (AUTH_FORM, AUTH_SERVICE) in edges
    assert (AUTH_SERVICE, AUTH_STORE) in edges  # real import the AI did not mention
    assert (LOGIN_SCREEN, AUTH_STORE) not in edges  # invented by the AI -> dropped

    described = {(r.source, r.target): r.description for r in outcome.understanding.relationships}
    assert described[(AUTH_FORM, AUTH_SERVICE)] == "Form calls login()"
    assert any("invented" in n or "Dropped 1 relationship" in n for n in outcome.notes)


@pytest.mark.asyncio
async def test_task_file_map_is_filtered_to_known_tasks_and_read_files():
    outcome = await _run(FakeSource(), ScriptedLLM(good_selection(), good_analysis()))

    assert outcome.understanding.task_files == {"T1": [AUTH_FORM, AUTH_SERVICE]}


@pytest.mark.asyncio
async def test_empty_ai_selection_falls_back_to_keyword_ranking():
    llm = ScriptedLLM(CandidateSelectionResult(files=[]), good_analysis())
    source = FakeSource()

    outcome = await _run(source, llm)

    assert source.fetched  # ranking still chose files
    assert outcome.understanding.analysis_mode == "ai"
    assert any("keyword ranking" in n for n in outcome.notes)


@pytest.mark.asyncio
async def test_ai_selected_paths_outside_the_shown_list_are_ignored():
    selection = CandidateSelectionResult(
        files=[
            CandidateFile(path="node_modules/x/index.js", reason="vendor"),
            CandidateFile(path=AUTH_FORM, reason="form"),
            CandidateFile(path=AUTH_FORM, reason="duplicate"),
        ]
    )
    source = FakeSource()

    await _run(source, ScriptedLLM(selection, good_analysis()))

    assert source.fetched == [AUTH_FORM]


@pytest.mark.asyncio
async def test_large_file_is_excerpted_around_the_relevant_function():
    padding = "".join(
        f"export function unrelated{i}() {{\n  return {i};\n}}\n" for i in range(600)
    )
    big = (
        'import { x } from "./y";\n'
        + padding
        + "export function handleSubmitPassword(password: string) {\n"
        "  if (!password) throw new Error('password crash');\n"
        "  return login(password);\n}\n"
    )
    assert 6000 < len(big) <= 40 * 1024

    files = dict(FILES)
    files[AUTH_FORM] = big
    llm = ScriptedLLM(good_selection(), good_analysis())

    outcome = await _run(FakeSource(files), llm)

    analysis_prompt = next(p for name, p in llm.calls if name == "RepositoryAnalysisResult")
    assert "handleSubmitPassword" in analysis_prompt  # not lost to content[:6000]
    assert outcome.understanding.content_chars_sent <= MAX_TOTAL_CHARS


@pytest.mark.asyncio
async def test_files_over_the_size_limit_are_never_fetched():
    files = dict(FILES)
    files["src/legacy/authHuge.ts"] = "x" * 1000
    huge = TreeEntry("src/legacy/authHuge.ts", 90 * 1024)  # tree says: too big
    source = FakeSource(files, extra_entries=[huge])
    source.files.pop("src/legacy/authHuge.ts")
    selection = CandidateSelectionResult(
        files=[CandidateFile(path="src/legacy/authHuge.ts", reason="auth"), CandidateFile(path=AUTH_FORM, reason="form")]
    )

    await _run(source, ScriptedLLM(selection, good_analysis()))

    assert "src/legacy/authHuge.ts" not in source.fetched


@pytest.mark.asyncio
async def test_mock_llm_degrades_honestly_instead_of_showing_mock_output():
    outcome = await _run(FakeSource(), MockLLMClient())

    assert outcome.understanding.analysis_mode == "heuristic"
    assert "verified" in outcome.understanding.fallback_reason
    assert outcome.understanding.relevant_files == []
    assert outcome.understanding.total_files > 0  # structure analysis still ran


@pytest.mark.asyncio
async def test_no_llm_uses_heuristic_and_explains_why():
    outcome = await _run(FakeSource(), None, "No AI provider is configured.")

    assert outcome.understanding.analysis_mode == "heuristic"
    assert outcome.understanding.fallback_reason == "No AI provider is configured."
    assert outcome.understanding.degraded is False


@pytest.mark.asyncio
async def test_llm_error_degrades_to_heuristic():
    llm = ScriptedLLM(error=LLMGenerationError("quota exceeded"))

    outcome = await _run(FakeSource(), llm)

    assert outcome.understanding.analysis_mode == "heuristic"
    assert "quota exceeded" in outcome.understanding.fallback_reason


@pytest.mark.asyncio
async def test_tree_failure_returns_metadata_only_understanding():
    for error in (RepositorySourceError("boom"), RepositoryRateLimited("limit")):
        outcome = await _run(FakeSource(tree_error=error), ScriptedLLM(good_selection(), good_analysis()))

        assert outcome.understanding.degraded is True
        assert outcome.understanding.analysis_mode == "heuristic"
        assert outcome.understanding.fallback_reason


@pytest.mark.asyncio
async def test_rate_limit_while_fetching_analyses_what_was_already_read():
    source = FakeSource(file_errors={AUTH_STORE: RepositoryRateLimited("limit")})

    outcome = await _run(source, ScriptedLLM(good_selection(), good_analysis()))

    assert outcome.understanding.analysis_mode == "ai"
    assert outcome.understanding.files_read == 3
    assert any("rate limit" in n for n in outcome.notes)


@pytest.mark.asyncio
async def test_unreadable_candidates_degrade():
    errors = {p: RepositorySourceError("x") for p in (LOGIN_SCREEN, AUTH_FORM, AUTH_SERVICE, AUTH_STORE)}

    outcome = await _run(FakeSource(file_errors=errors), ScriptedLLM(good_selection(), good_analysis()))

    assert outcome.understanding.analysis_mode == "heuristic"
    assert "could be read" in outcome.understanding.fallback_reason


@pytest.mark.asyncio
async def test_missing_repository_access_is_handled():
    outcome = await _run(None, None)

    assert outcome.understanding.degraded is True


def test_structured_output_schema_rejects_out_of_range_confidence():
    with pytest.raises(Exception):
        RepositoryAnalysisResult(
            architecture_summary="x",
            relevant_files=[],
            relationships=[],
            affected_areas=[],
            task_files=[],
            confidence=2.0,
        )
