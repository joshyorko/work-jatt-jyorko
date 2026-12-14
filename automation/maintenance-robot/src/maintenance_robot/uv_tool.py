"""Maintain the exact uv provider version. RCC verifies the release at build time."""

from __future__ import annotations

from pathlib import Path
import re

from maintenance_robot.common import GitHub, MaintenanceError, PhaseResult, load_allowlist, repo_relative, semver

ALLOWLIST = "uv_tool.json"
PIN = re.compile(
    r"""^  uv-version:[ \t]+(?P<quote>["']?)(?P<version>[0-9]+\.[0-9]+\.[0-9]+)(?P=quote)"""
    r"(?:[ \t]+#.*)?[ \t]*\r?$", re.M,
)


def read_pin(text: str, label: str) -> re.Match[str]:
    """Locate a single direct pin in the robot's two-space rcc mapping."""
    keys = list(re.finditer(r"^  uv-version[ \t]*:", text, re.M))
    if len(keys) != 1:
        raise MaintenanceError(f"{label} must contain exactly one rcc.uv-version")
    start = keys[0].start()
    parents = re.findall(r"^([^\s#][^#\n]*)", text[:start], re.M)
    match = PIN.match(text, start)
    if not parents or parents[-1].strip() != "rcc:" or not match:
        raise MaintenanceError(f"{label} must pin rcc.uv-version to X.Y.Z")
    return match


def update(repo_root: Path, allowlists: Path, *, github: GitHub | None = None) -> PhaseResult:
    result = PhaseResult("uv_tool", "uv provider tool")
    config = load_allowlist(allowlists / ALLOWLIST, {"repo", "max_major", "conda_file"})
    relative = repo_relative(config["conda_file"], "conda_file")
    max_major = config["max_major"]
    if max_major is not None and not isinstance(max_major, int):
        raise MaintenanceError(f"{ALLOWLIST} max_major must be an integer or null (no cap)")
    path = repo_root / relative
    text = path.read_bytes().decode("utf-8")
    match = read_pin(text, relative)
    current = match["version"]

    candidates = []
    for release in (github or GitHub()).stable_releases(config["repo"]):
        tag = str(release.get("tag_name", ""))
        version = semver(tag)
        if version is not None and (max_major is None or version[0] <= max_major):
            candidates.append((version, tag.removeprefix("v"), release))
    if not candidates:
        raise MaintenanceError(f"{config['repo']} has no stable release")
    version, latest, release = max(candidates, key=lambda item: item[0])
    if version <= semver(current):
        result.notes.append(f"already at the latest uv release ({current})")
        return result

    start, end = match.span("version")
    path.write_text(text[:start] + latest + text[end:], encoding="utf-8", newline="")
    result.touched(relative)
    result.change("rcc.uv-version", current, latest, str(release.get("html_url", "")))
    return result
