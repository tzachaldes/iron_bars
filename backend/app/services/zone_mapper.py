# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
zone_mapper.py  —  Panel detection, axis assignment, zone grouping, coverage reporting
======================================================================================

PANEL AXIS DETECTION
--------------------
Axis (X or Y) is extracted directly from the panel title string, e.g.:
    "ST-(6083-01)-(97-A)-FD-M2-T-X-L.1"  →  panel_axis = "X"
    "ST-(6083-01)-(97-A)-FD-M2-T-Y-L.2"  →  panel_axis = "Y"

panel_axis is stored separately from inferred bar orientation.
It is never inferred from label spread — title string is the primary source.

PANEL BOUNDARY DETECTION
------------------------
Panel left edges come from the first column of repeated row-axis labels
(e.g. EE repeated 4× → one x-position per panel).
Panel right edge = next panel's left edge.

ENGINEERING GROUPING
--------------------
group key = (panel_id, band_index, diameter_mm, spacing_mm, length_mm_exact)
L=900 ≠ L=1200, always. No length bucketing.

COVERAGE REPORT
---------------
Per-panel and per-axis label counts.
Empty or near-empty panels emit coverage_warning with specific reason.

Known drawing pattern: Y-axis reinforcement details may be deferred to a
separate sheet (e.g. cross-reference note "ברזל תחתון R2-B"). The report
captures this with warning_reason = "Y-axis panel(s) have 0 labels …".
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

# ── Tunable parameters ────────────────────────────────────────────────────────

BAND_GAP_FACTOR:   float = 2.5
BAND_MIN_GAP:      float = 0.03
PANEL_EE_BUFFER:   float = 0.007
TITLE_BLOCK_X:     float = 0.920
PLAN_Y_MIN:        float = 0.10
PLAN_Y_MAX:        float = 0.660
LOW_COVERAGE_THRESHOLD: int = 2  # panels with ≤ this many labels get a warning

# ── Regex patterns ────────────────────────────────────────────────────────────

_DIR_CTRL = re.compile(r'[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u202c]')

# Title pattern: ST-…-T-{X|Y}-L.{1-4}
# Captures (1)=axis letter, (2)=layer digit
_TITLE_RE = re.compile(
    r'ST-.*?-T?-?([XY])-L\.([1-4])',
    re.IGNORECASE,
)
_GRID_ROW_RE = re.compile(r'^[A-Z]{2}$')   # "EE", "FF" …


def _clean(t: str) -> str:
    return _DIR_CTRL.sub('', t).strip()


# ── Output dataclasses ────────────────────────────────────────────────────────

@dataclass
class PanelDef:
    """One detected plan panel."""
    panel_id:    str    # "L.1" … "L.4"
    panel_axis:  str    # "X" | "Y"  — from title string, NOT inferred
    layer:       int    # 1 … 4
    x_min:       float  # normalised
    x_max:       float
    y_min:       float
    y_max:       float
    title_text:  str    # full raw title string for traceability
    title_nx:    float  # where the title was found
    detection_method: str

    def to_dict(self) -> dict:
        return {
            'panel_id':   self.panel_id,
            'panel_axis': self.panel_axis,
            'layer':      self.layer,
            'x_min':      round(self.x_min, 4),
            'x_max':      round(self.x_max, 4),
            'y_min':      round(self.y_min, 4),
            'y_max':      round(self.y_max, 4),
            'title_text': self.title_text,
            'detection_method': self.detection_method,
        }


@dataclass
class ZoneAssignment:
    serial:              int
    panel_id:            str
    panel_axis:          str    # "X" | "Y" — from title, not inferred
    panel_layer:         int
    band_index:          int
    zone_id:             str    # "L.1_B0"
    cluster_id:          str    # "L.1_B0_18@15_L900"
    bar_orientation:     str    # "X" | "Y" — inferred from label spread (secondary)
    panel_bbox:          dict
    zone_bbox:           dict
    label_pos_in_panel:  dict   # {x: 0..1, y: 0..1} normalised within panel
    reasoning:           str


@dataclass
class CoverageReport:
    """Axis-aware coverage report for the whole upload.

    extraction_status per panel:
      "extracted"  — labels were directly parsed from this panel on this sheet
      "unresolved" — panel exists on this sheet but no labels were extracted
                     (does NOT mean bars are absent — only that the parser
                      found nothing; they may be on another sheet, or the
                      parser may have missed them)

    evidence_level per panel:
      "direct"     — labels extracted directly from this sheet
      "referenced" — a cross-sheet reference note was detected (e.g. R2-B);
                     the reference does not prove absence, only that another
                     sheet is related
      "none"       — no labels and no cross-ref detected
    """
    total_labels:    int
    per_panel:       list[dict]   # see per-panel field definitions below
    per_axis:        dict         # {"X": {label_count, cluster_count, panels}, "Y": {…}}
    x_label_count:   int
    y_label_count:   int
    x_cluster_count: int
    y_cluster_count: int
    unresolved_panels:    list[str]   # panel_ids where extraction_status = "unresolved"
    low_coverage_panels:  list[str]
    has_coverage_warning: bool
    coverage_warning_summary: str


# ── Panel detection ───────────────────────────────────────────────────────────

def detect_panels(pdf_path: str) -> list[PanelDef]:
    """
    Detect plan panels from the PDF page structural text.

    Algorithm:
      1. Find repeated two-letter row-axis labels (EE, FF …) — their x-positions
         give panel left edges.
      2. Find panel title strings containing -X- or -Y- and -L.N — these give
         panel_axis, layer, and panel naming.
      3. Match each panel left edge to its nearest title by x proximity.

    Returns list sorted left → right.
    """
    import pdfplumber

    with pdfplumber.open(pdf_path) as pdf:
        page  = pdf.pages[0]
        pw    = page.width
        ph    = page.height
        words = page.extract_words(x_tolerance=3, y_tolerance=3)

    spans = [
        {'text': _clean(w['text']),
         'x0': w['x0'], 'y0': w['top'], 'x1': w['x1'],
         'nx': w['x0'] / pw, 'ny': w['top'] / ph}
        for w in words if _clean(w['text'])
    ]

    # ── Step 1: repeated row-axis labels → panel left edges ──────────────────
    row_label_xs: dict[str, list[float]] = defaultdict(list)
    for s in spans:
        if _GRID_ROW_RE.match(s['text']) and PLAN_Y_MIN <= s['ny'] <= PLAN_Y_MAX:
            row_label_xs[s['text']].append(s['nx'])

    # Pick label with most repetitions
    best_label = max(row_label_xs, key=lambda k: len(row_label_xs[k]), default=None)
    if best_label is None:
        return []

    panel_left_xs = sorted(set(round(x, 4) for x in row_label_xs[best_label]))
    n_panels      = len(panel_left_xs)

    # ── Step 2: panel titles with axis ───────────────────────────────────────
    titles: list[dict] = []
    for s in spans:
        m = _TITLE_RE.search(s['text'])
        if m and s['ny'] > 0.50 and s['nx'] < TITLE_BLOCK_X:
            titles.append({
                'panel_id':   f"L.{m.group(2)}",
                'panel_axis': m.group(1).upper(),   # "X" or "Y" — from title string
                'layer':      int(m.group(2)),
                'nx':         s['nx'],
                'text':       s['text'],
            })

    # Sort titles left → right
    titles.sort(key=lambda t: t['nx'])

    # ── Step 3: match panel left edges to titles ──────────────────────────────
    panels: list[PanelDef] = []
    for i, left_x in enumerate(panel_left_xs):
        right_x = panel_left_xs[i + 1] if i + 1 < n_panels else TITLE_BLOCK_X
        x_min   = left_x - PANEL_EE_BUFFER
        x_max   = right_x
        center  = (x_min + x_max) / 2.0

        # Nearest title by distance from panel center
        nearest = min(titles, key=lambda t: abs(t['nx'] - center)) if titles else None

        if nearest:
            pid    = nearest['panel_id']
            axis   = nearest['panel_axis']
            layer  = nearest['layer']
            ttxt   = nearest['text']
            tnx    = nearest['nx']
            method = f"row-label '{best_label}' (×{n_panels}) + title '{pid}' at nx={tnx:.4f}"
        else:
            pid    = f"P{i}"
            axis   = "X"   # cannot determine — should not happen
            layer  = i + 1
            ttxt   = ""
            tnx    = center
            method = f"row-label '{best_label}' (×{n_panels}), no title matched"

        panels.append(PanelDef(
            panel_id=pid, panel_axis=axis, layer=layer,
            x_min=round(x_min, 4), x_max=round(x_max, 4),
            y_min=PLAN_Y_MIN, y_max=PLAN_Y_MAX,
            title_text=ttxt, title_nx=round(tnx, 4),
            detection_method=method,
        ))

    return panels


# ── Internal helpers ──────────────────────────────────────────────────────────

def _detect_band_boundaries(ny_vals: list[float]) -> list[float]:
    if not ny_vals:
        return [0.0, 1.0]
    sv = sorted(ny_vals)
    if len(sv) == 1:
        return [0.0, 1.0]
    gaps   = [sv[i + 1] - sv[i] for i in range(len(sv) - 1)]
    median = sorted(gaps)[len(gaps) // 2]
    thresh = max(median * BAND_GAP_FACTOR, BAND_MIN_GAP)
    bounds = [0.0]
    for i, g in enumerate(gaps):
        if g > thresh:
            bounds.append((sv[i] + sv[i + 1]) / 2.0)
    bounds.append(1.0)
    return bounds


def _band_index(ny: float, bounds: list[float]) -> int:
    for i in range(len(bounds) - 1):
        if bounds[i] <= ny < bounds[i + 1]:
            return i
    return len(bounds) - 2


def _assign_panel(nx: float, panels: list[PanelDef]) -> PanelDef:
    for p in panels:
        if p.x_min <= nx < p.x_max:
            return p
    return min(panels, key=lambda p: abs((p.x_min + p.x_max) / 2 - nx))


def _panels_from_gap(detections: list[dict]) -> list[PanelDef]:
    """Fallback if structural detection fails."""
    nxs    = sorted(d['nx'] for d in detections)
    gaps   = [nxs[i + 1] - nxs[i] for i in range(len(nxs) - 1)] if len(nxs) > 1 else []
    median = sorted(gaps)[len(gaps) // 2] if gaps else 0
    thresh = max(median * 3.0, 0.05)
    bounds = [0.0]
    for i, g in enumerate(gaps):
        if g > thresh:
            bounds.append((nxs[i] + nxs[i + 1]) / 2.0)
    bounds.append(1.0)
    return [
        PanelDef(panel_id=f"P{i}", panel_axis="X", layer=i + 1,
                 x_min=bounds[i], x_max=bounds[i + 1],
                 y_min=0.0, y_max=1.0, title_text="", title_nx=0.0,
                 detection_method="x-gap-fallback")
        for i in range(len(bounds) - 1)
    ]


# ── Zone assignment ───────────────────────────────────────────────────────────

def assign_zones(
    detections: list[dict],
    panels:     Optional[list[PanelDef]] = None,
    pdf_path:   Optional[str] = None,
) -> list[ZoneAssignment]:
    """
    Assign every parsed label to panel, band, zone, and engineering group.

    Parameters
    ----------
    detections : list[dict] — each must have serial, nx, ny,
                 diameter_mm, spacing_mm, length_mm
    panels     : optional pre-detected panels from detect_panels()
    pdf_path   : used for structural panel detection if panels=None

    Returns
    -------
    list[ZoneAssignment] — same order as detections
    """
    if not detections:
        return []

    # Resolve panels
    if panels is None:
        panels = (detect_panels(pdf_path) if pdf_path else []) or _panels_from_gap(detections)

    # Panel index per detection
    for d in detections:
        d['_p'] = _assign_panel(d['nx'], panels)

    # Band boundaries per panel
    by_panel: dict[str, list[dict]] = defaultdict(list)
    for d in detections:
        by_panel[d['_p'].panel_id].append(d)

    band_bounds: dict[str, list[float]] = {
        pid: _detect_band_boundaries([m['ny'] for m in members])
        for pid, members in by_panel.items()
    }

    for d in detections:
        pid       = d['_p'].panel_id
        d['_b']   = _band_index(d['ny'], band_bounds.get(pid, [0.0, 1.0]))

    # Engineering group key
    def _gkey(d: dict) -> tuple:
        return (d['_p'].panel_id, d['_b'],
                int(d['diameter_mm']), int(d['spacing_mm']), int(d['length_mm']))

    by_group: dict[tuple, list[dict]] = defaultdict(list)
    for d in detections:
        by_group[_gkey(d)].append(d)

    # Bar orientation — inferred from label spread (secondary, not panel_axis)
    group_orient:  dict[tuple, str] = {}
    panel_spread:  dict[str, str]   = {}

    for key, members in by_group.items():
        if len(members) >= 2:
            dx = max(m['nx'] for m in members) - min(m['nx'] for m in members)
            dy = max(m['ny'] for m in members) - min(m['ny'] for m in members)
            orient = 'X' if dx >= dy else 'Y'
            group_orient[key] = orient
            panel_spread[key[0]] = orient
        else:
            group_orient[key] = None  # resolve below

    for key in group_orient:
        if group_orient[key] is None:
            pid = key[0]
            p   = next((pp for pp in panels if pp.panel_id == pid), None)
            # Use panel_axis as secondary, then panel spread, then 'X'
            group_orient[key] = panel_spread.get(pid, p.panel_axis if p else 'X')

    # Zone bboxes
    zone_bboxes: dict[tuple[str, int], dict] = {}
    for pid, members in by_panel.items():
        p   = members[0]['_p']
        bby = band_bounds.get(pid, [0.0, 1.0])
        for bidx in range(len(bby) - 1):
            zone_bboxes[(pid, bidx)] = {
                'x_min': p.x_min, 'y_min': bby[bidx],
                'x_max': p.x_max, 'y_max': bby[bidx + 1],
            }

    def _cid(key: tuple) -> str:
        pid, bidx, dia, spc_mm, l_mm = key
        return f"{pid}_B{bidx}_{dia}@{spc_mm // 10}_L{l_mm}"

    def _pos(nx: float, ny: float, p: PanelDef, bby: list[float], bidx: int) -> dict:
        pw = p.x_max - p.x_min
        ph = bby[bidx + 1] - bby[bidx] if bidx + 1 < len(bby) else 1.0
        return {
            'x': round(max(0.0, min(1.0, (nx - p.x_min) / pw)) if pw > 0 else 0.5, 4),
            'y': round(max(0.0, min(1.0, (ny - bby[bidx]) / ph)) if ph > 0 else 0.5, 4),
        }

    results: list[ZoneAssignment] = []
    for d in detections:
        p      = d['_p']
        bidx   = d['_b']
        key    = _gkey(d)
        pid    = p.panel_id
        zid    = f"{pid}_B{bidx}"
        cid    = _cid(key)
        orient = group_orient[key]
        zbbox  = zone_bboxes.get((pid, bidx), {
            'x_min': p.x_min, 'y_min': 0.0,
            'x_max': p.x_max, 'y_max': 1.0,
        })
        bby    = band_bounds.get(pid, [0.0, 1.0])
        lpos   = _pos(d['nx'], d['ny'], p, bby, bidx)
        n      = len(by_group[key])

        reasoning = (
            f"PANEL {pid} (axis={p.panel_axis}, layer={p.layer}): "
            f"detected from '{p.title_text}' via {p.detection_method}. "
            f"nx={d['nx']:.4f} ∈ [{p.x_min:.4f}, {p.x_max:.4f}]. "
            f"panel_axis={p.panel_axis} (from title string — primary). "
            f"BAND B{bidx}: ny={d['ny']:.4f} ∈ [{zbbox['y_min']:.4f}, {zbbox['y_max']:.4f}]. "
            f"ENGINEERING GROUP Ø{d['diameter_mm']}mm @{d['spacing_mm']}mm "
            f"L={d['length_mm']}mm — exact, no bucketing. "
            f"bar_orientation={orient} "
            f"({'label-spread inference' if n > 1 else 'panel_axis fallback'}). "
            f"CLUSTER {cid}: {n} member(s)."
        )

        results.append(ZoneAssignment(
            serial=d['serial'],
            panel_id=pid,
            panel_axis=p.panel_axis,
            panel_layer=p.layer,
            band_index=bidx,
            zone_id=zid,
            cluster_id=cid,
            bar_orientation=orient,
            panel_bbox={k: round(v, 4) for k, v in {
                'x_min': p.x_min, 'y_min': p.y_min,
                'x_max': p.x_max, 'y_max': p.y_max,
            }.items()},
            zone_bbox={k: round(v, 4) for k, v in zbbox.items()},
            label_pos_in_panel=lpos,
            reasoning=reasoning,
        ))

        d.pop('_p', None)
        d.pop('_b', None)

    return results


# ── Coverage report ───────────────────────────────────────────────────────────

def build_coverage_report(
    panels:      list[PanelDef],
    assignments: list[ZoneAssignment],
    cross_refs:  Optional[list] = None,   # list[CrossRef] from cross_ref_detector
) -> CoverageReport:
    """
    Build per-panel and per-axis coverage report.

    SEMANTIC CORRECTNESS
    --------------------
    Zero extracted labels in a panel does NOT mean bars are absent.
    It means the parser found nothing — which could be because:
      (a) bars are specified on another sheet (cross-ref note present), OR
      (b) bars are on this sheet but the parser missed them, OR
      (c) bars genuinely aren't specified here for this revision

    The report captures what is KNOWN (extracted) vs what is UNRESOLVED.
    It never asserts that Y reinforcement is absent or located elsewhere.

    Per-panel fields
    ----------------
    extraction_status : "extracted" | "unresolved"
        "extracted"  — at least one label was directly parsed from this panel
        "unresolved" — panel exists but zero labels extracted;
                       Y panels on this sheet are legitimate plan views even
                       with 0 extracted labels — they are unresolved, not absent

    evidence_level : "direct" | "referenced" | "none"
        "direct"     — labels extracted from this sheet
        "referenced" — a cross-sheet reference note was found (e.g. R2-B);
                       this is a clue, not proof of location
        "none"       — no labels and no cross-ref detected

    referenced_sheet_id : str | None
        The sheet ID from a detected cross-ref, if any.
        Presence means a note exists — it does not prove the bars are there
        and not here.
    """
    from collections import defaultdict
    by_panel: dict[str, list[ZoneAssignment]] = defaultdict(list)
    for a in assignments:
        by_panel[a.panel_id].append(a)

    # Collect cross-ref sheet IDs above confidence threshold
    ref_sheet_ids: list[str] = []
    if cross_refs:
        for cr in cross_refs:
            if cr.confidence >= 0.70:
                ref_sheet_ids.append(cr.referenced_sheet_id)

    per_panel_rows   = []
    unresolved_panels = []
    low_panels        = []
    x_labels = y_labels = 0
    x_clusters: set[str] = set()
    y_clusters: set[str] = set()

    for p in panels:
        pid           = p.panel_id
        members       = by_panel.get(pid, [])
        label_count   = len(members)
        clusters      = set(a.cluster_id for a in members)
        cluster_count = len(clusters)

        if p.panel_axis == 'X':
            x_labels   += label_count
            x_clusters |= clusters
        else:
            y_labels   += label_count
            y_clusters |= clusters

        # extraction_status — did the parser find anything in this panel?
        if label_count > 0:
            extraction_status = 'extracted'
            evidence_level    = 'direct'
        else:
            extraction_status = 'unresolved'
            evidence_level    = 'referenced' if ref_sheet_ids else 'none'

        ref_sheet_id = ref_sheet_ids[0] if (extraction_status == 'unresolved' and ref_sheet_ids) else None

        # Warning flag + reason — honest, no false certainty
        warn   = False
        reason = ''
        if extraction_status == 'unresolved':
            warn = True
            unresolved_panels.append(pid)
            if evidence_level == 'referenced':
                reason = (
                    f"Panel {pid} (axis={p.panel_axis}, layer={p.layer}) exists on this sheet "
                    f"but 0 labels were extracted. "
                    f"A cross-sheet reference to '{ref_sheet_id}' was detected in the title block. "
                    f"This does not prove bars are missing from this sheet — "
                    f"they may be on this sheet and missed by the parser, "
                    f"or fully specified in {ref_sheet_id}. Manual verification required."
                )
            else:
                reason = (
                    f"Panel {pid} (axis={p.panel_axis}, layer={p.layer}) exists on this sheet "
                    f"but 0 labels were extracted and no cross-sheet reference was found. "
                    f"Cause unknown — check whether bars are specified in a different format, "
                    f"or whether this panel is intentionally empty for this revision."
                )
        elif label_count <= LOW_COVERAGE_THRESHOLD:
            warn = True
            low_panels.append(pid)
            reason = (
                f"Panel {pid} (axis={p.panel_axis}, layer={p.layer}) "
                f"has only {label_count} label(s) extracted. "
                f"Verify this is the correct count for this zone."
            )

        per_panel_rows.append({
            'panel_id':           pid,
            'panel_axis':         p.panel_axis,
            'layer':              p.layer,
            'label_count':        label_count,
            'cluster_count':      cluster_count,
            'extraction_status':  extraction_status,   # "extracted" | "unresolved"
            'evidence_level':     evidence_level,       # "direct" | "referenced" | "none"
            'referenced_sheet_id': ref_sheet_id,        # clue only — not proof of location
            'coverage_warning':   warn,
            'warning_reason':     reason,
        })

    has_warning = bool(unresolved_panels or low_panels)

    # Summary — preserves epistemic honesty
    directly_extracted = [r for r in per_panel_rows if r['extraction_status'] == 'extracted']
    unresolved_rows    = [r for r in per_panel_rows if r['extraction_status'] == 'unresolved']

    parts = []

    if directly_extracted:
        pids    = [r['panel_id'] for r in directly_extracted]
        total_l = sum(r['label_count'] for r in directly_extracted)
        parts.append(
            f"Directly extracted: {total_l} label(s) from panel(s) {pids}."
        )

    if unresolved_rows:
        for row in unresolved_rows:
            pid  = row['panel_id']
            axis = row['panel_axis']
            ref  = row['referenced_sheet_id']
            if ref:
                parts.append(
                    f"Panel {pid} (axis={axis}): 0 labels extracted — "
                    f"cross-ref note '{ref}' detected (bars may be here or in {ref}; unresolved)."
                )
            else:
                parts.append(
                    f"Panel {pid} (axis={axis}): 0 labels extracted — cause unresolved, no cross-ref found."
                )

    summary = ' | '.join(parts) if parts else 'No labels extracted from any panel.'

    return CoverageReport(
        total_labels=len(assignments),
        per_panel=per_panel_rows,
        per_axis={
            'X': {'label_count': x_labels, 'cluster_count': len(x_clusters),
                  'panels': [p.panel_id for p in panels if p.panel_axis == 'X']},
            'Y': {'label_count': y_labels, 'cluster_count': len(y_clusters),
                  'panels': [p.panel_id for p in panels if p.panel_axis == 'Y']},
        },
        x_label_count=x_labels,
        y_label_count=y_labels,
        x_cluster_count=len(x_clusters),
        y_cluster_count=len(y_clusters),
        unresolved_panels=unresolved_panels,
        low_coverage_panels=low_panels,
        has_coverage_warning=has_warning,
        coverage_warning_summary=summary,
    )

def zone_summary(assignments: list[ZoneAssignment]) -> dict[str, dict]:
    zones: dict[str, dict] = {}
    for a in assignments:
        zid = a.zone_id
        if zid not in zones:
            zones[zid] = {
                'zone_id':    zid,
                'panel_id':   a.panel_id,
                'panel_axis': a.panel_axis,
                'band_index': a.band_index,
                'panel_bbox': a.panel_bbox,
                'zone_bbox':  a.zone_bbox,
                'label_count': 0,
                'clusters':   {},
                'serials':    [],
            }
        z = zones[zid]
        z['label_count'] += 1
        z['serials'].append(a.serial)
        cid = a.cluster_id
        if cid not in z['clusters']:
            z['clusters'][cid] = {
                'cluster_id':      cid,
                'bar_orientation': a.bar_orientation,
                'panel_axis':      a.panel_axis,
                'serials':         [],
                'count':           0,
            }
        z['clusters'][cid]['serials'].append(a.serial)
        z['clusters'][cid]['count'] += 1
    for z in zones.values():
        z['clusters'] = sorted(z['clusters'].values(), key=lambda c: c['cluster_id'])
    return zones
