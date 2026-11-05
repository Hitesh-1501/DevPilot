"""Bounded deterministic dependency-manifest parsers."""

from __future__ import annotations

import json
import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import PurePosixPath

MAX_MANIFEST_BYTES = 200_000


class ManifestParseError(ValueError):
    pass


def _bounded(content: str | None) -> str:
    value = content or ""
    if len(value.encode("utf-8")) > MAX_MANIFEST_BYTES:
        raise ManifestParseError("manifest exceeds the 200 KiB analysis limit")
    return value


def _mapping(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(key): str(item) for key, item in value.items() if isinstance(item, (str, int, float))}


def parse_package_json(content: str | None) -> dict[str, str]:
    try:
        payload = json.loads(_bounded(content) or "{}")
    except json.JSONDecodeError as error:
        raise ManifestParseError(f"invalid JSON at line {error.lineno}") from error
    if not isinstance(payload, dict):
        raise ManifestParseError("root must be a JSON object")
    result: dict[str, str] = {}
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        for name, version in _mapping(payload.get(section)).items():
            result[name] = version
    return result


def parse_requirements(content: str | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for number, raw in enumerate(_bounded(content).splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith(("-r", "--", "-e", "git+", "http:" , "https:")):
            raise ManifestParseError(f"unsupported directive or URL at line {number}")
        match = re.match(r"^([A-Za-z0-9_.-]+)(\[[^]]+\])?\s*(.*)$", line)
        if not match:
            raise ManifestParseError(f"invalid requirement at line {number}")
        result[match.group(1).lower().replace("_", "-")] = match.group(3).strip() or "unversioned"
    return result


def parse_pyproject(content: str | None) -> dict[str, str]:
    try:
        payload = tomllib.loads(_bounded(content))
    except tomllib.TOMLDecodeError as error:
        raise ManifestParseError("invalid TOML") from error
    result: dict[str, str] = {}
    project = payload.get("project", {})
    for raw in project.get("dependencies", []) if isinstance(project, dict) else []:
        match = re.match(r"^([A-Za-z0-9_.-]+)\s*(.*)$", str(raw))
        if match:
            result[match.group(1).lower()] = match.group(2).strip() or "unversioned"
    optional = project.get("optional-dependencies", {}) if isinstance(project, dict) else {}
    if isinstance(optional, dict):
        for group, values in optional.items():
            for raw in values if isinstance(values, list) else []:
                match = re.match(r"^([A-Za-z0-9_.-]+)\s*(.*)$", str(raw))
                if match:
                    result[f"{group}:{match.group(1).lower()}"] = match.group(2).strip() or "unversioned"
    poetry = (((payload.get("tool") or {}).get("poetry") or {}).get("dependencies") or {})
    for name, version in _mapping(poetry).items():
        if name.lower() != "python":
            result[name.lower()] = version
    return result


def parse_cargo(content: str | None) -> dict[str, str]:
    try:
        payload = tomllib.loads(_bounded(content))
    except tomllib.TOMLDecodeError as error:
        raise ManifestParseError("invalid TOML") from error
    result: dict[str, str] = {}
    for section in ("dependencies", "dev-dependencies", "build-dependencies"):
        values = payload.get(section, {})
        if isinstance(values, dict):
            for name, item in values.items():
                if isinstance(item, dict):
                    version = item.get("version", "path/git dependency")
                else:
                    version = item
                result[name] = str(version)
    return result


def parse_go_mod(content: str | None) -> dict[str, str]:
    lines = _bounded(content).splitlines()
    result: dict[str, str] = {}
    in_block = False
    for number, raw in enumerate(lines, 1):
        line = raw.split("//", 1)[0].strip()
        if line == "require (":
            in_block = True
            continue
        if in_block and line == ")":
            in_block = False
            continue
        candidate = line if in_block else line.removeprefix("require ") if line.startswith("require ") else ""
        if not candidate:
            continue
        parts = candidate.split()
        if len(parts) < 2:
            raise ManifestParseError(f"invalid require directive at line {number}")
        result[parts[0]] = parts[1]
    if in_block:
        raise ManifestParseError("unterminated require block")
    return result


def parse_pom(content: str | None) -> dict[str, str]:
    try:
        root = ET.fromstring(_bounded(content))
    except ET.ParseError as error:
        raise ManifestParseError("invalid XML") from error
    result: dict[str, str] = {}
    for dependency in root.findall(".//{*}dependency"):
        group = dependency.findtext("{*}groupId")
        artifact = dependency.findtext("{*}artifactId")
        version = dependency.findtext("{*}version") or "managed"
        scope = dependency.findtext("{*}scope") or "compile"
        if group and artifact:
            result[f"{scope}:{group}:{artifact}"] = version
    return result


PARSERS = {
    "package.json": ("npm", parse_package_json),
    "pyproject.toml": ("pyproject", parse_pyproject),
    "cargo.toml": ("cargo", parse_cargo),
    "go.mod": ("go", parse_go_mod),
    "pom.xml": ("maven", parse_pom),
}
UNSUPPORTED = {
    "poetry.lock", "pdm.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "cargo.lock", "go.sum", "build.gradle", "build.gradle.kts", "settings.gradle",
    "settings.gradle.kts", "gemfile", "cmakelists.txt", "conanfile.txt", "vcpkg.json",
}


def parser_for(path: str):
    name = PurePosixPath(path).name.lower()
    if name.startswith("requirements") and name.endswith(".txt"):
        return "requirements", parse_requirements
    return PARSERS.get(name)


def is_unsupported_manifest(path: str) -> bool:
    return PurePosixPath(path).name.lower() in UNSUPPORTED
