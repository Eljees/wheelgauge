# Evaluation and maintenance

Run `python examples/benchmark.py` from the installed checkout. It writes eight synthetic wheel-shaped archives. Every one has 2,500 compiled module names with a different platform suffix and 2,500 data files except one omitted JSON resource in the last build. Fixture generation is excluded. Both algorithms read all eight ZIP directories, five times each, on the same machine.

The raw baseline counts absent (file, build) pairs against the union of package paths. It reports 140,001, of which 140,000 are expected suffix differences. WheelGauge checks metadata and the normalized union and reports the single deliberately omitted resource. Measured medians on Linux x86-64 with Python 3.12.14 were 0.2729 s raw and 0.4010 s normalized. This controlled stress test deliberately maximizes platform naming differences. Most real packages will have less noise. This is not a comparison to another project's runtime.

Seventeen tests include 75 seeded four-build comparisons to an independent membership oracle, baseline omissions, tag requirements, duplicate paths, malformed command declarations, input budgets and CLI behavior. The fixtures are synthetic and intentionally cannot exercise binary compatibility.

## Roadmap

1. Beginner task — add a synthetic two-build demonstration of a changed GUI entry point. Verify both absences, mixed-case command preservation and the guide output.
2. Collect anonymized examples of intentionally platform-specific resources before designing per-tag exceptions.
3. Evaluate an opt-in content comparison for selected text resources with explicit size limits. Retain presence-only behavior by default.
