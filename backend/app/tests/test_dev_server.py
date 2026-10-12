from __future__ import annotations

import app.dev_server as dev_server


def test_windows_dev_server_selects_psycopg_compatible_event_loop(
    monkeypatch,
) -> None:
    policy = object()
    selected: list[object] = []

    monkeypatch.setattr(dev_server.sys, "platform", "win32")
    monkeypatch.setattr(
        dev_server.asyncio,
        "WindowsSelectorEventLoopPolicy",
        lambda: policy,
    )
    monkeypatch.setattr(
        dev_server.asyncio,
        "set_event_loop_policy",
        selected.append,
    )

    dev_server.configure_event_loop_policy()

    assert selected == [policy]


def test_non_windows_dev_server_keeps_default_event_loop(monkeypatch) -> None:
    selected: list[object] = []

    monkeypatch.setattr(dev_server.sys, "platform", "linux")
    monkeypatch.setattr(
        dev_server.asyncio,
        "set_event_loop_policy",
        selected.append,
    )

    dev_server.configure_event_loop_policy()

    assert selected == []
