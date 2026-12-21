#!/usr/bin/env python3
"""Merge rendered 16:9 PNG slides into a widescreen PPTX with optional speaker notes.

Usage:
  uv run --with python-pptx python3 build_pptx.py \
    --png-dir /path/to/png \
    --output /path/to/deck.pptx \
    [--notes-json /path/to/notes.json]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches


def natural_key(path: Path) -> list[int | str]:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def load_notes(notes_json: Path | None) -> list[str]:
    if not notes_json:
        return []
    data = json.loads(notes_json.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [str(x) for x in data]
    if isinstance(data, dict) and isinstance(data.get("notes"), list):
        return [str(x) for x in data["notes"]]
    raise ValueError("notes.json must be a JSON array of strings or {\"notes\": [...]}")


def build_pptx(png_dir: Path, output: Path, notes: list[str]) -> int:
    images = sorted(
        [p for p in png_dir.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}],
        key=natural_key,
    )
    if not images:
        raise FileNotFoundError(f"No PNG/JPG slide images found in {png_dir}")

    prs = Presentation()
    prs.slide_width = Inches(13.333333)  # Standard 16:9 widescreen
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    for idx, img_path in enumerate(images):
        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(
            str(img_path),
            Inches(0),
            Inches(0),
            width=prs.slide_width,
            height=prs.slide_height,
        )
        if idx < len(notes) and notes[idx].strip():
            slide.notes_slide.notes_text_frame.text = notes[idx].strip()

    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    return len(images)


def main() -> None:
    parser = argparse.ArgumentParser(description="Package 16:9 slide PNGs into a PPTX deck.")
    parser.add_argument("--png-dir", required=True, type=Path, help="Directory containing ordered slide images")
    parser.add_argument("--output", required=True, type=Path, help="Output .pptx file path")
    parser.add_argument("--notes-json", type=Path, default=None, help="Optional JSON array of speaker notes per slide")
    args = parser.parse_args()

    notes = load_notes(args.notes_json)
    count = build_pptx(args.png_dir, args.output, notes)
    print(f"Saved {args.output} ({count} slides, {len(notes)} notes attached)")


if __name__ == "__main__":
    main()
