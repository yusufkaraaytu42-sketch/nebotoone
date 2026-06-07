"""Data models used by the converter."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class NeboAsset:
    """A binary asset extracted from a Nebo bundle."""

    name: str
    media_type: str
    data: bytes


@dataclass(frozen=True)
class NeboDocument:
    """Normalized content extracted from a Nebo file."""

    source: Path
    title: str
    text_blocks: tuple[str, ...] = ()
    html_blocks: tuple[str, ...] = ()
    assets: tuple[NeboAsset, ...] = ()
    manifest: tuple[str, ...] = field(default_factory=tuple)

    @property
    def plain_text(self) -> str:
        """Return the normalized plain text content."""

        return "\n\n".join(block.strip() for block in self.text_blocks if block.strip())
