import pytest

from ai.graph.devpilot_graph import GraphDependencies, build_devpilot_graph
from app.tests.ai.workflow.helpers import (
    FakeSource, ScriptedLLM, good_analysis, good_selection, make_plan, make_state, task,
)


def _graph(*, source=None, llm=None, **extra):
    return build_devpilot_graph(
        GraphDependencies(
            source=source if source is not None else FakeSource(),
            llm_client=llm,
            **extra,
        )
    )


def _ai_llm():
    return ScriptedLLM(good_selection(), good_analysis())


@pytest.mark.asyncio
async def test_happy_path_with_ai_reaches_ready_for_execution():
    final = await _graph(llm=_ai_llm()).ainvoke(make_state())

    assert final["status"] == "ready_for_execution"
    assert not final["errors"]

    stages = final["stage_status"]
    for key in (
        "plan_approval", "issue_analysis", "engineering_plan",
        "repository_analysis", "task_breakdown", "coordinator",
    ):
        assert stages[key] == "completed"

    assert final["repository_understanding"].analysis_mode == "ai"
    assert [t.id for t in final["tasks"]] == ["T1", "T2", "T3"]
    assert final["current_task_id"] == "T1"
    assert final["handoff"]["agent"] == "coding_agent"
    assert final["handoff"]["context"]["task"]["id"] == "T1"

    first = final["tasks"][0]
    assert first.related_files_verified and first.related_files


@pytest.mark.asyncio
async def test_happy_path_without_llm_still_completes_with_heuristic():
    final = await _graph(llm=None, llm_unavailable_reason="No AI provider.").ainvoke(make_state())

    assert final["status"] == "ready_for_execution"
    assert final["repository_understanding"].analysis_mode == "heuristic"
    assert final["repository_understanding"].fallback_reason == "No AI provider."


@pytest.mark.asyncio
async def test_unapproved_plan_is_blocked_at_the_approval_gate():
    final = await _graph(llm=_ai_llm()).ainvoke(make_state(approval="awaiting_approval"))

    assert final["status"] == "failed"
    assert "approved" in final["errors"][0]
    assert final["tasks"] == []
    assert "repository_analysis" not in final["stage_status"]
    assert final["stage_status"]["plan_approval"] == "failed"


@pytest.mark.asyncio
async def test_incomplete_plan_is_blocked():
    final = await _graph().ainvoke(make_state(plan_status="failed"))

    assert final["status"] == "failed" and "repository_analysis" not in final["stage_status"]


@pytest.mark.asyncio
async def test_unreadable_repository_degrades_but_workflow_continues():
    source = FakeSource(tree_error=RuntimeError("rate limited"))

    final = await _graph(source=source, llm=_ai_llm()).ainvoke(make_state())

    assert final["status"] == "ready_for_execution"
    assert final["repository_understanding"].degraded is True


@pytest.mark.asyncio
async def test_node_failure_produces_failed_workflow_with_recorded_error():
    class ExplodingAnalyzer:
        async def understand(self, *args, **kwargs):
            raise RuntimeError("analyzer exploded")

    final = await _graph(analyzer=ExplodingAnalyzer()).ainvoke(make_state())

    assert final["status"] == "failed"
    assert final["stage_status"]["repository_analysis"] == "failed"
    assert "analyzer exploded" in final["errors"][0]
    assert "task_breakdown" not in final["stage_status"]
    assert final["events"][-1].status == "failed"


@pytest.mark.asyncio
async def test_invalid_plan_fails_at_task_breakdown():
    cyclic = make_plan([task("T1", deps=["T2"]), task("T2", deps=["T1"])])

    final = await _graph(llm=_ai_llm()).ainvoke(make_state(plan=cyclic))

    assert final["status"] == "failed"
    assert final["stage_status"]["task_breakdown"] == "failed"
    assert "coordinator" not in final["stage_status"]


@pytest.mark.asyncio
async def test_events_form_an_ordered_timeline():
    final = await _graph(llm=_ai_llm()).ainvoke(make_state())

    stages = [e.stage for e in final["events"]]
    assert stages.index("plan_approval") < stages.index("repository_analysis")
    assert stages.index("repository_analysis") < stages.index("task_breakdown")
    assert stages[-1] == "coordinator"
    assert any("verified by AI" in e.message for e in final["events"])
