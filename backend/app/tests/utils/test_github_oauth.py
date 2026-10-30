from app.utils.github_oauth import (
    build_github_authorization_url,
    generate_oauth_state,
)


def test_generate_oauth_state() -> None:
    state_1 = generate_oauth_state()
    state_2 = generate_oauth_state()

    assert state_1
    assert state_2
    assert state_1 != state_2


def test_build_github_authorization_url() -> None:
    state = "test-state"

    url = build_github_authorization_url(
        state=state,
    )

    assert "github.com/login/oauth/authorize" in url
    assert "client_id=" in url
    assert "redirect_uri=" in url
    assert "scope=" in url
    assert "state=test-state" in url


def test_private_authorization_scopes_are_explicit() -> None:
    url = build_github_authorization_url(state="private-state", scopes="read:user,user:email,repo")
    assert "repo" in url
    assert "state=private-state" in url
