# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
reversed_label_extractor.py
===========================
Second extraction pass for character-reversed rebar labels.

WHAT AND WHY
------------
In some Israeli structural PDF exports (Revit → PDF24 / Ghostscript),
Hebrew text is stored with characters reversed within each token.
For Y-axis panels, the rebar annotation label:

    (RTL reading) ע.ב  .2.ש  L=900  18@15
    (meaning)     top_rebar  layer=2  length=900mm  Ø18@15cm

appears in the PDF text stream as a VERTICAL COLUMN of character-reversed tokens
(because Hebrew direction processing flipped both char order and layout axis):

    ב.ע          ← reversed ע.ב  (topmost, leftmost in column)
    ש.2.         ← reversed .2.ש
    009=L        ← reversed L=900
    51@81        ← reversed 18@15 (bottommost)

All four appear at the same X position (same column), stacked vertically.

ALGORITHM
---------
For each span matching the GROUP pattern (ב.ע / ב.ת):
  1. Find LAYER token in same X column below it.
  2. Find L= token below layer.
  3. Find AT token below L=.
  4. Un-reverse each digit string to recover original values.
  5. Emit a detection dict in the same schema as the forward extractor.

UN-REVERSAL MATH
----------------
  '51@81' → chars reversed → '18@15' → dia=18mm, spc_cm=15
  '009=L' → digits reversed → 'L=900' → length_mm=900
  'ש.2.'  → chars reversed → '.2.ש'  → layer=2
  'ב.ע'   → chars reversed → 'ע.ב'   → top_rebar

The reversal is per-token (character level), not per-line.

VALIDATED AGAINST
-----------------
ST-(6083-01)-(97-A)-FD-M2-T.pdf
  L.4 (Y, layer 4): 3 labels  Ø22@30cm, Ø18@15cm
  L.2 (Y, layer 2): 15 labels Ø18@15cm
"""
from __future__ import annotations

import re
import uuid
from uuid import UUID

from app.models.models import RebarInstance
from app.services.pdf_parser import TextSpan, DrawingClassification

# ── Token patterns (reversed forms) ──────────────────────────────────────────

_REV_GROUP = re.compile(r'^ב\.[עת]$')      # 'ב.ע' | 'ב.ת'
_REV_LAYER = re.compile(r'^ש\.[1-4]\.$')   # 'ש.2.'
_REV_L     = re.compile(r'^\d+=L$')         # '009=L'
_REV_AT    = re.compile(r'^\d+@\d+$')       # '51@81'

X_COL_TOL  = 0.012   # max normalised-x spread for "same column"
MAX_Y_JUMP = 0.08    # max ny between consecutive tokens in a column


# ── Value un-reversal ─────────────────────────────────────────────────────────

def _rev(s: str) -> str:
    """Reverse a digit string: '009' → '900', '51' → '15'."""
    return s[::-1]


def _parse_rev_at(tok: str) -> tuple[float | None, float | None]:
    """
    '51@81' → original '18@15' → (dia_mm=18, spc_cm=15)
    '03@22' → original '22@30' → (dia_mm=22, spc_cm=30)

    Original format: dia@spc_cm  (e.g. '18@15' = dia=18mm, spc=15cm)
    After per-token char reversal: spc_reversed @ dia_reversed
    So group(1) reversed = spc_cm, group(2) reversed = dia.
    """
    m = re.match(r'^(\d+)@(\d+)$', tok)
    if not m:
        return None, None
    spc_cm = float(_rev(m.group(1)))
    dia    = float(_rev(m.group(2)))
    return dia, spc_cm


def _parse_rev_L(tok: str) -> float | None:
    """'009=L' → 900.0    '0531=L' → 1350.0"""
    m = re.match(r'^(\d+)=L$', tok)
    if not m:
        return None
    return float(_rev(m.group(1)))


def _parse_rev_layer(tok: str) -> int | None:
    """'ש.2.' → 2"""
    m = re.match(r'^ש\.([1-4])\.$', tok)
    if not m:
        return None
    return int(m.group(1))


def _item_role(tok: str) -> str:
    """'ב.ע' → 'top_rebar'   'ב.ת' → 'bottom_rebar'"""
    return 'top_rebar' if tok == 'ב.ע' else 'bottom_rebar'


# ── Core scan ─────────────────────────────────────────────────────────────────

def _scan_reversed_columns(
    spans: list[TextSpan],
    page_w: float,
    page_h: float,
) -> list[dict]:
    """
    Scan spans for vertically-stacked reversed 4-token label groups.
    Returns list of raw detection dicts (not ORM objects).
    """
    by_page: dict[int, list[TextSpan]] = {}
    for s in spans:
        by_page.setdefault(s.page, []).append(s)

    all_detections: list[dict] = []

    for page_num, page_spans in by_page.items():
        sorted_spans = sorted(page_spans, key=lambda s: s.abs_y0)
        used: set[int] = set()

        for s0 in sorted_spans:
            if id(s0) in used:
                continue
            if not _REV_GROUP.match(s0.text):
                continue

            # Candidate column: same page, same x-column, below s0
            col = [
                s for s in sorted_spans
                if id(s) not in used
                and abs(s.norm_x - s0.norm_x) < X_COL_TOL
                and 0 < s.abs_y0 - s0.abs_y0 < page_h * MAX_Y_JUMP
            ]
            col.sort(key=lambda s: s.abs_y0)

            # Match: LAYER then L= then AT in that vertical order
            lyr = next((s for s in col if _REV_LAYER.match(s.text)), None)
            if lyr is None:
                continue

            lt = next((s for s in col
                       if _REV_L.match(s.text) and s.abs_y0 > lyr.abs_y0), None)
            if lt is None:
                continue

            at = next((s for s in col
                       if _REV_AT.match(s.text) and s.abs_y0 > lt.abs_y0), None)
            if at is None:
                continue

            # Validate x-column coherence
            all4  = [s0, lyr, lt, at]
            nx_spread = max(s.norm_x for s in all4) - min(s.norm_x for s in all4)
            if nx_spread > X_COL_TOL * 1.5:
                continue

            # Parse values
            dia, spc_cm = _parse_rev_at(at.text)
            l_mm        = _parse_rev_L(lt.text)
            layer       = _parse_rev_layer(lyr.text)

            if dia is None or l_mm is None or layer is None:
                continue

            # Bbox: union of 4 token bboxes
            abs_x0 = min(s.abs_x0 for s in all4)
            abs_x1 = max(s.abs_x1 for s in all4)
            abs_y0 = min(s.abs_y0 for s in all4)
            abs_y1 = max(s.abs_y1 for s in all4)

            for s in all4:
                used.add(id(s))

            all_detections.append({
                'raw_rev_tokens': f"{s0.text} {lyr.text} {lt.text} {at.text}",
                # Raw label reconstructed in canonical forward format
                'raw_label': (
                    f"{int(dia)}@{int(spc_cm)} "
                    f"L={int(l_mm)} "
                    f".{layer}.ש "
                    f"{'ע.ב' if s0.text == 'ב.ע' else 'ת.ב'}"
                ),
                'page':        page_num,
                'norm_x':      abs_x0 / page_w,
                'norm_y':      abs_y0 / page_h,
                'norm_w':      max((abs_x1 - abs_x0) / page_w, 0.005),
                'norm_h':      max((abs_y1 - abs_y0) / page_h, 0.003),
                'diameter_mm': dia,
                'spacing_cm':  spc_cm,
                'spacing_mm':  spc_cm * 10.0,
                'length_mm':   l_mm,
                'layer_number': layer,
                'item_role':   _item_role(s0.text),
                'confidence':  0.90,
            })

    return all_detections


# ── Public API ────────────────────────────────────────────────────────────────

def extract_reversed_instances(
    spans: list[TextSpan],
    classification: DrawingClassification,
    project_id: UUID,
    upload_id: UUID,
    start_serial: int = 1,
) -> tuple[list[RebarInstance], list[dict]]:
    """
    Scan spans for reversed-token label columns (Y-axis panels).

    Returns (orm_instances, debug_list) using the same schema as the forward extractor.
    Serials are assigned starting from `start_serial` so they don't clash with
    forward-extracted instances.
    """
    if not spans:
        return [], []

    page_w = spans[0].page_w
    page_h = spans[0].page_h
    sheet_type = classification.drawing_type

    raw = _scan_reversed_columns(spans, page_w, page_h)

    # Sort: top-to-bottom, right-to-left within row
    ROW_BKT = 0.04
    raw.sort(key=lambda d: (round(d['norm_y'] / ROW_BKT), -d['norm_x']))

    instances:  list[RebarInstance] = []
    debug_list: list[dict]          = []

    for offset, det in enumerate(raw):
        serial = start_serial + offset

        reasoning = (
            f"REVERSED-TOKEN PASS: tokens '{det['raw_rev_tokens']}' "
            f"found as vertical column (character-reversed Y-axis label). "
            f"Un-reversed: dia={det['diameter_mm']}mm spc={det['spacing_cm']}cm→{det['spacing_mm']}mm "
            f"L={det['length_mm']}mm layer={det['layer_number']} role={det['item_role']}. "
            f"QUANTITY: not derivable — L= is bar length not distribution span."
        )

        inst = RebarInstance(
            id              = uuid.uuid4(),
            project_id      = project_id,
            upload_id       = upload_id,
            serial_number   = serial,
            sheet_type      = sheet_type,
            item_role       = det['item_role'],
            layer_number    = det['layer_number'],
            page_number     = det['page'],
            bbox_x          = det['norm_x'],
            bbox_y          = det['norm_y'],
            bbox_w          = det['norm_w'],
            bbox_h          = det['norm_h'],
            diameter_mm     = det['diameter_mm'],
            spacing_mm      = det['spacing_mm'],
            length_mm       = det['length_mm'],
            quantity        = None,
            quantity_source = 'unknown',
            raw_label       = det['raw_label'],
            confidence      = det['confidence'],
            reasoning_note  = reasoning,
            status          = 'needs_review',
            notes           = '',
        )
        instances.append(inst)

        debug_list.append({
            'serial':           serial,
            'raw_rev_tokens':   det['raw_rev_tokens'],
            'raw_label':        det['raw_label'],
            'page':             det['page'],
            'bbox':             {
                'x': round(det['norm_x'], 4), 'y': round(det['norm_y'], 4),
                'w': round(det['norm_w'], 4), 'h': round(det['norm_h'], 4),
            },
            'sheet_type':       sheet_type,
            'item_role':        det['item_role'],
            'layer_number':     det['layer_number'],
            'diameter_mm':      det['diameter_mm'],
            'spacing_mm':       det['spacing_mm'],
            'length_mm':        det['length_mm'],
            'quantity':         None,
            'quantity_source':  'unknown',
            'label_confidence': det['confidence'],
            'status':           'needs_review',
            'pass':             'reversed_token',
            'reasoning_note':   reasoning,
        })

    return instances, debug_list
