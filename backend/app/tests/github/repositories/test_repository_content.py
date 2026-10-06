import base64
from types import SimpleNamespace

import pytest

from github.repositories.contents import RATE_LIMIT_RESERVE, RepositoryContentFetcher
from github.repositories.tree import MAX_TREE_PATHS, RepositoryTreeFetcher
from github.utils.exceptions import GitHubNotFoundError, GitHubRateLimitError

MAX_BYTES = 40 * 1024


class FakeClient:
    def __init__(self, response=None, remaining=None):
        self.response = response
        self.requests: list[tuple[str, dict | None]] = []
        self.last_rate_limit = (
            SimpleNamespace(remaining=remaining) if remaining is not None else None
        )

    async def get(self, endpoint, *, params=None):
        self.requests.append((endpoint, params))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def _file(text: bytes, size=None):
    return {
        "type": "file",
        "encoding": "base64",
        "size": len(text) if size is None else size,
        "content": base64.encodebytes(text).decode(),
    }


@pytest.mark.asyncio
async def test_tree_returns_only_files_with_sizes_and_truncation_flag():
    client = FakeClient(
        {
            "truncated": True,
            "tree": [
                {"path": "src", "type": "tree"},
                {"path": "src/a.py", "type": "blob", "size": 120},
                {"path": "README.md", "type": "blob"},
            ],
        }
    )

    files, truncated = await RepositoryTreeFetcher(client).list_files("acme", "shop", "main")

    assert [(f.path, f.size) for f in files] == [("src/a.py", 120), ("README.md", 0)]
    assert truncated is True
    assert client.requests[0][0] == "/repos/acme/shop/git/trees/main"
    assert client.requests[0][1] == {"recursive": "1"}


@pytest.mark.asyncio
async def test_tree_is_capped_and_list_paths_stays_compatible():
    tree = [{"path": f"f{i}.py", "type": "blob", "size": 1} for i in range(MAX_TREE_PATHS + 50)]
    client = FakeClient({"tree": tree})

    paths, truncated = await RepositoryTreeFetcher(client).list_paths("acme", "shop", "main")

    assert len(paths) == MAX_TREE_PATHS and truncated is True


@pytest.mark.asyncio
async def test_file_is_decoded():
    client = FakeClient(_file(b"print('hi')\n"))

    result = await RepositoryContentFetcher(client).get_file(
        "acme", "shop", "src/my file.py", "main", max_bytes=MAX_BYTES
    )

    assert result.text == "print('hi')\n" and result.skipped_reason is None
    assert client.requests[0][0] == "/repos/acme/shop/contents/src/my%20file.py"
    assert client.requests[0][1] == {"ref": "main"}


@pytest.mark.asyncio
async def test_known_oversized_file_is_never_requested():
    client = FakeClient(_file(b"x"))

    result = await RepositoryContentFetcher(client).get_file(
        "acme", "shop", "big.py", "main", max_bytes=MAX_BYTES, known_size=MAX_BYTES + 1
    )

    assert result.skipped_reason == "too_large" and result.text is None
    assert client.requests == []


@pytest.mark.asyncio
async def test_oversized_response_is_skipped():
    client = FakeClient(_file(b"x", size=MAX_BYTES + 10))

    result = await RepositoryContentFetcher(client).get_file(
        "acme", "shop", "big.py", "main", max_bytes=MAX_BYTES
    )

    assert result.skipped_reason == "too_large"


@pytest.mark.asyncio
async def test_binary_missing_and_directory_responses_are_skipped():
    fetch = lambda client: RepositoryContentFetcher(client).get_file(  # noqa: E731
        "acme", "shop", "p", "main", max_bytes=MAX_BYTES
    )

    assert (await fetch(FakeClient(_file(b"\x89PNG\x00\x01")))).skipped_reason == "binary"
    assert (await fetch(FakeClient({"type": "file", "size": 5, "encoding": "none", "content": ""}))).skipped_reason == "binary"
    assert (await fetch(FakeClient(GitHubNotFoundError("nope")))).skipped_reason == "not_found"
    assert (await fetch(FakeClient([{"type": "file"}]))).skipped_reason == "not_a_file"


@pytest.mark.asyncio
async def test_stops_before_the_rate_limit_is_exhausted():
    client = FakeClient(_file(b"x"), remaining=RATE_LIMIT_RESERVE)

    with pytest.raises(GitHubRateLimitError):
        await RepositoryContentFetcher(client).get_file(
            "acme", "shop", "a.py", "main", max_bytes=MAX_BYTES
        )

    assert client.requests == []


@pytest.mark.asyncio
async def test_reads_normally_when_plenty_of_rate_limit_remains():
    client = FakeClient(_file(b"ok"), remaining=RATE_LIMIT_RESERVE + 100)

    result = await RepositoryContentFetcher(client).get_file(
        "acme", "shop", "a.py", "main", max_bytes=MAX_BYTES
    )

    assert result.text == "ok"
