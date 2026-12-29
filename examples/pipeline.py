"""Compare platform outputs, then simulate losing the entire Windows job."""

from pathlib import Path
from tempfile import TemporaryDirectory

from fixtures import LINUX, WINDOWS, matrix

from wheelgauge import check, snapshot

with TemporaryDirectory() as folder:
    linux, windows = matrix(Path(folder))
    result = check([windows, linux])
    assert result["missing_count"] == 1
    assert result["samples"][0]["missing"] == "resource:demo/rates.json"
    print("Platform omission", result["samples"])
    policy = snapshot(linux)
    policy["tags"] = [LINUX, WINDOWS]
    report = check([linux], policy=policy)
    assert report["missing_tags"] == [WINDOWS]
    print("Absent build", report["missing_tags"])
