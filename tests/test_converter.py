from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from nebo2one.cli import main
from nebo2one.converter import NativeOneNoteUnavailable, convert
from nebo2one.parser import parse_nebo


def make_sample_nebo(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("note.json", '{"title":"Physics", "text":"Velocity equals distance over time"}')
        bundle.writestr("page.xml", "<page><paragraph>Second paragraph</paragraph></page>")
        bundle.writestr("assets/pixel.png", b"\x89PNG\r\n\x1a\n")


def test_parse_zip_nebo_extracts_text_and_assets(tmp_path: Path) -> None:
    source = tmp_path / "physics.nebo"
    make_sample_nebo(source)

    document = parse_nebo(source)

    assert document.title == "physics"
    assert "Velocity equals distance over time" in document.plain_text
    assert "Second paragraph" in document.plain_text
    assert document.assets[0].name == "assets/pixel.png"
    assert "note.json" in document.manifest


def test_convert_writes_onenote_importable_html(tmp_path: Path) -> None:
    source = tmp_path / "physics.nebo"
    output = tmp_path / "physics.one.html"
    make_sample_nebo(source)

    result = convert(source, output)

    html = output.read_text(encoding="utf-8")
    assert result.output == output
    assert "<!doctype html>" in html
    assert "Velocity equals distance over time" in html
    assert "data:image/png;base64" in html


def test_convert_refuses_to_overwrite_without_flag(tmp_path: Path) -> None:
    source = tmp_path / "physics.nebo"
    output = tmp_path / "physics.one.html"
    make_sample_nebo(source)
    output.write_text("existing", encoding="utf-8")

    with pytest.raises(FileExistsError):
        convert(source, output)


def test_native_backend_fails_explicitly(tmp_path: Path) -> None:
    source = tmp_path / "physics.nebo"
    make_sample_nebo(source)

    with pytest.raises(NativeOneNoteUnavailable):
        convert(source, tmp_path / "physics.one", backend="native")


def test_cli_success(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "physics.nebo"
    output = tmp_path / "physics.one.html"
    make_sample_nebo(source)

    assert main([str(source), "--output", str(output)]) == 0
    captured = capsys.readouterr()
    assert "Converted" in captured.out
    assert output.exists()
