"""Command-line interface for nebo2one."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .converter import NativeOneNoteUnavailable, convert


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nebo2one",
        description="Convert exported Nebo (.nebo) notes into OneNote-importable output.",
    )
    parser.add_argument("source", type=Path, help="Path to the exported .nebo file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output path. Defaults to SOURCE.one.html for the HTML backend.",
    )
    parser.add_argument(
        "--backend",
        choices=("html", "native"),
        default="html",
        help="Conversion backend. html is portable; native requires a future OneNote automation backend.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite the output file if it already exists")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = convert(args.source, args.output, backend=args.backend, overwrite=args.overwrite)
    except (FileNotFoundError, FileExistsError, ValueError, NativeOneNoteUnavailable) as exc:
        print(f"nebo2one: error: {exc}", file=sys.stderr)
        return 1

    print(f"Converted {result.source} -> {result.output} using {result.backend} backend")
    for warning in result.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
