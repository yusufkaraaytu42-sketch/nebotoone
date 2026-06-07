# nebo2one

`nebo2one` is a Python command-line converter for exported Nebo/MyScript Notes
`.nebo` files. It extracts every text, HTML, XML, JSON, and image fragment it can
find from a Nebo export and writes a OneNote-importable HTML page.

## Important format note

A perfect, portable `.nebo` -> native `.one` converter is not currently possible
from this repository alone:

- Nebo `.nebo` exports are not publicly specified and can contain proprietary
  handwriting recognition data.
- OneNote `.one` files are binary revision-store section files. Emitting a fake
  `.one` file would be misleading and may corrupt or lose notes.

For that reason, the default backend produces transparent HTML that OneNote can
import. The original Nebo bundle manifest is included in the output so you can
audit what was found. A `native` backend hook is present and fails explicitly
until a Microsoft-supported OneNote automation/export implementation is added.

## Install

```bash
python -m pip install -e .
```

## Usage

```bash
nebo2one path/to/note.nebo
```

This writes `path/to/note.one.html`.

You can choose an output path:

```bash
nebo2one path/to/note.nebo --output path/to/note.one.html
```

Use `--overwrite` to replace an existing output file.

## Import into OneNote

Open the generated `.one.html` file in a browser, select the content, and paste
it into a OneNote page, or use a Microsoft Graph/OneNote workflow that accepts
HTML page bodies.

## Native `.one` backend

```bash
nebo2one path/to/note.nebo --backend native --output path/to/note.one
```

The command currently exits with an explicit error instead of pretending to write
a valid native `.one` file. This keeps conversion safe while leaving a clear
extension point for Windows OneNote automation or another Microsoft-supported
export path.
