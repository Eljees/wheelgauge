"""Command line entry point."""

import argparse
import json
import sys
from pathlib import Path

from . import Invalid, check, snapshot
from .io import load


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare installed surfaces across Python wheels."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("snapshot", help="freeze the surface of a reviewed wheel")
    freeze.add_argument("wheel", type=Path)
    compare = sub.add_parser(
        "check",
        help="check a release matrix against its union and an optional baseline",
    )
    compare.add_argument(
        "wheels",
        nargs="+",
        type=Path,
        help="wheel paths or directories containing *.whl",
    )
    compare.add_argument("--policy", type=Path)
    compare.add_argument("--limit", type=int, default=50)
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            result = snapshot(args.wheel)
        else:
            paths = []
            for item in args.wheels:
                if item.is_dir():
                    batch = list(item.glob("*.whl"))
                    if not batch:
                        raise Invalid("directory contains no wheels")
                    paths.extend(batch)
                else:
                    paths.append(item)
            policy = load(args.policy) if args.policy else None
            if args.policy and not isinstance(policy, dict):
                raise Invalid("policy must be a JSON object")
            result = check(
                paths,
                policy=policy,
                limit=args.limit,
            )
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("ok", True) else 1
    except (Invalid, OSError) as exc:
        print(
            str(exc) if isinstance(exc, Invalid) else "cannot read input file",
            file=sys.stderr,
        )
        return 2
