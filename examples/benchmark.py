"""A controlled matrix with platform suffixes and one omitted asset."""

import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

from fixtures import build

from wheelgauge import check

with TemporaryDirectory() as tmp:
    paths = []
    for job in range(8):
        files = [f"demo/m{i}.cpython-312-platform{job}.so" for i in range(2500)]
        files += [f"demo/data/{i}.json" for i in range(2500 - (job == 7))]
        paths.append(
            build(
                Path(tmp) / f"build{job}.whl", files, tag=f"cp312-cp312-platform{job}"
            )
        )

    def raw():
        sets = []
        for path in paths:
            with ZipFile(path) as z:
                sets.append({f for f in z.namelist() if f.startswith("demo/")})
        union = set.union(*sets)
        return sum(len(union - s) for s in sets)

    def measured(func):
        values = []
        for _ in range(5):
            start = perf_counter()
            result = func()
            values.append(perf_counter() - start)
        return result, round(median(values), 4)

    naive, raw_time = measured(raw)
    report, wall = measured(lambda: check(paths))
    assert (
        report["missing_count"] == 1
        and report["samples"][0]["missing"] == "resource:demo/data/2499.json"
    )
    print(
        json.dumps(
            dict(
                wheels=len(paths),
                raw_absences=naive,
                raw_median_s=raw_time,
                normalized_absences=report["missing_count"],
                median_wall_s=wall,
            )
        )
    )
