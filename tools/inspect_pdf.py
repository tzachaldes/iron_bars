#!/usr/bin/env python3
"""
inspect_pdf.py — short text summary of a drawing PDF (built to save tokens)
============================================================================
Prints a compact summary instead of the whole PDF, so an AI assistant (or a
person) can understand a drawing without looking at full page images.

Usage:
    python tools/inspect_pdf.py samples/plan.pdf              # summary
    python tools/inspect_pdf.py samples/plan.pdf --items      # + item table
    python tools/inspect_pdf.py samples/plan.pdf --grep "@"   # matching text spans
    python tools/inspect_pdf.py samples/plan.pdf --crop 0.1,0.2,0.4,0.5 \
                                                 --png /tmp/crop.png
        → renders ONLY that region (normalized x0,y0,x1,y1, 0..1, top-left origin)

Only page 1 is processed by the pipeline (same as main.py).
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

import pdfplumber  # noqa: E402


def _page_info(pdf_path: str) -> list[str]:
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        out.append(f"pages: {len(pdf.pages)}")
        for i, p in enumerate(pdf.pages[:5], 1):
            out.append(f"  p{i}: {p.width:.0f}x{p.height:.0f} pt, "
                       f"{len(p.chars)} chars, {len(p.lines)} lines, "
                       f"{len(p.rects)} rects, {len(p.images)} images")
        if len(pdf.pages) > 5:
            out.append(f"  ... {len(pdf.pages) - 5} more pages")
        if pdf.pages and len(pdf.pages[0].chars) == 0:
            out.append("  ⚠ page 1 has no text layer — probably a scan; "
                       "extraction will find nothing (needs OCR)")
    return out


def summarize(pdf_path: str, show_items: bool, max_items: int) -> None:
    from main import run_extraction

    for line in _page_info(pdf_path):
        print(line)

    r = run_extraction(pdf_path)
    items = r["all_items"]
    real = [i for i in items if i["item_kind"] == "real"]
    ph = [i for i in items if i["item_kind"] == "placeholder"]

    print(f"text spans: {len(r['spans'])}  |  sheet type: "
          f"{r['classification'].drawing_type}  |  cross-refs: {len(r['cross_refs'])}")
    print(f"panels ({len(r['panels'])}): "
          + ", ".join(f"{p.panel_id}/{p.panel_axis}" for p in r["panels"]))
    print(f"items: {len(items)} total = {len(real)} real "
          f"({len(r['fwd_items'])} forward + {len(r['rev_items'])} reversed) "
          f"+ {len(ph)} placeholders")

    if not r["panels"]:
        print("⚠ no panels detected (no -X-/-Y- -L.N titles / axis rows found) — "
              "items are unassigned ('?')")
    per_panel = Counter((i["panel_id"], i["panel_axis"]) for i in real)
    if per_panel:
        print("per panel: " + ", ".join(f"{pid}/{ax}={n}"
                                         for (pid, ax), n in sorted(per_panel.items())))
    dia = Counter(i["diameter_mm"] for i in real)
    if dia:
        print("diameters: " + ", ".join(f"Ø{d:g}×{n}" for d, n in sorted(dia.items())))
    if ph:
        print("⚠ placeholder panels (no labels found): "
              + ", ".join(sorted({i['panel_id'] or '?' for i in ph})))

    if show_items:
        print(f"\n{'#':>3} {'panel':<6}{'ax':<3}{'lyr':<4}{'role':<14}"
              f"{'Ø':>4}{'@':>6}{'L':>7}  raw")
        for i in items[:max_items]:
            print(f"{i['serial']:>3} {str(i['panel_id']):<6}{str(i['panel_axis']):<3}"
                  f"{str(i['layer_number'] or ''):<4}{str(i['item_role'])[:13]:<14}"
                  f"{_n(i['diameter_mm']):>4}{_n(i['spacing_mm']):>6}"
                  f"{_n(i['length_mm']):>7}  {i['raw_label']}")
        if len(items) > max_items:
            print(f"... {len(items) - max_items} more (use --max N)")


def _n(v) -> str:
    return "" if v in (None, "") else f"{v:g}" if isinstance(v, (int, float)) else str(v)


def grep(pdf_path: str, pattern: str, limit: int) -> None:
    from app.services.pdf_parser import extract_text_spans
    rx = re.compile(pattern)
    hits = [s for s in extract_text_spans(pdf_path) if rx.search(s.text)]
    print(f"{len(hits)} spans match /{pattern}/")
    for s in hits[:limit]:
        print(f"  p{s.page} x={s.norm_x:.3f} y={s.norm_y:.3f}  {s.text!r}  "
              f"(reversed: {s.text[::-1]!r})")
    if len(hits) > limit:
        print(f"  ... {len(hits) - limit} more (use --max N)")


def crop(pdf_path: str, box: str, png: str, page_no: int, dpi: int) -> None:
    x0, y0, x1, y1 = (float(v) for v in box.split(","))
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_no - 1]
        w, h = page.width, page.height
        region = page.crop((x0 * w, y0 * h, x1 * w, y1 * h))
        img = region.to_image(resolution=dpi).original
    img.save(png)
    print(f"saved {png}  ({img.width}x{img.height}px, page {page_no}, dpi {dpi})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--items", action="store_true", help="print item table")
    ap.add_argument("--grep", metavar="REGEX", help="list text spans matching REGEX")
    ap.add_argument("--crop", metavar="X0,Y0,X1,Y1", help="normalized region to render")
    ap.add_argument("--png", default="crop.png", help="output path for --crop")
    ap.add_argument("--page", type=int, default=1, help="page for --crop (1-based)")
    ap.add_argument("--dpi", type=int, default=100, help="resolution for --crop")
    ap.add_argument("--max", type=int, default=60, help="max rows to print")
    a = ap.parse_args()

    if not Path(a.pdf).exists():
        print(f"ERROR: not found: {a.pdf}", file=sys.stderr)
        return 2
    if a.crop:
        crop(a.pdf, a.crop, a.png, a.page, a.dpi)
    elif a.grep:
        grep(a.pdf, a.grep, a.max)
    else:
        summarize(a.pdf, a.items, a.max)
    return 0


if __name__ == "__main__":
    sys.exit(main())
