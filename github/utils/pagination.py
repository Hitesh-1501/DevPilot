from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PaginationInfo:
    """Pagination links returned by GitHub."""

    first: str | None = None
    prev: str | None = None
    next: str | None = None
    last: str | None = None

    @property
    def has_next(self) -> bool:
        return self.next is not None

    @property
    def has_previous(self) -> bool:
        return self.prev is not None


def parse_link_header(
    link_header: str | None,
) -> PaginationInfo:
        """Parse GitHub's Link response header."""

        if not link_header:
            return PaginationInfo()

        links: dict[str, str] = {}

        for link in link_header.split(","):
            parts = link.strip().split(";")

            if len(parts) < 2:
                continue

            url_part = parts[0].strip()

            if not (
                url_part.startswith("<")
                and url_part.endswith(">")
            ):
                continue

            url = url_part[1:-1]

            relation = None

            for part in parts[1:]:
                part = part.strip()

                if part.startswith("rel="):
                    relation = part[4:].strip('"')
                    break

            if relation is None:
                continue

            links[relation] = url

        return PaginationInfo(
            first=links.get("first"),
            prev=links.get("prev"),
            next=links.get("next"),
            last=links.get("last"),
        )