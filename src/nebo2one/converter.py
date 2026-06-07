"""Conversion orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .parser import parse_nebo
from .renderer import render_onenote_html


@dataclass(frozen=True)
class ConversionResult:
    """Information about a completed conversion."""

    source: Path
    output: Path
    backend: str
    warnings: tuple[str, ...] = ()


class NativeOneNoteUnavailable(RuntimeError):
    """Raised when native ``.one`` writing is requested where unavailable."""


def convert(
    source: str | Path,
    output: str | Path | None = None,
    *,
    backend: str = "html",
    overwrite: bool = False,
) -> ConversionResult:
    """Convert a Nebo file.

    ``backend='html'`` writes OneNote-importable HTML. ``backend='native'`` is
    reserved for platforms where a Microsoft-supported OneNote automation bridge
    is available; on unsupported platforms it fails explicitly rather than
    pretending HTML is a real OneNote revision-store file.
    """

    source_path = Path(source)
    output_path = Path(output) if output else source_path.with_suffix(".one.html")
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing file: {output_path}")

    backend = backend.lower()
    if backend not in {"html", "native"}:
        raise ValueError("backend must be 'html' or 'native'")

    if backend == "native":
        _convert_native(source_path, output_path, overwrite=overwrite)
        return ConversionResult(source=source_path, output=output_path, backend=backend)

    document = parse_nebo(source_path)
    rendered = render_onenote_html(document)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")

    warnings: list[str] = []
    if output_path.suffix.lower() == ".one":
        warnings.append(
            "HTML backend wrote importable HTML to a .one path. Use --backend native on a supported Windows/OneNote host for real .one output."
        )
    return ConversionResult(source=source_path, output=output_path, backend=backend, warnings=tuple(warnings))


def _convert_native(source: Path, output: Path, *, overwrite: bool) -> None:
    """Placeholder for native OneNote generation.

    The native ``.one`` binary revision-store format is documented but highly
    stateful. This project intentionally does not emit a fake binary; instead it
    provides an extension point for a future Microsoft-supported COM or Graph
    export workflow.
    """

    raise NativeOneNoteUnavailable(
        "Native .one writing is not available in this environment. Run the HTML backend and import the result into OneNote, "
        "or add a Windows OneNote automation backend."
    )
