"""Best-effort extraction for exported Nebo files.

Nebo exports are not publicly documented. This parser therefore treats a
``.nebo`` file as either a compressed bundle or a single opaque text-ish file and
extracts every useful text, HTML, and image fragment it can find without
modifying the original archive.
"""

from __future__ import annotations

import html
import json
import mimetypes
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .models import NeboAsset, NeboDocument

_TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".rtf", ".csv"}
_HTML_EXTENSIONS = {".html", ".htm", ".xhtml"}
_XML_EXTENSIONS = {".xml", ".svg"}
_JSON_EXTENSIONS = {".json", ".ipynb"}
_IMAGE_PREFIX = "image/"
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_WHITESPACE = re.compile(r"\s+")
_TEXTY_JSON_KEYS = {
    "text",
    "plainText",
    "plain_text",
    "label",
    "title",
    "name",
    "content",
    "recognizedText",
    "recognized_text",
}


def parse_nebo(path: str | Path) -> NeboDocument:
    """Parse a ``.nebo`` file into a normalized document."""

    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(source)

    if zipfile.is_zipfile(source):
        return _parse_zip(source)
    return _parse_single_file(source)


def _parse_zip(source: Path) -> NeboDocument:
    text_blocks: list[str] = []
    html_blocks: list[str] = []
    assets: list[NeboAsset] = []

    with zipfile.ZipFile(source) as bundle:
        manifest = tuple(bundle.namelist())
        for member in manifest:
            if member.endswith("/"):
                continue
            data = bundle.read(member)
            suffix = Path(member).suffix.lower()
            media_type = mimetypes.guess_type(member)[0] or "application/octet-stream"

            if media_type.startswith(_IMAGE_PREFIX):
                assets.append(NeboAsset(name=member, media_type=media_type, data=data))
            elif suffix in _HTML_EXTENSIONS:
                html_blocks.append(_decode(data))
            elif suffix in _JSON_EXTENSIONS:
                text_blocks.extend(_extract_json_text(data))
            elif suffix in _XML_EXTENSIONS:
                text = _extract_xml_text(data)
                if text:
                    text_blocks.append(text)
            elif suffix in _TEXT_EXTENSIONS or _looks_like_text(data):
                text = _clean_text(_decode(data))
                if text:
                    text_blocks.append(text)

    return NeboDocument(
        source=source,
        title=_title_from_source(source),
        text_blocks=tuple(_dedupe(text_blocks)),
        html_blocks=tuple(_dedupe(html_blocks)),
        assets=tuple(assets),
        manifest=manifest,
    )


def _parse_single_file(source: Path) -> NeboDocument:
    data = source.read_bytes()
    suffix = source.suffix.lower()
    html_blocks: tuple[str, ...] = ()
    text_blocks: tuple[str, ...] = ()

    if suffix in _HTML_EXTENSIONS:
        html_blocks = (_decode(data),)
    elif suffix in _JSON_EXTENSIONS:
        text_blocks = tuple(_extract_json_text(data))
    elif suffix in _XML_EXTENSIONS:
        text_blocks = (_extract_xml_text(data),)
    else:
        text_blocks = (_clean_text(_decode(data)),)

    return NeboDocument(
        source=source,
        title=_title_from_source(source),
        text_blocks=tuple(block for block in text_blocks if block),
        html_blocks=html_blocks,
        manifest=(source.name,),
    )


def _extract_json_text(data: bytes) -> list[str]:
    try:
        decoded = json.loads(_decode(data))
    except json.JSONDecodeError:
        return []

    blocks: list[str] = []

    def walk(value: object, key: str | None = None) -> None:
        if isinstance(value, dict):
            for child_key, child_value in value.items():
                walk(child_value, str(child_key))
        elif isinstance(value, list):
            for item in value:
                walk(item, key)
        elif isinstance(value, str):
            cleaned = _clean_text(value)
            if cleaned and (key in _TEXTY_JSON_KEYS or len(cleaned.split()) > 2):
                blocks.append(cleaned)

    walk(decoded)
    return _dedupe(blocks)


def _extract_xml_text(data: bytes) -> str:
    decoded = _decode(data)
    try:
        root = ElementTree.fromstring(decoded)
    except ElementTree.ParseError:
        return _clean_text(re.sub(r"<[^>]+>", " ", decoded))
    return _clean_text(" ".join(root.itertext()))


def _decode(data: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _looks_like_text(data: bytes) -> bool:
    if not data:
        return False
    sample = data[:4096]
    if b"\x00" in sample:
        return False
    printable = sum(32 <= byte <= 126 or byte in b"\r\n\t" for byte in sample)
    return printable / len(sample) > 0.85


def _clean_text(value: str) -> str:
    value = html.unescape(value)
    value = _CONTROL_CHARS.sub(" ", value)
    return _WHITESPACE.sub(" ", value).strip()


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        value = value.strip()
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _title_from_source(source: Path) -> str:
    return source.stem.replace("_", " ").replace("-", " ").strip() or "Converted Nebo note"
