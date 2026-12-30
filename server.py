# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""server.py — RebarOS UI v2 with quantity calc + interactive table"""
from __future__ import annotations
import io, json, math, os, sys, tempfile, threading, traceback
from pathlib import Path
from flask import Flask, jsonify, render_template_string, request, send_file

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from main import (extract_forward, extract_reversed, generate_overlay,
                  generate_table, run_coverage_enforcement, run_grouping)
_BACKEND = _HERE / "backend"
sys.path.insert(0, str(_BACKEND))
from app.services.pdf_parser import classify_drawing, extract_text_spans
from app.services.zone_mapper import detect_panels, assign_zones, PLAN_Y_MIN, PLAN_Y_MAX
from app.services.cross_ref_detector import detect_cross_refs

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024
_result: dict = {}
_lock = threading.Lock()


# ─── Quantity calculation ────────────────────────────────────────────────────
def _detect_grid_rows(spans: list[dict]) -> dict[str, float]:
    """
    Detect two-letter uppercase structural grid row labels (EE, FF … OO).
    Returns {label: median_ny}. Empty dict if none found (requires ≥2 occurrences).
    """
    import re as _re
    from collections import defaultdict
    _GRID = _re.compile(r'^[A-Z]{2}$')
    hits: dict[str, list[float]] = defaultdict(list)
    for s in spans:
        if _GRID.match(s.get("text", "")):
            hits[s["text"]].append(s.get("ny", 0))
    return {k: sum(v)/len(v) for k, v in hits.items() if len(v) >= 2}


def _detect_dimension_annotations(spans: list[dict]) -> list[dict]:
    """
    Find standalone numeric dimension annotations in the drawing plan area.

    A "dimension annotation" is a 3-5 digit integer that:
      - Appears in the plan area (ny in [PLAN_Y_MIN, PLAN_Y_MAX+margin])
      - Is NOT a rebar property (not matching an extracted label's dia/spc/length)
      - Has at least 2 occurrences or appears near an axis label
      - Has a plausible structural range (100..30000)

    Returns list of {"value_pts": float, "nx": float, "ny": float, "text": str}.
    Note: values are in PDF-pt units at screen scale; multiply by scale_factor to get mm.
    """
    import re as _re
    _NUM = _re.compile(r'^\d{3,5}$')
    REBAR_LENGTHS = {
        300, 365, 400, 460, 500, 600, 650, 700, 760,
        800, 850, 900, 950, 1050, 1100, 1150, 1200, 1220,
        1350, 1400, 1450, 1500,
    }
    annotations = []
    for s in spans:
        if not _NUM.match(s.get("text", "")):
            continue
        val = int(s["text"])
        if val < 100 or val > 30000:
            continue
        if val in REBAR_LENGTHS:
            continue
        ny = s.get("ny", 0)
        if ny < PLAN_Y_MIN - 0.02 or ny > PLAN_Y_MAX + 0.05:
            continue
        annotations.append({
            "value_pts": float(val),
            "nx":        s.get("nx", 0),
            "ny":        ny,
            "text":      s["text"],
        })
    return annotations


def _effective_dist_pts(
    item: dict,
    za,
    panel,
    all_zone_ids_in_panel: set[str],
    grid_rows: dict[str, float],
    dim_annotations: list[dict],
    pw: float,
    ph: float,
) -> tuple[float, str]:
    """
    Compute distribution length in PDF pts using strict priority order:

    Priority A  dimension_matched
        A numeric annotation from the drawing sits within the item's panel
        at a compatible position (same Y-strip for X-bars, same X-column for Y-bars).
        The annotation value is the sub-span in pts at drawing scale.

    Priority B  grid_refined
        Structural grid row labels (EE→OO) define real zone boundaries.
        For multi-band X-axis panels: sum grid-cell heights overlapping the bbox band.
        For the sub-OO strip: distance from last grid row to PLAN_Y_MAX.

    Priority C  panel_span
        Full panel span in the distribution direction.
        Y-axis bars always use this (full panel X-width).
        Single-band X panels use this (no finer geometry available).

    Priority D  none  (no_reliable_span)
        Returned when none of the above yield a non-trivial span.
        Caller must set quantity=None, source="needs_manual_distribution".
    """
    bb   = za.zone_bbox
    axis = za.panel_axis
    item_nx = item["bbox"]["x"]
    item_ny = item["bbox"]["y"]

    eff_y_min = max(bb["y_min"], PLAN_Y_MIN)
    eff_y_max = min(bb["y_max"], PLAN_Y_MAX)
    panel_y   = max(0.0, (min(panel.y_max, PLAN_Y_MAX) - max(panel.y_min, PLAN_Y_MIN)) * ph)
    panel_x   = max(0.0, (panel.x_max - panel.x_min) * pw)

    # ── Priority A: matched dimension annotation ──────────────────────────────
    # For Y-axis bars: look for annotation within the panel X-range, near item ny
    # For X-axis bars: look for annotation within the panel Y-range, near item nx
    best_match_pts: float | None = None
    best_match_dist = float("inf")

    for ann in dim_annotations:
        ann_nx, ann_ny, ann_pts = ann["nx"], ann["ny"], ann["value_pts"]
        # Minimum fraction: annotation must be ≥40% of the relevant panel span.
        # This excludes structural element spacings (100–260 pts) from being
        # mistaken for bar distribution lengths.
        MIN_DIM_FRACTION = 0.40

        if axis == "Y":
            # Annotation should be in this panel's X column, within plan Y range
            if not (panel.x_min - 0.02 <= ann_nx <= panel.x_max + 0.02):
                continue
            if not (PLAN_Y_MIN - 0.02 <= ann_ny <= PLAN_Y_MAX + 0.05):
                continue
            # Must be a plausible sub-span of the panel X-width
            if ann_pts <= 0 or ann_pts > panel_x * 1.05:
                continue
            if ann_pts < MIN_DIM_FRACTION * panel_x:
                continue   # too small → structural spacing, not distribution
            dist = abs(ann_ny - item_ny)
            if dist < best_match_dist:
                best_match_dist = dist
                best_match_pts  = ann_pts
        else:
            # X-axis bar: annotation near item's X position, within panel Y band
            if not (panel.y_min - 0.02 <= ann_ny <= panel.y_max + 0.02):
                continue
            if not (panel.x_min - 0.02 <= ann_nx <= panel.x_max + 0.02):
                continue
            if ann_pts <= 0 or ann_pts > panel_y * 1.05:
                continue
            if ann_pts < MIN_DIM_FRACTION * panel_y:
                continue   # too small → structural spacing, not distribution
            dist = abs(ann_nx - item_nx) + abs(ann_ny - item_ny)
            if dist < best_match_dist:
                best_match_dist = dist
                best_match_pts  = ann_pts

    if best_match_pts is not None:
        return best_match_pts, "dimension_matched"

    # ── Priority C: Y-axis bars always use full panel X-width ─────────────────
    if axis == "Y":
        return panel_x, "panel_span"

    # ── Priority B: grid_refined for X-axis bars ──────────────────────────────
    if grid_rows:
        rows_sorted = sorted(grid_rows.items(), key=lambda x: x[1])
        last_grid_ny = rows_sorted[-1][1]

        # Sub-OO strip: item is below the last grid row
        if eff_y_min >= last_grid_ny - 0.01:
            strip = max(0.0, (PLAN_Y_MAX - last_grid_ny) * ph)
            if strip > 0:
                return strip, "grid_refined"

        # Normal case: sum grid-cell heights that overlap the bbox band
        span = 0.0
        for i in range(len(rows_sorted) - 1):
            _, y1 = rows_sorted[i]
            _, y2 = rows_sorted[i + 1]
            overlap = min(y2, eff_y_max) - max(y1, eff_y_min)
            if overlap > 0:
                span += overlap * ph
        # Gap from PLAN_Y_MIN to first grid row, if band starts before grid
        first_y = rows_sorted[0][1]
        if eff_y_min < first_y and first_y < eff_y_max:
            span += (first_y - eff_y_min) * ph
        if span > 0:
            return span, "grid_refined"

    # ── Priority C: single-band panel → full panel Y span ────────────────────
    if len(all_zone_ids_in_panel) == 1:
        return panel_y, "panel_span"

    # ── Priority D: no reliable span ──────────────────────────────────────────
    return 0.0, "no_reliable_span"


def compute_quantities(
    items: list[dict],
    panels,
    pw: float,
    ph: float,
    scale_factor: float | None = None,
    spans: list[dict] | None = None,
) -> list[dict]:
    """
    Four-priority distribution length model + strict HOLD blocking.

    PRIORITY ORDER (computed in _effective_dist_pts):
      A. dimension_matched  — actual numeric annotation from the drawing
      B. grid_refined       — structural grid row (EE→OO) band span
      C. panel_span         — full panel span (always valid upper bound)
      D. no_reliable_span   — quantity=None, source="needs_manual_distribution"

    HOLD BLOCKING (applied after dist calculation):
      near_hold = True → quantity=None, source="blocked_by_hold"
      Items near a HOLD annotation are NEVER given a computed quantity.
      Proximity: ny±0.035 AND nx±0.12 (tighter than previous ±0.06 ny-only).

    CALIBRATION:
      Mode A (scale_factor provided): quantity = ceil(dist_mm / spacing) + 1
      Mode B (no scale_factor):       quantity = None, source = "uncalibrated_geometry"
    """
    if not items:
        return items

    grid_rows      = _detect_grid_rows(spans) if spans else {}
    dim_annotations = _detect_dimension_annotations(spans) if spans else []
    hold_marks     = [{"nx": s["nx"], "ny": s["ny"]}
                      for s in (spans or []) if s.get("text") == "HOLD"]

    det = [{"serial": i["serial"], "nx": i["bbox"]["x"], "ny": i["bbox"]["y"],
            "diameter_mm": i["diameter_mm"] or 0, "spacing_mm": i["spacing_mm"] or 0,
            "length_mm": i["length_mm"] or 0} for i in items]
    assignments = assign_zones(det, panels=panels)

    zones_per_panel: dict[str, set[str]] = {}
    for za in assignments:
        zones_per_panel.setdefault(za.panel_id, set()).add(za.zone_id)

    for item, za in zip(items, assignments):
        panel = next((p for p in panels if p.panel_id == za.panel_id), None)
        if panel is None:
            continue
        spc = item.get("spacing_mm") or 0

        dist_pts, quality = _effective_dist_pts(
            item, za, panel,
            zones_per_panel.get(za.panel_id, {za.zone_id}),
            grid_rows, dim_annotations, pw, ph,
        )

        # Tighter HOLD check: 2D proximity (ny±0.035 AND nx±0.12)
        near_hold = any(
            abs(h["ny"] - item["bbox"]["y"]) < 0.035
            and abs(h["nx"] - item["bbox"]["x"]) < 0.12
            for h in hold_marks
        )

        raw_dist_mm = round(dist_pts * (25.4 / 72), 1) if dist_pts > 0 else None

        item["zone_bbox"]             = {k: round(v, 5) for k, v in za.zone_bbox.items()}
        item["dist_pts"]              = round(dist_pts, 1)
        item["distribution_quality"]  = quality
        item["near_hold"]             = near_hold

        # ── HOLD blocks quantity regardless of distribution quality ───────────
        if near_hold:
            item["distribution_length_mm"]     = raw_dist_mm
            item["distribution_length_raw_mm"] = raw_dist_mm
            item["quantity"]        = None
            item["quantity_source"] = "blocked_by_hold"
            item["needs_review"]    = True
            item["manual_required"] = True
            item["quantity_note"]   = (
                f"⚠ HOLD zone detected nearby. "
                f"Quantity must be determined by engineer after resolving HOLD. "
                f"Est. dist: {raw_dist_mm} mm at screen scale.")
            continue

        # ── Priority D: no reliable span ──────────────────────────────────────
        if quality == "no_reliable_span" or dist_pts <= 0:
            item["distribution_length_mm"]     = None
            item["distribution_length_raw_mm"] = None
            item["quantity"]        = None
            item["quantity_source"] = "needs_manual_distribution"
            item["needs_review"]    = True
            item["manual_required"] = True
            item["quantity_note"]   = (
                "No reliable structural span detected. "
                "Enter distribution_length_mm manually.")
            continue

        # ── Calibrated (Mode A) ───────────────────────────────────────────────
        if scale_factor is not None and spc > 0:
            real_dist_mm = round(dist_pts * scale_factor, 1)
            item["distribution_length_mm"]     = real_dist_mm
            item["distribution_length_raw_mm"] = raw_dist_mm
            item["quantity"]        = math.ceil(real_dist_mm / spc) + 1
            item["quantity_source"] = "calibrated"
            item["needs_review"]    = False
            item["manual_required"] = False
            item["quantity_note"]   = (
                f"[{quality}] {dist_pts:.0f} pts × {scale_factor:.4f} mm/pt "
                f"= {real_dist_mm:.0f} mm. "
                f"qty = ⌈{real_dist_mm:.0f} ÷ {spc:.0f}⌉ + 1 = {item['quantity']}.")

        # ── Uncalibrated (Mode B) ─────────────────────────────────────────────
        else:
            item["distribution_length_mm"]     = raw_dist_mm
            item["distribution_length_raw_mm"] = raw_dist_mm
            item["quantity"]        = None
            item["quantity_source"] = "uncalibrated_geometry"
            item["needs_review"]    = True
            item["manual_required"] = True
            item["quantity_note"]   = (
                f"[{quality}] ESTIMATE ONLY — NOT CALIBRATED. "
                f"PDF span: {dist_pts:.0f} pts ≈ {raw_dist_mm} mm at screen scale. "
                f"Enter a known real-world dimension to calibrate.")

    return items


def recalculate_with_calibration(
    items: list[dict],
    panels,
    pw: float,
    ph: float,
    scale_factor: float,
) -> list[dict]:
    """
    Apply calibration to all non-manual, non-HOLD items.
    Preserves: manual overrides, HOLD-blocked items, no_reliable_span items.
    """
    for item in items:
        qs = item.get("quantity_source", "")
        if qs in ("manual", "blocked_by_hold", "needs_manual_distribution"):
            continue
        spc      = item.get("spacing_mm") or 0
        dist_pts = item.get("dist_pts", 0.0)
        quality  = item.get("distribution_quality", "bbox_estimate")
        if dist_pts > 0 and spc > 0:
            real_dist_mm = round(dist_pts * scale_factor, 1)
            item["distribution_length_mm"] = real_dist_mm
            item["quantity"]        = math.ceil(real_dist_mm / spc) + 1
            item["quantity_source"] = "calibrated"
            item["needs_review"]    = False
            item["manual_required"] = False
            item["quantity_note"]   = (
                f"[{quality}] {dist_pts:.0f} pts × {scale_factor:.4f} mm/pt "
                f"= {real_dist_mm:.0f} mm. "
                f"qty = ⌈{real_dist_mm:.0f} ÷ {spc:.0f}⌉ + 1 = {item['quantity']}.")
    return items


# ─── HTML single-page app ────────────────────────────────────────────────────
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RebarOS</title>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#0f1117;--bg2:#181d2a;--bg3:#1e2535;--bg4:#252e42;
  --border:#2a3347;--border2:#3a4560;
  --t1:#e8ecf4;--t2:#9aa3b8;--t3:#5a6378;
  --accent:#4e9eff;--green:#2ecc71;--amber:#f59e0b;
  --red:#ef4444;--orange:#f97316;
  --r:6px;--mono:'JetBrains Mono','Fira Code',monospace;
}
body{background:var(--bg);color:var(--t1);font:13px/1.5 -apple-system,'Segoe UI',sans-serif;min-height:100vh}
.hdr{background:var(--bg2);border-bottom:1px solid var(--border);padding:10px 20px;
     display:flex;align-items:center;gap:10px;position:sticky;top:0;z-index:100}
.logo{width:28px;height:28px;background:var(--accent);border-radius:5px;
      display:flex;align-items:center;justify-content:center;font-weight:800;font-size:13px;color:#fff}
.hdr h1{font-size:14px;font-weight:700}
.hdr-right{margin-left:auto;display:flex;align-items:center;gap:8px}
.layout{display:grid;grid-template-columns:280px 1fr;height:calc(100vh - 49px)}
.sidebar{background:var(--bg2);border-right:1px solid var(--border);
         padding:14px;overflow-y:auto;display:flex;flex-direction:column;gap:12px}
.main{display:flex;flex-direction:column;overflow:hidden}
.card{background:var(--bg3);border:1px solid var(--border);border-radius:var(--r);padding:12px}
.card-label{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;
            color:var(--t3);margin-bottom:8px}
.drop{border:2px dashed var(--border);border-radius:var(--r);padding:18px 10px;
      text-align:center;cursor:pointer;transition:all .2s}
.drop:hover,.drop.drag{border-color:var(--accent);background:rgba(78,158,255,.05)}
.drop input{display:none}
#file-name{margin-top:6px;font-size:11px;color:var(--accent);font-family:var(--mono);word-break:break-all}
.btn{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;
     padding:8px 12px;border:none;border-radius:var(--r);font-size:13px;font-weight:600;
     cursor:pointer;transition:filter .15s,opacity .15s}
.btn:disabled{opacity:.4;cursor:not-allowed}
.btn-primary{background:var(--accent);color:#fff}
.btn-primary:hover:not(:disabled){filter:brightness(1.1)}
.btn-sm{background:var(--bg);border:1px solid var(--border);color:var(--t1);
        padding:6px 10px;width:auto;font-size:11px}
.btn-sm:hover{border-color:var(--accent);color:var(--accent)}
#prog-wrap{display:none;margin-top:7px}
.prog-track{height:3px;border-radius:2px;background:var(--bg);overflow:hidden;margin-bottom:4px}
.prog-fill{height:100%;width:0%;background:var(--accent);transition:width .4s ease}
.prog-msg{font-size:10px;color:var(--t2);font-family:var(--mono)}
.chips{display:flex;gap:5px;flex-wrap:wrap}
.chip{padding:3px 9px;border-radius:20px;font-size:10px;font-weight:600}
.c-tot{background:rgba(78,158,255,.12);color:var(--accent)}
.c-x{background:rgba(46,204,113,.12);color:var(--green)}
.c-y{background:rgba(249,115,22,.12);color:var(--orange)}
.c-ph{background:rgba(239,68,68,.12);color:var(--red)}
.c-ok{background:rgba(46,204,113,.12);color:var(--green)}
/* overlay pane */
.top-pane{flex:0 0 320px;display:flex;flex-direction:column;
          border-bottom:3px solid var(--border2)}
.pane-lbl{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;
          color:var(--t3);padding:6px 14px 0}
.ov-wrap{flex:1;min-height:0;overflow:hidden;background:#000;position:relative}
#ov-img{display:none;max-width:100%;max-height:100%;object-fit:contain}
#mk-svg{position:absolute;top:0;left:0;width:100%;height:100%;pointer-events:none}
#mk-svg .mk{pointer-events:all;cursor:pointer}
/* table pane */
.tbl-pane{flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden}
.tbl-bar{padding:6px 12px;display:flex;align-items:center;gap:8px;
         border-bottom:1px solid var(--border);background:var(--bg2)}
.tbl-wrap{flex:1;overflow:auto}
table{width:100%;border-collapse:collapse;font-size:11px;white-space:nowrap}
thead{position:sticky;top:0;z-index:2}
th{background:var(--bg3);padding:5px 8px;text-align:left;font-size:10px;
   text-transform:uppercase;letter-spacing:.05em;color:var(--t3);
   border-bottom:1px solid var(--border);font-weight:600}
td{padding:4px 7px;border-bottom:1px solid var(--border);vertical-align:middle}
tr.x-row{background:rgba(78,158,255,.025)}
tr.y-row{background:rgba(249,115,22,.025)}
tr.sel{background:rgba(78,158,255,.2)!important;outline:1px solid var(--accent)}
tr.hold-row td:first-child::after{content:'⚠';color:var(--amber);font-size:9px;margin-left:3px}
tr:hover:not(.sel){background:var(--bg3);cursor:pointer}
.badge{padding:1px 6px;border-radius:8px;font-size:9px;font-weight:700}
.bx{background:rgba(46,204,113,.15);color:var(--green)}
.by{background:rgba(249,115,22,.15);color:var(--orange)}
.bnr{background:rgba(245,158,11,.15);color:var(--amber)}
.bge{background:rgba(78,158,255,.15);color:var(--accent)}
.bph{background:rgba(239,68,68,.15);color:var(--red)}
.mono{font-family:var(--mono)}
.ni{background:var(--bg);border:1px solid var(--border2);color:var(--t1);
    border-radius:3px;padding:1px 4px;font-family:var(--mono);font-size:10px}
.err-box{background:rgba(239,68,68,.08);border:1px solid rgba(239,68,68,.3);
         border-radius:var(--r);padding:8px 10px;color:var(--red);
         font-family:var(--mono);font-size:10px;white-space:pre-wrap;display:none;margin-top:8px}
.resize-h{height:5px;background:var(--border);cursor:row-resize;flex-shrink:0;
          display:flex;align-items:center;justify-content:center}
.resize-h::after{content:'';width:28px;height:2px;background:var(--border2);border-radius:1px}
</style>
</head>
<body>
<div class="hdr">
  <div class="logo">R</div>
  <h1>RebarOS</h1>
  <span style="color:var(--t3);font-size:11px">review</span>
  <div class="hdr-right">
    <button class="btn btn-sm" onclick="dl('xlsx')">⬇ Excel</button>
    <button class="btn btn-sm" onclick="dl('json')">⬇ JSON</button>
    <button class="btn btn-sm" onclick="dl('png')">⬇ Overlay</button>
  </div>
</div>

<div class="layout">
<div class="sidebar">
  <div class="card">
    <div class="card-label">PDF</div>
    <div class="drop" id="drop" onclick="document.getElementById('fi').click()">
      <div style="font-size:22px">📄</div>
      <div style="color:var(--t2);font-size:12px">Click or drag PDF</div>
      <input type="file" id="fi" accept=".pdf">
    </div>
    <div id="file-name"></div>
  </div>
  <div class="card">
    <div class="card-label">Run</div>
    <button class="btn btn-primary" id="run-btn" disabled onclick="runPipeline()">▶ Run pipeline</button>
    <div id="prog-wrap">
      <div class="prog-track"><div class="prog-fill" id="prog-fill"></div></div>
      <div class="prog-msg" id="prog-msg">…</div>
    </div>
    <div class="err-box" id="err-box"></div>
  </div>
  <div class="card" id="sum-card" style="display:none">
    <div class="card-label">Summary</div>
    <div class="chips" id="chips"></div>
    <div id="qty-line" style="margin-top:8px;font-size:11px;color:var(--t2)"></div>
  </div>
  <div class="card" id="cal-card" style="display:none">
    <div class="card-label">⚖ Calibrate scale</div>
    <div style="font-size:11px;color:var(--t2);margin-bottom:8px">
      Enter one known real dimension to convert PDF geometry to real-world mm.
    </div>
    <div style="display:flex;flex-direction:column;gap:6px">
      <label style="font-size:10px;color:var(--t3)">Reference panel</label>
      <select id="cal-panel" class="ni" style="width:100%"></select>
      <label style="font-size:10px;color:var(--t3)">Measured axis</label>
      <select id="cal-axis" class="ni" style="width:100%">
        <option value="Y">Y-span (height of panel plan area)</option>
        <option value="X">X-span (width of panel plan area)</option>
      </select>
      <label style="font-size:10px;color:var(--t3)">Known real-world length (mm)</label>
      <input id="cal-mm" class="ni" type="number" placeholder="e.g. 12500" style="width:100%">
      <button class="btn btn-primary" onclick="applyCalibration()" style="margin-top:4px">
        Apply calibration
      </button>
      <div id="cal-result" style="font-size:10px;color:var(--green);display:none"></div>
    </div>
  </div>
  <div class="card" id="sel-card" style="display:none">
    <div class="card-label">Selected</div>
    <div id="sel-detail" style="font-size:11px;color:var(--t2);line-height:1.75"></div>
  </div>
</div>

<div class="main">
  <div class="top-pane" id="top-pane">
    <div class="pane-lbl">Overlay — click marker to select row</div>
    <div class="ov-wrap">
      <div id="ov-ph" style="display:flex;align-items:center;justify-content:center;
           height:100%;color:var(--t3);font-size:12px">Run the pipeline</div>
      <img id="ov-img" alt="">
      <svg id="mk-svg" viewBox="0 0 1 1" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
  </div>
  <div class="resize-h" id="rh"></div>
  <div class="tbl-pane">
    <div class="tbl-bar">
      <span class="pane-lbl" style="padding:0">Items — click row to highlight marker</span>
      <span id="tbl-ct" style="color:var(--t3);font-size:10px;margin-left:auto"></span>
    </div>
    <div class="tbl-wrap" id="tbl-wrap">
      <div style="padding:20px;color:var(--t3);font-size:12px;text-align:center">Run the pipeline</div>
    </div>
  </div>
</div>
</div>

<script>
let allItems=[], pageDims={w:1,h:1}, selSerial=null, selectedFile=null;

// file input
const fi=document.getElementById('fi'), drop=document.getElementById('drop');
fi.addEventListener('change',()=>fi.files[0]&&setFile(fi.files[0]));
drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('drag')});
drop.addEventListener('dragleave',()=>drop.classList.remove('drag'));
drop.addEventListener('drop',e=>{
  e.preventDefault();drop.classList.remove('drag');
  const f=e.dataTransfer.files[0];
  if(f&&f.name.endsWith('.pdf'))setFile(f);
});
function setFile(f){
  selectedFile=f;
  document.getElementById('file-name').textContent=f.name;
  document.getElementById('run-btn').disabled=false;
}

function setProgress(pct,msg){
  document.getElementById('prog-fill').style.width=pct+'%';
  document.getElementById('prog-msg').textContent=msg;
}

async function runPipeline(){
  if(!selectedFile)return;
  document.getElementById('run-btn').disabled=true;
  document.getElementById('prog-wrap').style.display='block';
  document.getElementById('err-box').style.display='none';
  setProgress(5,'Uploading...');
  try{
    const form=new FormData();
    form.append('pdf',selectedFile);
    setProgress(15,'Extracting labels...');
    const res=await fetch('/run',{method:'POST',body:form});
    setProgress(85,'Rendering...');
    const data=await res.json();
    if(!res.ok||data.error)throw new Error(data.error||'Failed');
    setProgress(100,'Done');
    allItems=data.items; pageDims=data.page_dims;
    renderSummary(data.summary);
    renderTable(allItems);
    renderOverlay(allItems,data.panels,pageDims);
  }catch(e){
    document.getElementById('err-box').textContent=e.message;
    document.getElementById('err-box').style.display='block';
    setProgress(0,'Error');
  }finally{
    document.getElementById('run-btn').disabled=false;
  }
}

function renderSummary(s,panels){
  document.getElementById('sum-card').style.display='block';
  document.getElementById('chips').innerHTML=`
    <span class="chip c-tot">⬡ ${s.total_items}</span>
    <span class="chip c-x">X: ${s.x_items}</span>
    <span class="chip c-y">Y: ${s.y_items}</span>
    ${s.placeholders?`<span class="chip c-ph">⚠ ${s.placeholders}</span>`:''}
    <span class="chip ${s.valid?'c-ok':'c-ph'}">${s.valid?'✓':'✗'} ${s.rendered}</span>`;
  // Populate calibration panel dropdown
  if(panels){
    const sel=document.getElementById('cal-panel');
    sel.innerHTML=panels.map(p=>`<option value="${p.panel_id}">${p.panel_id} (${p.panel_axis})</option>`).join('');
    document.getElementById('cal-card').style.display='block';
  }
}
    s.qty_uncalib > 0
      ? `<span style="color:var(--amber)">⚠ ${s.qty_uncalib} items need calibration or manual qty</span>`
      : `<span style="color:var(--green)">✓ All quantities resolved (${s.qty_computed})</span>`;
}

function renderTable(items){
  document.getElementById('tbl-ct').textContent=items.length+' items';
  const HDRS=['#','Panel','Ax','Lyr','Role','Ø','Spc','Bar L','Dist L','Dist Q','Qty','Src','Conf','Zone'];
  let h=`<table><thead><tr>${HDRS.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>`;
  for(const i of items){
    const isph=i.item_kind==='placeholder';
    const rc=isph?'':(i.panel_axis==='Y'?'y-row':'x-row');
    const ab=isph?`<span class="badge bph">PH</span>`
                 :`<span class="badge ${i.panel_axis==='Y'?'by':'bx'}">${i.panel_axis}</span>`;
    const qs=i.quantity_source;
    const uncalib = qs === 'uncalibrated_geometry';
    const qb = uncalib
      ? `<span class="badge bph" title="${i.quantity_note||''}">⚠ unset</span>`
      : qs==='calibrated'
      ? `<span class="badge bge" title="${i.quantity_note||''}">cal</span>`
      : qs==='manual'
      ? `<span class="badge bx">man</span>`
      : qs==='calculated'
      ? `<span class="badge bge">calc</span>`
      : `<span class="badge bnr">?</span>`;
    const qCell=isph?'—':uncalib
      ?`<div style="display:flex;align-items:center;gap:3px">
          <span style="color:var(--amber);font-size:10px;font-style:italic"
            title="${(i.quantity_note||'').replace(/"/g,'&quot;')}">—</span>
          ${qb}</div>`
      :`<div style="display:flex;align-items:center;gap:3px">
          <input class="ni" style="width:50px" type="number" value="${i.quantity!=null?i.quantity:''}"
            onchange="updQty(${i.serial},this.value)" placeholder="—">
          ${qb}</div>`;
    const distLabel = i.distribution_length_mm!=null
      ? (uncalib ? `~${i.distribution_length_mm}` : `${i.distribution_length_mm}`)
      : '';
    const dCell=isph?'—':`<div style="display:flex;align-items:center;gap:2px">
      <input class="ni" style="width:62px" type="number"
        value="${distLabel}"
        onchange="updDist(${i.serial},this.value)"
        placeholder="mm" title="${(i.quantity_note||'').replace(/"/g,'&quot;')}"
        style="${uncalib?'border-color:var(--amber)':''}">
      ${uncalib?'<span style="color:var(--amber);font-size:9px" title="estimate only">≈</span>':''}</div>`;
    const role=(i.item_role||'').replace('_rebar','').replace('_',' ');
    const conf=i.confidence?Math.round(i.confidence*100)+'%':'';
    const dq = i.distribution_quality || '';
    const holdFlag = i.near_hold ? '<span title="HOLD area nearby" style="color:var(--amber);margin-left:3px">⚠</span>' : '';
    const dqBadge = dq==='panel_span'
      ? `<span class="badge bx" title="Full panel span — structurally unambiguous">PS</span>`
      : dq==='grid_refined'
      ? `<span class="badge bge" title="Refined from structural grid row positions">GR</span>`
      : dq==='bbox_estimate'
      ? `<span class="badge bnr" title="Label-gap band estimate — least accurate">BE</span>`
      : `<span class="badge bnr">?</span>`;
    h+=`<tr class="${rc}${i.near_hold?' hold-row':''}" data-serial="${i.serial}" onclick="selRow(${i.serial})">
      <td class="mono">${i.serial}</td>
      <td class="mono">${i.panel_id||'—'}</td>
      <td>${ab}</td>
      <td class="mono">${i.layer_number||'—'}</td>
      <td>${role}</td>
      <td class="mono">${i.diameter_mm||'—'}</td>
      <td class="mono">${i.spacing_mm||'—'}</td>
      <td class="mono">${i.length_mm||'—'}</td>
      <td>${dCell}</td>
      <td>${dqBadge}${holdFlag}</td>
      <td>${qCell}</td>
      <td style="font-size:9px;color:var(--t3)">${(qs||'').replace(/_/g,' ')}</td>
      <td class="mono">${conf}</td>
      <td style="font-size:9px;color:var(--t3)">${i.zone_id||'—'}</td>
    </tr>`;
  }
  h+='</tbody></table>';
  document.getElementById('tbl-wrap').innerHTML=h;
}

function renderOverlay(items,panels,dims){
  document.getElementById('ov-ph').style.display='none';
  const img=document.getElementById('ov-img');
  img.style.display='block';
  img.src='/result/overlay.png?t='+Date.now();
  img.onload=()=>drawMarkers(items,dims);
  if(img.complete)drawMarkers(items,dims);
}

function drawMarkers(items,dims){
  const svg=document.getElementById('mk-svg');
  svg.setAttribute('viewBox',`0 0 ${dims.w} ${dims.h}`);
  const COL={X:'#4e9eff',Y:'#f97316','':'#aaa'};
  let h='';
  for(const i of items){
    const b=i.bbox, cx=b.x*dims.w, cy=b.y*dims.h;
    const isph=i.item_kind==='placeholder';
    const col=isph?'#ef4444':(COL[i.panel_axis]||'#aaa');
    const r=i.source==='reversed_column'?20:14;
    if(isph){
      h+=`<g class="mk" data-s="${i.serial}" onclick="selMk(${i.serial})">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="${col}" fill-opacity=".12" stroke="${col}" stroke-width="2.5"/>
        <line x1="${cx-8}" y1="${cy-8}" x2="${cx+8}" y2="${cy+8}" stroke="${col}" stroke-width="3.5"/>
        <line x1="${cx+8}" y1="${cy-8}" x2="${cx-8}" y2="${cy+8}" stroke="${col}" stroke-width="3.5"/>
      </g>`;
    } else {
      h+=`<g class="mk" data-s="${i.serial}" onclick="selMk(${i.serial})">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="${col}" fill-opacity=".15"
          stroke="${col}" stroke-width="2.5" id="mk${i.serial}"/>
        <text x="${cx}" y="${cy+4}" text-anchor="middle" fill="white"
          font-size="14" font-weight="700" font-family="monospace">${i.serial}</text>
      </g>`;
    }
  }
  svg.innerHTML=h;
}

function selRow(s){applySelection(s);}
function selMk(s){
  applySelection(s);
  const row=document.querySelector(`tr[data-serial="${s}"]`);
  if(row)row.scrollIntoView({block:'nearest',behavior:'smooth'});
}
function applySelection(s){
  selSerial=s;
  document.querySelectorAll('tr.sel').forEach(r=>r.classList.remove('sel'));
  const row=document.querySelector(`tr[data-serial="${s}"]`);
  if(row)row.classList.add('sel');
  document.querySelectorAll('#mk-svg circle').forEach(c=>{
    c.setAttribute('fill-opacity','.15');c.setAttribute('stroke-width','2.5');
  });
  const mk=document.getElementById('mk'+s);
  if(mk){mk.setAttribute('fill-opacity','.45');mk.setAttribute('stroke-width','5');}
  const i=allItems.find(x=>x.serial===s);
  if(!i)return;
  const card=document.getElementById('sel-card');
  card.style.display='block';
  const qSrcLabel={geometry_estimate:'geometry estimate',manual:'manual',
                   calculated:'calculated',needs_distribution_length:'needs dist length'};
  document.getElementById('sel-detail').innerHTML=`
    <b style="color:var(--t1)">#${i.serial} &mdash; ${i.panel_id||'?'} axis=${i.panel_axis||'?'}</b><br>
    ${(i.item_role||'').replace('_',' ')}<br>
    &Oslash; ${i.diameter_mm||'?'} mm &nbsp;@ ${i.spacing_mm||'?'} mm<br>
    Bar length: <b>${i.length_mm||'?'}</b> mm<br>
    Dist length: <span style="color:var(--amber)">${i.distribution_length_mm!=null?i.distribution_length_mm+' mm':'— enter manually'}</span>
    <small style="color:var(--t3)">(${i.distribution_quality||'unknown'}${i.near_hold?' ⚠HOLD':''})</small><br>
    Qty: <span style="color:var(--green);font-weight:700">${i.quantity!=null?i.quantity:'—'}</span>
    <small style="color:var(--t3)">${qSrcLabel[i.quantity_source]||i.quantity_source||''}</small><br>
    Zone: <span style="font-family:var(--mono);font-size:10px">${i.zone_id||'—'}</span><br>
    <small style="color:var(--t3);font-size:10px">${i.quantity_note||''}</small>`;
}

function updQty(serial,val){
  const i=allItems.find(x=>x.serial===serial);
  if(!i)return;
  i.quantity=val!==''?parseInt(val):null;
  i.quantity_source='manual';
  if(selSerial===serial)applySelection(serial);
}
function updDist(serial,val){
  const i=allItems.find(x=>x.serial===serial);
  if(!i)return;
  const d=val!==''?parseFloat(val):null;
  i.distribution_length_mm=d;
  if(d&&i.spacing_mm){i.quantity=Math.ceil(d/i.spacing_mm)+1;i.quantity_source='calculated';}
  renderTable(allItems);
  if(selSerial===serial)applySelection(serial);
}

function dl(type){
  const m={xlsx:'table.xlsx',json:'items.json',png:'overlay.png'};
  Object.assign(document.createElement('a'),
    {href:'/result/'+m[type]+'?t='+Date.now(),download:m[type]}).click();
}

// drag-resize
(()=>{
  const h=document.getElementById('rh'),tp=document.getElementById('top-pane');
  let drag=false,sy=0,sh=0;
  h.addEventListener('mousedown',e=>{drag=true;sy=e.clientY;sh=tp.offsetHeight;
    document.body.style.userSelect='none';});
  document.addEventListener('mousemove',e=>{
    if(!drag)return;
    const nh=Math.max(100,Math.min(sh+e.clientY-sy,window.innerHeight-200));
    tp.style.flex='none';tp.style.height=nh+'px';
  });
  document.addEventListener('mouseup',()=>{drag=false;document.body.style.userSelect='';});
})();
</script>
</body>
</html>"""


@app.get("/")
def index():
    return render_template_string(PAGE)


@app.post("/run")
def run():
    if "pdf" not in request.files:
        return jsonify({"error": "No PDF uploaded"}), 400
    pdf_file = request.files["pdf"]
    if not pdf_file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "File must be a PDF"}), 400
    try:
        with _lock:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                pdf_path = tmp.name
                pdf_file.save(tmp)
            out_dir = Path(tempfile.mkdtemp(prefix="rebar_out_"))
            import pdfplumber
            spans          = extract_text_spans(pdf_path)
            classification = classify_drawing(spans)
            panels         = detect_panels(pdf_path)
            detect_cross_refs(pdf_path)
            with pdfplumber.open(pdf_path) as pdf:
                pw = float(pdf.pages[0].width)
                ph = float(pdf.pages[0].height)
            fwd_items = extract_forward(spans)
            rev_items = extract_reversed(spans)
            serial = 1
            for item in fwd_items: item["serial"] = serial; serial += 1
            for item in rev_items: item["serial"] = serial; serial += 1
            merged    = fwd_items + rev_items
            merged    = run_grouping(merged, panels)
            all_items = run_coverage_enforcement(merged, panels)
            # Convert TextSpan objects to plain dicts for grid detection
            spans_plain = [{"text": s.text, "nx": s.norm_x, "ny": s.norm_y} for s in spans]
            _result["spans_plain"] = spans_plain
            all_items = compute_quantities(all_items, panels, pw, ph,
                                           scale_factor=None, spans=spans_plain)
            table_path = str(out_dir / "table.xlsx")
            generate_table(all_items, pdf_path, table_path)
            overlay_path   = str(out_dir / "overlay.png")
            rendered_items = generate_overlay(all_items, panels, pdf_path, overlay_path)
            json_path = str(out_dir / "items.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(all_items, f, indent=2, ensure_ascii=False)
            total_items = len(all_items)
            x_items = sum(1 for i in all_items if i.get("panel_axis")=="X" and i["item_kind"]=="real")
            y_items = sum(1 for i in all_items if i.get("panel_axis")=="Y" and i["item_kind"]=="real")
            ph_count   = sum(1 for i in all_items if i["item_kind"]=="placeholder")
            qty_computed    = sum(1 for i in all_items if i.get("quantity") is not None)
            qty_uncalib     = sum(1 for i in all_items if i.get("quantity_source") == "uncalibrated_geometry")
            qty_manual_reqd = sum(1 for i in all_items if i.get("manual_required"))
            _result.clear()
            _result.update({
                "overlay": overlay_path,
                "xlsx":    table_path,
                "json":    json_path,
                "items":   all_items,
                "dims":    {"w": pw, "h": ph},
                "panels":  panels,
            })
            os.unlink(pdf_path)
            panels_data = [
                {"panel_id": p.panel_id, "panel_axis": p.panel_axis,
                 "x_min": p.x_min, "x_max": p.x_max, "y_min": p.y_min, "y_max": p.y_max}
                for p in panels
            ]
        return jsonify({
            "ok": True,
            "items": all_items,
            "panels": panels_data,
            "page_dims": {"w": pw, "h": ph},
            "summary": {
                "total_items": total_items, "x_items": x_items, "y_items": y_items,
                "placeholders": ph_count, "rendered": rendered_items,
                "valid": rendered_items == total_items,
                "qty_computed":    qty_computed,
                "qty_uncalib":     qty_uncalib,
                "qty_manual_reqd": qty_manual_reqd,
            },
        })
    except Exception as exc:
        return jsonify({"error": f"{exc}\n\n{traceback.format_exc()}"}), 500


@app.get("/result/<filename>")
def result_file(filename: str):
    key_map = {"overlay.png": "overlay", "table.xlsx": "xlsx", "items.json": "json"}
    key = key_map.get(filename)
    if not key or key not in _result:
        return "Not found — run the pipeline first", 404
    mime_map = {
        "overlay.png": "image/png",
        "table.xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "items.json": "application/json",
    }
    return send_file(_result[key], mimetype=mime_map[filename],
                     as_attachment=(filename != "overlay.png"), download_name=filename)


@app.post("/calibrate")
def calibrate():
    """
    Apply a real-world calibration to all uncalibrated items.

    Body JSON:
      known_dist_mm : float   — real-world length of the reference dimension (mm)
      ref_axis      : "X"|"Y" — which axis the reference dimension is on
      ref_panel_id  : str     — which panel the reference is from (e.g. "L.1")

    The server looks up the PDF-point span of that panel on the given axis,
    computes scale_factor = known_dist_mm / span_pts, then re-runs quantity
    for all items in that panel's axis direction (and across the same axis on
    other panels, since all four panels share the same real-world grid).
    """
    body = request.get_json(force=True, silent=True) or {}
    known_dist_mm = body.get("known_dist_mm")
    ref_axis      = body.get("ref_axis", "Y")     # "Y" means the Y-span of the panel
    ref_panel_id  = body.get("ref_panel_id", "")

    if not known_dist_mm or known_dist_mm <= 0:
        return jsonify({"error": "known_dist_mm must be a positive number"}), 400
    if "items" not in _result:
        return jsonify({"error": "Run the pipeline first"}), 400

    items  = _result["items"]
    dims   = _result["dims"]      # {"w": pw, "h": ph}
    panels = _result["panels"]    # list of PanelDef
    pw, ph = dims["w"], dims["h"]

    # Find the reference panel
    ref_panel = next((p for p in panels if p.panel_id == ref_panel_id), None)
    if ref_panel is None and panels:
        ref_panel = panels[0]   # fallback: first panel

    if ref_panel is None:
        return jsonify({"error": "No panels found"}), 400

    # Compute the span in pts for the reference axis
    if ref_axis == "Y":
        eff_y_min = max(ref_panel.y_min, PLAN_Y_MIN)
        eff_y_max = min(ref_panel.y_max, PLAN_Y_MAX)
        span_pts  = max(0.0, eff_y_max - eff_y_min) * ph
    else:
        span_pts  = max(0.0, ref_panel.x_max - ref_panel.x_min) * pw

    if span_pts <= 0:
        return jsonify({"error": "Cannot determine panel span in pts"}), 400

    scale_factor = known_dist_mm / span_pts   # real mm per PDF pt

    # Re-run quantity for all items (preserve manual overrides)
    items = recalculate_with_calibration(items, panels, pw, ph, scale_factor)
    _result["items"]        = items
    _result["scale_factor"] = scale_factor

    qty_calibrated = sum(1 for i in items if i.get("quantity_source") == "calibrated")
    qty_manual     = sum(1 for i in items if i.get("quantity_source") == "manual")
    qty_still_null = sum(1 for i in items if i.get("quantity") is None)

    return jsonify({
        "ok": True,
        "scale_factor": round(scale_factor, 6),
        "ref_panel": ref_panel_id,
        "ref_axis":  ref_axis,
        "known_dist_mm": known_dist_mm,
        "span_pts": round(span_pts, 1),
        "items": items,
        "counts": {
            "calibrated":    qty_calibrated,
            "manual":        qty_manual,
            "still_missing": qty_still_null,
        },
    })


@app.post("/update_item")
def update_item():
    """Persist a manual quantity or distribution_length edit from the table."""
    body   = request.get_json(force=True, silent=True) or {}
    serial = body.get("serial")
    if serial is None or "items" not in _result:
        return jsonify({"error": "Bad request"}), 400

    items = _result["items"]
    item  = next((i for i in items if i["serial"] == serial), None)
    if item is None:
        return jsonify({"error": f"Item #{serial} not found"}), 404

    if "quantity" in body:
        q = body["quantity"]
        item["quantity"]        = int(q) if q not in (None, "") else None
        item["quantity_source"] = "manual"
        item["needs_review"]    = False
        item["manual_required"] = False

    if "distribution_length_mm" in body:
        d = body["distribution_length_mm"]
        if d not in (None, ""):
            d = float(d)
            item["distribution_length_mm"] = d
            spc = item.get("spacing_mm") or 0
            if spc > 0 and item.get("quantity_source") != "manual":
                item["quantity"]        = math.ceil(d / spc) + 1
                item["quantity_source"] = "calculated"
                item["needs_review"]    = False
                item["manual_required"] = False

    return jsonify({"ok": True, "item": item})


if __name__ == "__main__":
    PORT = int(os.environ.get("PORT", 5050))
    print(f"\n  RebarOS UI v2  →  http://localhost:{PORT}\n")
    app.run(host="0.0.0.0", port=PORT, debug=False)
