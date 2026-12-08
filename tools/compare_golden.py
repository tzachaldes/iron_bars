#!/usr/bin/env python3
"""
compare_golden.py — regression check against expected outputs
==============================================================
For every samples/<name>.pdf that has samples/<name>.expected.json, run the
extraction pipeline and print ONLY the differences. Nothing printed per file
except one OK line when it matches.

Usage:
    python tools/compare_golden.py                    # check all samples
    python tools/compare_golden.py samples/a.pdf      # check one
    python tools/compare_golden.py --update samples/a.pdf
        → (re)write a.expected.json from the current output.
          Do this only after a person has checked the result is correct!

Comparison is order-insensitive and ignores serial numbers, bboxes and
confidence: an item is identified by the fields in KEY_FIELDS.

Exit code: 0 = all match, 1 = differences found, 2 = error.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

KEY_FIELDS = ("item_kind", "panel_id", "panel_axis", "layer_number", "item_role",
              "diameter_mm", "spacing_mm", "length_mm", "raw_label")


def _expected_path(pdf: Path) -> Path:
    return pdf.with_name(pdf.stem + ".expected.json")


def _key(item: dict) -> tuple:
    return tuple(item.get(f) for f in KEY_FIELDS)


def _fmt(k: tuple) -> str:
    d = dict(zip(KEY_FIELDS, k))
    return (f"{d['panel_id']}/{d['panel_axis']} L{d['layer_number']} {d['item_role']} "
            f"Ø{d['diameter_mm']} @{d['spacing_mm']} L={d['length_mm']} "
            f"[{d['item_kind']}] {d['raw_label']!r}")


def _run(pdf: Path) -> list[dict]:
    from main import run_extraction
    items = run_extraction(str(pdf))["all_items"]
    return [{f: i.get(f) for f in KEY_FIELDS} for i in items]


def check(pdf: Path, max_lines: int) -> bool:
    exp_path = _expected_path(pdf)
    expected = json.loads(exp_path.read_text(encoding="utf-8"))
    actual = _run(pdf)
    e, a = Counter(map(_key, expected)), Counter(map(_key, actual))
    missing, extra = e - a, a - e
    if not missing and not extra:
        print(f"OK    {pdf.name}: {len(actual)} items match")
        return True
    print(f"DIFF  {pdf.name}: expected {len(expected)}, got {len(actual)} "
          f"(missing {sum(missing.values())}, extra {sum(extra.values())})")
    lines = [f"  - {_fmt(k)}" + (f" ×{n}" if n > 1 else "") for k, n in missing.items()]
    lines += [f"  + {_fmt(k)}" + (f" ×{n}" if n > 1 else "") for k, n in extra.items()]
    for ln in lines[:max_lines]:
        print(ln)
    if len(lines) > max_lines:
        print(f"  ... {len(lines) - max_lines} more lines (use --max N)")
    return False


def update(pdf: Path) -> None:
    items = _run(pdf)
    _expected_path(pdf).write_text(
        json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {_expected_path(pdf).relative_to(ROOT)} ({len(items)} items)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdfs", nargs="*", type=Path)
    ap.add_argument("--update", action="store_true", help="write expected files")
    ap.add_argument("--max", type=int, default=30, help="max diff lines per file")
    a = ap.parse_args()

    pdfs = [p.resolve() for p in a.pdfs] or sorted(SAMPLES.glob("*.pdf"))
    if not pdfs:
        print("no PDFs in samples/")
        return 0
    ok, skipped = True, []
    for pdf in pdfs:
        try:
            if a.update:
                update(pdf)
            elif _expected_path(pdf).exists():
                ok &= check(pdf, a.max)
            else:
                skipped.append(pdf.name)
        except Exception as exc:  # keep going over the other samples
            print(f"ERROR {pdf.name}: {type(exc).__name__}: {exc}")
            ok = False
    if skipped:
        print(f"no expected file (skipped): {', '.join(skipped)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
