# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
cross_ref_detector.py
=====================
Detect cross-sheet references from PDF structural drawings.

In Israeli structural drawings, cross-references appear as:
  - Explicit sheet IDs in the title block (e.g. "R2-B")
  - Notes like "מופיעים בתוכנית X" (appear in plan X)
  - Notes like "ראה תוכנית X" / "ראה גיליון X" (see plan/sheet X)
  - "ראה בנפרד" (see separately, no sheet named)

The detector reads text from the PDF and returns structured CrossRef objects.
No assumptions are made about sheet naming conventions beyond the patterns below.

Hebrew note:  text may appear character-reversed (Ghostscript / PDF24 encoding).
Both normal and reversed forms are matched.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

# ── Config ────────────────────────────────────────────────────────────────────

TITLE_BLOCK_X_MIN: float = 0.88   # spans east of here are in the title block
LINE_TOLERANCE:    float = 0.005  # how close spans must be in ny to be "same line"
CONTEXT_NY_RANGE:  float = 0.015  # look this far above/below a ref for context

# ── Regex patterns ────────────────────────────────────────────────────────────

_DIR_CTRL = re.compile(r'[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u202c]')

# Sheet ID patterns — match:  R2-B, R2-T, FD-M2-B, ST-(6083-01)-..., G-01, etc.
_SHEET_ID_RE = re.compile(
    r'\b('
    r'R\d+-[A-Z]{1,3}'           # R2-B, R3-T, R2-BT
    r'|FD-M\d+[A-Z]?-[A-Z]'     # FD-M2-B
    r'|ST-\(\d{4}-\d{2}\)[^\s]*' # ST-(6083-01)-...
    r'|[A-Z]{1,3}-\d{2,3}'       # G-01, S-102
    r')\b',
    re.IGNORECASE,
)

# Hebrew cross-ref text patterns (both normal and character-reversed)
# "ראה תוכנית" = see plan; "מופיעים בתוכנית" = appear in plan
# Reversed: "תינכות ואר" / "תינכותב םיעיפומ"
_SEE_PLAN_RE = re.compile(
    r'(ראה\s*(?:תוכנית|גיליון)|'
    r'ראה\s+בנפרד|'
    r'מופיעים\s+בתוכנית|'
    r'תינכות[ב]?\s+םיעיפומ|'   # reversed "מופיעים בתוכנית"
    r'תינכות\s+האר|'            # reversed "ראה תוכנית"
    r'ןויליג\s+האר|'            # reversed "ראה גיליון"
    r'דרפנב\s+האר)',             # reversed "ראה בנפרד"
    re.UNICODE,
)

# Rebar type qualifiers (normal and reversed)
_TOP_REBAR_RE    = re.compile(r'(ב\.עליון|ב\.ע\b|עליון|ןוילע|ןוילע\.ב)', re.U)
_BOTTOM_REBAR_RE = re.compile(r'(ב\.תחתון|ב\.ת\b|תחתון|ןותחת|ןותחת\.ב)', re.U)


# ── Output dataclass ──────────────────────────────────────────────────────────

@dataclass
class CrossRef:
    """One detected cross-sheet reference."""
    referenced_sheet_id:  str           # e.g. "R2-B"
    context_text:         str           # cleaned note text
    note_location:        str           # "title_block" | "plan_area" | "notes"
    note_nx:              float         # where on page (normalised)
    note_ny:              float
    applies_to_rebar:     str           # "top" | "bottom" | "all" | "unknown"
    applies_to_axes:      list[str]     # ["X"] | ["Y"] | ["X","Y"] | []
    confidence:           float         # 0–1 (how certain this is a real sheet ref)
    raw_tokens:           list[str]     # original tokens from the PDF line


# ── Public API ────────────────────────────────────────────────────────────────

def detect_cross_refs(pdf_path: str) -> list[CrossRef]:
    """
    Scan all text on page 1 of the PDF and return structured cross-references.

    Detection logic:
      1. Find every span whose text contains a sheet ID pattern.
      2. Expand to the full "line" (all spans within LINE_TOLERANCE in ny).
      3. Look at context lines above/below for rebar type qualifiers.
      4. Determine applies_to_rebar and confidence.
      5. Determine note_location from nx position.
    """
    import pdfplumber

    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]
        pw   = page.width
        ph   = page.height
        raw_words = page.extract_words(x_tolerance=3, y_tolerance=3)

    def _clean(t: str) -> str:
        return _DIR_CTRL.sub('', t).strip()

    spans = [
        {
            'text': _clean(w['text']),
            'nx':   w['x0'] / pw,
            'ny':   w['top'] / ph,
        }
        for w in raw_words if _clean(w['text'])
    ]

    # Build ny-grouped lines for efficient lookup
    from collections import defaultdict
    lines_by_ny: dict[int, list[dict]] = defaultdict(list)
    for s in spans:
        key = round(s['ny'] * 1000)   # bucket at 0.001 ny resolution
        lines_by_ny[key].append(s)

    def _get_line(ny: float) -> list[dict]:
        """All spans within LINE_TOLERANCE of ny."""
        result = []
        for k, ss in lines_by_ny.items():
            if abs(k / 1000.0 - ny) <= LINE_TOLERANCE:
                result.extend(ss)
        return sorted(result, key=lambda s: s['nx'])

    def _context_text(ny: float) -> str:
        """Joined text of lines within CONTEXT_NY_RANGE of ny."""
        parts = []
        for k, ss in lines_by_ny.items():
            if abs(k / 1000.0 - ny) <= CONTEXT_NY_RANGE:
                parts.extend(s['text'] for s in ss)
        return ' '.join(parts)

    results: list[CrossRef] = []
    seen_ids: set[str] = set()

    for s in spans:
        for m in _SHEET_ID_RE.finditer(s['text']):
            sid = m.group(1).upper()
            # Deduplicate by (sheet_id, approximate_ny)
            key = (sid, round(s['ny'], 2))
            if key in seen_ids:
                continue
            seen_ids.add(key)

            # Skip if this is the current sheet's own title
            if s['ny'] > 0.65 and 'ST-(' in s['text'] and 'FD-M' in s['text']:
                continue

            # Get line and context
            line     = _get_line(s['ny'])
            ctx      = _context_text(s['ny'])
            line_txt = ' '.join(sp['text'] for sp in line)
            raw_toks = [sp['text'] for sp in line]

            # Note location
            location = _note_location(s['nx'])

            # Rebar type from context
            applies_rebar = 'unknown'
            has_top    = bool(_TOP_REBAR_RE.search(ctx))
            has_bottom = bool(_BOTTOM_REBAR_RE.search(ctx))
            if has_top and has_bottom:
                applies_rebar = 'all'
            elif has_top:
                applies_rebar = 'top'
            elif has_bottom:
                applies_rebar = 'bottom'

            # Axes — inferred from rebar type in Israeli drawings:
            # top/bottom rebar plans typically contain both X and Y axes.
            # If the note is a title-block note referencing another sheet for top rebar,
            # and Y panels on this sheet are empty, we flag Y as the missing axis.
            # We don't hardcode this here — the caller (build_coverage_report) does it.
            applies_axes: list[str] = []  # filled by caller based on panel coverage

            # Confidence
            conf = _confidence(sid, line_txt, location)

            results.append(CrossRef(
                referenced_sheet_id=sid,
                context_text=line_txt,
                note_location=location,
                note_nx=round(s['nx'], 4),
                note_ny=round(s['ny'], 4),
                applies_to_rebar=applies_rebar,
                applies_to_axes=applies_axes,
                confidence=round(conf, 3),
                raw_tokens=raw_toks,
            ))

    return results


def _note_location(nx: float) -> str:
    if nx >= TITLE_BLOCK_X_MIN:
        return 'title_block'
    if nx >= 0.65:
        return 'notes'
    return 'plan_area'


def _confidence(sheet_id: str, line_text: str, location: str) -> float:
    """Heuristic confidence that this is a genuine sheet cross-reference."""
    conf = 0.5
    # Short alphanumeric IDs like "R2-B" in title block are very reliable
    if re.match(r'^R\d+-[A-Z]+$', sheet_id) and location == 'title_block':
        conf = 0.95
    elif re.match(r'^R\d+-[A-Z]+$', sheet_id):
        conf = 0.75
    elif 'FD-M' in sheet_id:
        conf = 0.90
    # Cross-ref note text increases confidence
    if _SEE_PLAN_RE.search(line_text):
        conf = min(conf + 0.10, 1.0)
    return conf
