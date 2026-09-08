import pytest
from ai.context.issue_context import IssueComment, build_issue_analysis_context


def test_build_issue_analysis_context_defaults_comments_to_empty_list():
    context = build_issue_analysis_context(
        repository_owner="octo",
        repository_name="repo",
        repository_full_name="octo/repo",
        repository_description=None,
        repository_language=None,
        repository_default_branch="main",
        issue_number=1,
        issue_title="Title",
        issue_body=None,
        issue_state="open",
        issue_labels=[],
        issue_author_login=None,
    )

    assert context.comments == []
    assert context.repository.owner == "octo"
    assert context.repository.full_name == "octo/repo"
    assert context.issue_number == 1


def test_build_issue_analysis_context_carries_comments_through():
    comments = [
        IssueComment(author_login="a", body="first"),
        IssueComment(author_login=None, body="second"),
    ]

    context = build_issue_analysis_context(
        repository_owner="octo",
        repository_name="repo",
        repository_full_name="octo/repo",
        repository_description="A repo",
        repository_language="Python",
        repository_default_branch="main",
        issue_number=7,
        issue_title="Title",
        issue_body="Body",
        issue_state="closed",
        issue_labels=["bug"],
        issue_author_login="octocat",
        comments=comments,
    )

    assert context.comments == comments


def test_context_is_immutable():
    import dataclasses

    context = build_issue_analysis_context(
        repository_owner="octo",
        repository_name="repo",
        repository_full_name="octo/repo",
        repository_description=None,
        repository_language=None,
        repository_default_branch="main",
        issue_number=1,
        issue_title="Title",
        issue_body=None,
        issue_state="open",
        issue_labels=[],
        issue_author_login=None,
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        context.issue_title = "Changed"
