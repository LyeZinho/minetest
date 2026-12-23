"""Before and after: the same structures rendered twice, side by side on one sheet each.

    python minetest/tools/before_after.py /tmp/before/png /tmp/after/png /tmp/sheets

Both directories are outputs of render_layers.py (a folder of views per structure). Every structure
found in both gets `<name>.png`: a row of its views as it was, and under it the same views as it is.
`--views storey_0,storey_1` picks the views (default: every `storey_N` both have), `--labels` names
the two rows, `--colours 0` keeps every colour (default: a palette of 256, a fifth of the file).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

BACKGROUND = (54, 57, 63, 255)
RULE = 6
LABEL = 14


def views_of(folder: Path) -> list[str]:
    return sorted(path.stem for path in folder.glob("*.png"))


def sheet(rows: list[tuple[str, list[Image.Image]]]) -> Image.Image:
    """One row of panels per state, each row under its label, every panel in a cell of the largest's size."""
    panels = [panel for _, row in rows for panel in row]
    width = max(panel.width for panel in panels)
    height = max(panel.height for panel in panels)
    columns = max(len(row) for _, row in rows)
    out = Image.new("RGBA", (columns * width + (columns - 1) * RULE, len(rows) * (height + LABEL) + (len(rows) - 1) * RULE),
                    (0, 0, 0, 255))
    draw = ImageDraw.Draw(out)
    for line, (label, row) in enumerate(rows):
        top = line * (height + LABEL + RULE)
        for column, panel in enumerate(row):
            left = column * (width + RULE)
            out.paste(Image.new("RGBA", (width, height + LABEL), BACKGROUND), (left, top))
            out.paste(panel, (left + (width - panel.width) // 2, top + LABEL + height - panel.height))
        draw.text((4, top + 1), label, fill=(220, 220, 220, 255))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--views", default="", help="comma-separated view files without .png (default: the storeys)")
    parser.add_argument("--labels", default="before,after")
    parser.add_argument("--colours", type=int, default=256, help="palette size of the sheets; 0 keeps every colour")
    args = parser.parse_args()
    labels = args.labels.split(",")
    args.out.mkdir(parents=True, exist_ok=True)
    names = sorted(path.name for path in args.after.iterdir() if path.is_dir() and (args.before / path.name).is_dir())
    for name in names:
        shared = [view for view in views_of(args.after / name) if view in views_of(args.before / name)]
        views = [view for view in args.views.split(",") if view] or [view for view in shared if view.startswith("storey_")]
        missing = [view for view in views if view not in shared]
        if missing:
            raise SystemExit(f"{name}: no {missing} in both renders (there are {shared})")
        rows = [(label, [Image.open(folder / name / f"{view}.png").convert("RGBA") for view in views])
                for label, folder in zip(labels, (args.before, args.after))]
        drawn = sheet(rows).convert("RGB")
        if args.colours:
            drawn = drawn.quantize(colors=args.colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        drawn.save(args.out / f"{name}.png", optimize=True)
        print("WROTE", name, views)
    print(len(names), "structures")


if __name__ == "__main__":
    main()
