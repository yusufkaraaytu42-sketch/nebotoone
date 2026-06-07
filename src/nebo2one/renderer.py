"""Render normalized Nebo content into OneNote-importable HTML."""

from __future__ import annotations

import base64
import html
from datetime import UTC, datetime

from .models import NeboDocument


def render_onenote_html(document: NeboDocument, *, embed_original_manifest: bool = True) -> str:
    """Render a Nebo document as HTML that OneNote can import.

    OneNote desktop and Microsoft Graph both accept HTML page bodies. This keeps
    the conversion output transparent and easy to inspect while preserving as
    much extracted content as possible.
    """

    title = html.escape(document.title)
    body: list[str] = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '  <meta charset="utf-8">',
        f"  <title>{title}</title>",
        "  <style>",
        "    body { font-family: Calibri, Arial, sans-serif; line-height: 1.45; }",
        "    .metadata { color: #666; font-size: 0.9em; margin-bottom: 1rem; }",
        "    .block { margin: 0 0 1rem; white-space: pre-wrap; }",
        "    img { max-width: 100%; height: auto; display: block; margin: 0.75rem 0; }",
        "    details { color: #555; margin-top: 2rem; }",
        "  </style>",
        "</head>",
        "<body>",
        f"  <h1>{title}</h1>",
        f'  <div class="metadata">Converted from {html.escape(str(document.source))} on {datetime.now(UTC).isoformat()}</div>',
    ]

    for block in document.text_blocks:
        body.append(f'  <div class="block">{html.escape(block)}</div>')

    for block in document.html_blocks:
        body.append('  <section class="html-block">')
        body.append(block)
        body.append("  </section>")

    if document.assets:
        body.append("  <h2>Images</h2>")
        for asset in document.assets:
            encoded = base64.b64encode(asset.data).decode("ascii")
            alt = html.escape(asset.name)
            body.append(f'  <figure><img src="data:{asset.media_type};base64,{encoded}" alt="{alt}"><figcaption>{alt}</figcaption></figure>')

    if embed_original_manifest and document.manifest:
        body.append("  <details>")
        body.append("    <summary>Original Nebo bundle manifest</summary>")
        body.append("    <ul>")
        for member in document.manifest:
            body.append(f"      <li>{html.escape(member)}</li>")
        body.append("    </ul>")
        body.append("  </details>")

    body.extend(["</body>", "</html>", ""])
    return "\n".join(body)
