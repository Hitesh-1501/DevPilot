"""Deterministic repository-tree resolution for untrusted plan file candidates."""

from __future__ import annotations

import posixpath
from dataclasses import dataclass
from typing import Literal


ResolutionStatus = Literal["exact", "unique_basename", "ambiguous", "missing", "invalid", "unavailable"]


@dataclass(frozen=True)
class PathResolution:
    requested_path: str
    status: ResolutionStatus
    resolved_path: str | None = None
    matches: tuple[str, ...] = ()

    @property
    def verified(self) -> bool:
        return self.status in {"exact", "unique_basename"} and self.resolved_path is not None

    def as_dict(self) -> dict:
        return {
            "requested_path": self.requested_path,
            "status": self.status,
            "resolved_path": self.resolved_path,
            "matches": list(self.matches),
        }


def resolve_repository_path(candidate: str, repository_paths: list[str] | tuple[str, ...] | None) -> PathResolution:
    """Resolve a safe candidate without guessing beyond repository evidence.

    Full-path equality is authoritative. A non-existing path can only resolve by
    basename when exactly one tree entry has the same case-sensitive basename.
    """

    requested = candidate.strip()
    if (
        not requested
        or requested != candidate
        or "\\" in requested
        or requested.startswith("/")
        or any(part in {"", ".", ".."} for part in requested.split("/"))
    ):
        return PathResolution(candidate, "invalid")
    if repository_paths is None:
        return PathResolution(requested, "unavailable")

    paths = list(dict.fromkeys(repository_paths))
    if requested in paths:
        return PathResolution(requested, "exact", requested, (requested,))

    basename = posixpath.basename(requested)
    matches = tuple(sorted(path for path in paths if posixpath.basename(path) == basename))
    if len(matches) == 1:
        return PathResolution(requested, "unique_basename", matches[0], matches)
    if len(matches) > 1:
        return PathResolution(requested, "ambiguous", matches=matches)
    return PathResolution(requested, "missing")


def resolve_repository_paths(candidates: list[str], repository_paths: list[str] | None) -> list[PathResolution]:
    return [resolve_repository_path(candidate, repository_paths) for candidate in dict.fromkeys(candidates)]
