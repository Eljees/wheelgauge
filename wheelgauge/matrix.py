"""Release matrix policies and deterministic reports."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .archive import NAME, TAG, Surface, inspect_wheel
from .io import Invalid

PREFIXES = {
    "package",
    "stubpackage",
    "module",
    "stub",
    "resource",
    "scripts",
    "headers",
    "data",
    "console_scripts",
    "gui_scripts",
}


def snapshot(path: Path) -> dict[str, Any]:
    """Freeze an independently reviewed wheel's installed surface as a policy."""
    wheel = inspect_wheel(path)
    return {
        "format": "wheelgauge/1",
        "project": wheel.name,
        "require": sorted(wheel.items),
        "ignore": [],
        "tags": [],
    }


def _rules(data: dict[str, Any], project: str) -> tuple[set[str], set[str], set[str]]:
    if (
        not isinstance(data, dict)
        or set(data) - {"format", "project", "require", "ignore", "tags"}
        or data.get("format") != "wheelgauge/1"
        or data.get("project") != project
        or not NAME.fullmatch(project)
    ):
        raise Invalid("expected wheelgauge/1 policy for this normalized project")
    sets = []
    for key in ("require", "ignore", "tags"):
        values = data.get(key, [])
        if (
            not isinstance(values, list)
            or len(values) > 50000
            or any(
                not isinstance(v, str) or not v or len(v) > 4096 or not v.isprintable()
                for v in values
            )
            or len(set(values)) != len(values)
        ):
            raise Invalid(f"invalid or duplicate {key} entries")
        sets.append(set(values))
    required, ignored, tags = sets
    if required & ignored or any(not TAG.fullmatch(t) for t in tags):
        raise Invalid("conflicting rules or invalid expanded tags")
    for v in required | ignored:
        category, _, rest = v.partition(":")
        if category not in PREFIXES or not rest:
            raise Invalid("unknown surface entry")
    return required, ignored, tags


def check(
    paths: Sequence[Path], *, policy: dict[str, Any] | None = None, limit: int = 50
) -> dict[str, Any]:
    """Compare all artifacts to their union plus required items and platform tags."""
    if not 1 <= len(paths) <= 128 or type(limit) is not int or not 0 <= limit <= 1000:
        raise Invalid("supply 1..128 wheels and limit 0..1000")
    if len({p.name for p in paths}) != len(paths):
        raise Invalid("artifact filenames must be unique")
    if len(paths) == 1 and policy is None:
        raise Invalid("one wheel needs a reference policy")
    wheels: list[Surface] = []
    total = 0
    for path in sorted(paths, key=lambda p: p.name):
        try:
            w = inspect_wheel(path)
        except Invalid as exc:
            raise Invalid(f"wheel {len(wheels) + 1}: {exc}") from exc
        if wheels and (w.name, w.version) != (wheels[0].name, wheels[0].version):
            raise Invalid("all wheels must have the same project and version")
        total += len(w.items)
        if total > 250000:
            raise Invalid("matrix exceeds 250000 entries")
        wheels.append(w)
    project = wheels[0].name
    required, ignored, tags = (
        _rules(policy, project) if policy is not None else (set(), set(), set())
    )
    if len(wheels) == 1 and not required and not tags:
        raise Invalid("one wheel requires a nonempty reference")
    union = set().union(*(w.items for w in wheels))
    expected = (union - ignored) | required
    if not expected:
        raise Invalid("policy excludes the entire observed surface")
    available = set().union(*(w.tags for w in wheels))
    missing_tags = sorted(tags - available)
    details = []
    samples: list[dict[str, Any]] = []
    count = 0
    for wheel in wheels:
        missing = len(expected) - len(wheel.items - ignored)
        count += missing
        details.append(
            {
                "file": wheel.filename,
                "tags": sorted(wheel.tags),
                "items": len(wheel.items),
                "missing": missing,
            }
        )
        if missing and len(samples) < limit:
            for item in sorted(expected - wheel.items)[: limit - len(samples)]:
                samples.append(
                    {
                        "file": wheel.filename,
                        "missing": item,
                        "required": item in required,
                        "present_in": next(
                            (w.filename for w in wheels if item in w.items), None
                        ),
                    }
                )
    return {
        "format": "wheelgauge-report/1",
        "ok": not (count or missing_tags),
        "project": project,
        "version": wheels[0].version,
        "artifacts": details,
        "expected": len(expected),
        "missing_count": count,
        "missing_tag_count": len(missing_tags),
        "missing_tags": missing_tags[:limit],
        "samples": samples,
        "unused_ignores": sorted(ignored - union)[:limit],
    }
