from github.utils.pagination import parse_link_header


def test_parse_link_header() -> None:
    header = (
        '<https://api.github.com/user/repos?page=1>; rel="first", '
        '<https://api.github.com/user/repos?page=2>; rel="prev", '
        '<https://api.github.com/user/repos?page=4>; rel="next", '
        '<https://api.github.com/user/repos?page=10>; rel="last"'
    )

    pagination = parse_link_header(header)

    assert pagination.first == (
        "https://api.github.com/user/repos?page=1"
    )

    assert pagination.prev == (
        "https://api.github.com/user/repos?page=2"
    )

    assert pagination.next == (
        "https://api.github.com/user/repos?page=4"
    )

    assert pagination.last == (
        "https://api.github.com/user/repos?page=10"
    )

    assert pagination.has_next is True
    assert pagination.has_previous is True



def test_parse_empty_link_header() -> None:
        pagination = parse_link_header(None)

        assert pagination.first is None
        assert pagination.prev is None
        assert pagination.next is None
        assert pagination.last is None

        assert pagination.has_next is False
        assert pagination.has_previous is False

def test_parse_empty_string() -> None:
        pagination = parse_link_header("")

        assert pagination.has_next is False
        assert pagination.has_previous is False

def test_last_page_has_no_next() -> None:
        header = (
            '<https://api.github.com/user/repos?page=1>; rel="first", '
            '<https://api.github.com/user/repos?page=3>; rel="prev"'
        )
        pagination = parse_link_header(header)
        assert pagination.next is None
        assert pagination.has_next is False
        assert pagination.prev == (
            "https://api.github.com/user/repos?page=3"
        )
        assert pagination.has_previous is True

    