# WheelGauge

[Release 0.1.0](https://github.com/rygraham20-cpu/wheelgauge/releases/tag/wheelgauge-v0.1.0) · [Interactive demo](https://rygraham20-cpu.github.io/wheelgauge/) · [API guide](docs/guide.md) · [Starter issue](https://github.com/rygraham20-cpu/wheelgauge/issues/1)

**Catch package differences across Python builds before uploading a release.**

A wheel can install successfully and still omit a command, schema, translation or type marker. WheelGauge compares the installed names that each build would provide, including files relocated from wheel data directories. It recognizes common platform-specific extension suffixes and checks console and GUI command targets. It never imports the package under inspection.

Use it in the job that collects your platform wheels. Add a reviewed inventory from a previous version to detect a regression shared by every new build. Local Python library and CLI, with no third-party runtime dependencies.

## Install and try it

For the CLI and library alone, run these commands in a Python 3.11+ virtual environment.

```sh
python -m pip install https://github.com/rygraham20-cpu/wheelgauge/releases/download/wheelgauge-v0.1.0/wheelgauge-0.1.0-py3-none-any.whl
wheelgauge --help
```

### Run the bundled examples

Download and extract the [0.1.0 source archive](https://github.com/rygraham20-cpu/wheelgauge/releases/download/wheelgauge-v0.1.0/wheelgauge-0.1.0.tar.gz). Open a terminal in the folder containing this README. Use Python 3.11 or newer. On Windows use `py` if needed. Create an environment with `python -m venv .venv`. Activate it with `source .venv/bin/activate` on macOS or Linux or `.venv\Scripts\activate.bat` in Windows Command Prompt.

```sh
python -m pip install .
python examples/fixtures.py sample-wheels
wheelgauge check sample-wheels
```

The last command intentionally exits **1**. The JSON contains `"missing_count": 1`. The Windows build lacks `resource:demo/rates.json`. The native extensions have different suffixes and the pure Python files are relocated, but their installed names agree. The generator requires a new directory. Its synthetic files are for static checks only. Never install them.

To install the tool offline from a release wheel use `python -m pip install --no-index --no-deps wheelgauge-0.1.0-py3-none-any.whl`.

## Protect the next release

1. Choose a known-good wheel. To practice, use the Linux fixture generated above.
2. Freeze the public surface, then review the JSON before committing it. Use a new output file. Shell redirection replaces existing contents. On older Windows PowerShell use Command Prompt for UTF-8 redirection.
3. In CI download all wheels from the same release into one directory. Check them together with the saved policy.

```sh
wheelgauge snapshot sample-wheels/demo-1.0-cp312-cp312-manylinux_2_28_x86_64.whl > expected.json
wheelgauge check sample-wheels --policy expected.json
```

Expect the same omission with `"required": true`. For real releases substitute your reviewed reference and candidate folder. Add exact expanded tags to the policy to fail when a platform build is absent. Keep separate policies for intentionally different package families.

```python
from pathlib import Path
from wheelgauge import check, snapshot

files = sorted(Path("sample-wheels").glob("*.whl"))
reference = snapshot(files[0])
reference["tags"] = ["cp312-cp312-manylinux_2_28_x86_64", "cp312-cp312-win_amd64"]
report = check(files, policy=reference)
assert report["missing_count"] == 1
```

## More examples

| Run after installation | What it checks |
| --- | --- |
| `python examples/pipeline.py` | Report the missing asset, then remove a complete platform job and catch the absent tag. |
| `python examples/regression.py` | Show how two equally broken builds pass a comparison and fail a reviewed prior-version policy. |
| `python examples/benchmark.py` | Compare raw path differences to normalized findings across eight synthetic platform wheels. |

A controlled eight-build benchmark yielded 140,001 raw absent path/build pairs and one normalized omission. Median elapsed time was 0.4010 seconds versus 0.2729 for raw filenames. Normalization trades extra work for a shorter review. See [method and roadmap](docs/evaluation.md).

## Which tool?

Use [check-wheel-contents](https://pypi.org/project/check-wheel-contents/) for per-wheel packaging rules, [wheeldiff](https://github.com/rohanpm/wheeldiff) for detailed two-wheel differences and [wheel-deps-diff](https://github.com/ingijy/wheel-deps-diff) for dependency metadata. WheelGauge targets multi-platform **presence** and an explicit required surface across releases.

It does not compare contents, verify imports, validate RECORD, verify signatures, detect dependency differences or decide whether platform differences are intentional. Test real installs on each supported platform as well. Some shared libraries resemble Python modules. All builds can omit the same item unnoticed without a baseline. The default archive cap is 128 MiB.

## More

[Architecture, API, policy and troubleshooting](docs/guide.md) · [Benchmarks and roadmap](docs/evaluation.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Run `python -m unittest discover -v` from the source root. AI-assisted design, implementation, tests and documentation for Riley Graham's open-source initiative. [MIT](LICENSE).
