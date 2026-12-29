"""Detect a uniform regression invisible to same-release comparisons."""

from pathlib import Path
from tempfile import TemporaryDirectory

from fixtures import WINDOWS, build

from wheelgauge import check, snapshot

with TemporaryDirectory() as folder:
    root = Path(folder)
    old = build(root / "before.whl", ["demo/__init__.py", "demo/py.typed"])
    reference = snapshot(old)
    next_release = [
        build(root / "linux.whl", ["demo/__init__.py"], version="2.0"),
        build(root / "win.whl", ["demo/__init__.py"], version="2.0", tag=WINDOWS),
    ]
    assert check(next_release)["ok"]
    report = check(next_release, policy=reference)
    assert report["missing_count"] == 2
    print("Both wheels lost", report["samples"][0]["missing"])
