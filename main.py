"""
main.py — RebarOS full pipeline entrypoint
==========================================
PDF → extraction → grouping → table → render → export

Usage:
    python main.py --pdf path/to/drawing.pdf [--out ./output]

Outputs (all written to --out directory):
    output/items.json     — all extracted items (real + placeholders)
    output/table.xlsx     — rebar order table
    output/overlay.png    — debug overlay on rasterised PDF page

Exit codes:
    0 — success, rendered_items == total_items
    1 — rendered_items != total_items (validation error)
    2 — unexpected exception

No database required. No web server. No SQLAlchemy.
All extraction logic runs as pure functions against PDF text spans.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Optional

import pdfplumber
from PIL import Image, ImageDraw


# ── Resolve backend services (ORM-free imports only) ──────────────────────────
_BACKEND = Path(__file__).parent / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.services.pdf_parser import (
    TextSpan,
    DrawingClassification,
    extract_text_spans,
    classify_drawing,
)
from app.services.zone_mapper import (
    PanelDef,
    ZoneAssignment,
    detect_panels,
    assign_zones,
    build_coverage_report,
)
from app.services.cross_ref_detector import detect_cross_refs


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 1 — EXTRACTION (pure-dict, no ORM)
# Each item is a plain dict with a fixed schema — no RebarInstance needed.
# ═══════════════════════════════════════════════════════════════════════════════

# ── Token patterns — forward labels ──────────────────────────────────────────
_AT_FWD   = re.compile(r'^(\d+)@(\d+)$')   # "18@15"  → dia=18, spc_cm=15
_L_FWD    = re.compile(r'^L=(\d+)$')        # "L=900"  → length_mm=900
_LYR_FWD  = re.compile(r'^\.[1-4]\.ש$')    # ".1.ש"   → layer=1
_GRP_FWD  = re.compile(r'^[עת]\.ב$')       # "ע.ב"|"ת.ב"

# ── Token patterns — reversed labels (Y-axis panels) ─────────────────────────
_GRP_REV  = re.compile(r'^ב\.[עת]$')       # "ב.ע" reversed ע.ב
_LYR_REV  = re.compile(r'^ש\.[1-4]\.$')    # "ש.2." reversed .2.ש
_L_REV    = re.compile(r'^\d+=L$')          # "009=L" reversed L=900
_AT_REV   = re.compile(r'^\d+@\d+$')        # "51@81" reversed 18@15

_LINE_TOL = 0.005   # normalised-y tolerance for "same horizontal line"
_COL_TOL  = 0.012   # normalised-x tolerance for "same vertical column"
_COL_JUMP = 0.08    # max normalised-y gap between column tokens

_ROLE = {"ע.ב": "top_rebar", "ת.ב": "bottom_rebar",
         "ב.ע": "top_rebar", "ב.ת": "bottom_rebar"}


def _rev(s: str) -> str:
    return s[::-1]


def _make_item(serial: int, source: str, nx: float, ny: float,
               nw: float, nh: float, dia: float, spc_mm: float,
               l_mm: float, layer: int, role: str,
               raw_label: str, panel_id: str = "", panel_axis: str = "",
               zone_id: str = "", cluster_id: str = "",
               item_kind: str = "real") -> dict:
    return {
        "serial":           serial,
        "source":           source,          # "forward" | "reversed_column" | "placeholder"
        "item_kind":        item_kind,        # "real" | "placeholder"
        "extraction_status": "extracted" if item_kind == "real" else "unresolved",
        "blocking":         item_kind != "real",
        "panel_id":         panel_id,
        "panel_axis":       panel_axis,
        "zone_id":          zone_id,
        "cluster_id":       cluster_id,
        "layer_number":     layer,
        "item_role":        role,
        "diameter_mm":      dia,
        "spacing_mm":       spc_mm,
        "length_mm":        l_mm,
        "quantity":         None,
        "quantity_source":  "unknown",
        "confidence":       0.90 if item_kind == "real" else 0.0,
        "raw_label":        raw_label,
        "status":           "needs_review" if item_kind == "real" else "manual_required",
        "bbox":             {"x": nx, "y": ny, "w": nw, "h": nh},
        "notes":            "",
        "reason_code":      None if item_kind == "real"
                            else "axis_expected_but_no_labels_detected",
    }


def extract_forward(spans: list[TextSpan]) -> list[dict]:
    """Forward 4-token pass: 'dia@spc L=N .layer.ש ע.ב' on one horizontal line."""
    sorted_spans = sorted(spans, key=lambda s: (s.page, round(s.abs_y0), s.abs_x0))
    items: list[dict] = []
    i = 0
    while i < len(sorted_spans) - 3:
        s0, s1, s2, s3 = sorted_spans[i], sorted_spans[i+1], sorted_spans[i+2], sorted_spans[i+3]
        if s0.page != s3.page:
            i += 1; continue
        if not all(abs(getattr(sorted_spans[i+k], 'norm_y') - s0.norm_y) < _LINE_TOL for k in range(4)):
            i += 1; continue
        m0 = _AT_FWD.match(s0.text)
        m1 = _L_FWD.match(s1.text)
        m2 = _LYR_FWD.match(s2.text)
        m3 = _GRP_FWD.match(s3.text)
        if m0 and m1 and m2 and m3:
            dia    = float(m0.group(1))
            spc_mm = float(m0.group(2)) * 10.0
            l_mm   = float(m1.group(1))
            layer  = int(s2.text[1])
            role   = _ROLE.get(s3.text, "top_rebar")
            pw, ph = s0.page_w, s0.page_h
            ax0    = min(s.abs_x0 for s in (s0, s1, s2, s3))
            ax1    = max(s.abs_x1 for s in (s0, s1, s2, s3))
            ay0    = min(s.abs_y0 for s in (s0, s1, s2, s3))
            ay1    = max(s.abs_y1 for s in (s0, s1, s2, s3))
            items.append(_make_item(
                serial=0, source="forward",
                nx=ax0/pw, ny=ay0/ph,
                nw=max((ax1-ax0)/pw, 0.005),
                nh=max((ay1-ay0)/ph, 0.003),
                dia=dia, spc_mm=spc_mm, l_mm=l_mm,
                layer=layer, role=role,
                raw_label=f"{s0.text} {s1.text} {s2.text} {s3.text}",
            ))
            i += 4
        else:
            i += 1
    # RTL sort: top-to-bottom rows, right-to-left within each row
    ROW = 0.04
    items.sort(key=lambda d: (d["bbox"]["y"] // ROW, -d["bbox"]["x"]))
    return items


def extract_reversed(spans: list[TextSpan]) -> list[dict]:
    """Reversed-column pass: Y-axis char-reversed stacked tokens."""
    if not spans:
        return []
    pw, ph = spans[0].page_w, spans[0].page_h
    sorted_spans = sorted(spans, key=lambda s: s.abs_y0)
    used: set[int] = set()
    items: list[dict] = []

    for s0 in sorted_spans:
        if id(s0) in used or not _GRP_REV.match(s0.text):
            continue
        # Find column below s0
        col = [s for s in sorted_spans
               if id(s) not in used
               and abs(s.norm_x - s0.norm_x) < _COL_TOL
               and 0 < s.abs_y0 - s0.abs_y0 < ph * _COL_JUMP]
        col.sort(key=lambda s: s.abs_y0)

        lyr = next((s for s in col if _LYR_REV.match(s.text)), None)
        if not lyr: continue
        lt  = next((s for s in col if _L_REV.match(s.text) and s.abs_y0 > lyr.abs_y0), None)
        if not lt:  continue
        at  = next((s for s in col if _AT_REV.match(s.text) and s.abs_y0 > lt.abs_y0), None)
        if not at:  continue

        all4 = [s0, lyr, lt, at]
        nx_spread = max(s.norm_x for s in all4) - min(s.norm_x for s in all4)
        if nx_spread > _COL_TOL * 1.5:
            continue

        # Un-reverse digit strings
        left_s, right_s = at.text.split("@")
        dia    = float(_rev(right_s))
        spc_cm = float(_rev(left_s))
        m_l    = re.match(r'^(\d+)=L$', lt.text)
        m_ly   = re.match(r'^ש\.([1-4])\.$', lyr.text)
        if not m_l or not m_ly:
            continue
        l_mm  = float(_rev(m_l.group(1)))
        layer = int(m_ly.group(1))
        role  = _ROLE.get(s0.text, "top_rebar")

        ax0 = min(s.abs_x0 for s in all4);  ax1 = max(s.abs_x1 for s in all4)
        ay0 = min(s.abs_y0 for s in all4);  ay1 = max(s.abs_y1 for s in all4)
        for s in all4:
            used.add(id(s))

        raw_fwd = f"{int(dia)}@{int(spc_cm)} L={int(l_mm)} .{layer}.ש {'ע.ב' if s0.text=='ב.ע' else 'ת.ב'}"
        items.append(_make_item(
            serial=0, source="reversed_column",
            nx=ax0/pw, ny=ay0/ph,
            nw=max((ax1-ax0)/pw, 0.005),
            nh=max((ay1-ay0)/ph, 0.003),
            dia=dia, spc_mm=spc_cm * 10.0, l_mm=l_mm,
            layer=layer, role=role,
            raw_label=f"{s0.text} {lyr.text} {lt.text} {at.text}  [{raw_fwd}]",
        ))

    ROW = 0.04
    items.sort(key=lambda d: (d["bbox"]["y"] // ROW, -d["bbox"]["x"]))
    return items


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 2 — GROUPING  (zone + cluster assignment)
# ═══════════════════════════════════════════════════════════════════════════════

def run_grouping(items: list[dict], panels: list[PanelDef]) -> list[dict]:
    """
    Assign panel_id, panel_axis, zone_id, cluster_id to every item.
    Uses zone_mapper.assign_zones (pure function, no ORM).
    """
    if not items:
        return items
    if not panels:
        # No panel titles recognised (common on drawings from new offices):
        # keep the labels, mark them unassigned instead of crashing.
        for item in items:
            item["panel_id"] = item["panel_axis"] = "?"
            item["zone_id"] = item["cluster_id"] = "unassigned"
            item["notes"] = "no_panels_detected"
        return items
    det_dicts = [
        {
            "serial":      item["serial"],
            "nx":          item["bbox"]["x"],
            "ny":          item["bbox"]["y"],
            "diameter_mm": item["diameter_mm"] or 0,
            "spacing_mm":  item["spacing_mm"]  or 0,
            "length_mm":   item["length_mm"]   or 0,
        }
        for item in items
    ]
    assignments: list[ZoneAssignment] = assign_zones(det_dicts, panels=panels)
    for item, za in zip(items, assignments):
        item["panel_id"]   = za.panel_id
        item["panel_axis"] = za.panel_axis
        item["zone_id"]    = za.zone_id
        item["cluster_id"] = za.cluster_id
    return items


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 3 — COVERAGE ENFORCEMENT
# Every panel must produce ≥1 item. Placeholder if all passes failed.
# ═══════════════════════════════════════════════════════════════════════════════

def run_coverage_enforcement(items: list[dict], panels: list[PanelDef]) -> list[dict]:
    """Insert coverage-enforced placeholders for any zero-item panel."""
    by_panel: dict[str, list] = defaultdict(list)
    for item in items:
        by_panel[item["panel_id"]].append(item)

    placeholders: list[dict] = []
    serial = (max(i["serial"] for i in items) + 1) if items else 1

    for p in panels:
        real_count = sum(1 for i in by_panel.get(p.panel_id, [])
                         if i["item_kind"] == "real")
        if real_count == 0:
            mid_x = (p.x_min + p.x_max) / 2.0
            mid_y = (p.y_min + p.y_max) / 2.0
            ph = _make_item(
                serial=serial, source="placeholder",
                nx=mid_x, ny=mid_y, nw=0.005, nh=0.003,
                dia=0.0, spc_mm=0.0, l_mm=0.0,
                layer=p.layer, role="top_rebar",
                raw_label="",
                panel_id=p.panel_id, panel_axis=p.panel_axis,
                zone_id=f"{p.panel_id}_placeholder",
                cluster_id=f"{p.panel_id}_placeholder",
                item_kind="placeholder",
            )
            placeholders.append(ph)
            serial += 1

    return items + placeholders


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 4 — TABLE (Excel)
# ═══════════════════════════════════════════════════════════════════════════════

def generate_table(items: list[dict], pdf_path: str, out_path: str) -> None:
    """
    Generate rebar order workbook (4 sheets):
      1. Rebar Order  — every item, all fields incl. distribution + quantity
      2. Needs Review — items where needs_review=True or quantity=None
      3. Summary      — per-panel aggregates
      4. Coverage     — per-panel extraction status
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()

    # ── palette ──────────────────────────────────────────────────────────────
    HDR_BG  = "1E2A3A"; HDR_FG  = "E8ECF4"
    X_BG    = "EBF4FF"; Y_BG    = "FFF3E8"; PH_BG   = "FFF0F0"
    HOLD_BG = "FFFAEB"   # amber tint for near-HOLD rows
    THIN    = Side(style="thin", color="C0C8D8")
    bdr     = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
    ctr     = Alignment(horizontal="center", vertical="center", wrap_text=False)
    ctr_w   = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left    = Alignment(horizontal="left",   vertical="center", wrap_text=False)
    left_w  = Alignment(horizontal="left",   vertical="center", wrap_text=True)
    HDR_FONT = Font(bold=True, color=HDR_FG, size=9, name="Arial")
    DATA_FONT = Font(name="Arial", size=9)
    MONO_FONT = Font(name="Courier New", size=9)
    STATUS_FILL = {
        "needs_review":    PatternFill("solid", fgColor="FFD6D6"),
        "manual_required": PatternFill("solid", fgColor="FFF3CC"),
        "resolved":        PatternFill("solid", fgColor="D6EFFF"),
        "approved":        PatternFill("solid", fgColor="D6FFD6"),
    }
    ROLE_HEB = {
        "top_rebar":    "ברזל עליון",
        "bottom_rebar": "ברזל תחתון",
        "chair":        "כיסא",
        "starter":      "נטיעה",
    }
    DIST_Q_FILL = {
        "panel_span":   PatternFill("solid", fgColor="D6FFEE"),
        "grid_refined": PatternFill("solid", fgColor="EBF4FF"),
        "bbox_estimate":PatternFill("solid", fgColor="FFF3CC"),
    }

    def make_header_row(ws, headers_widths):
        ws.append([h for h, _ in headers_widths])
        for ci, (h, w) in enumerate(headers_widths, 1):
            cell = ws.cell(row=1, column=ci)
            cell.font = HDR_FONT
            cell.fill = PatternFill("solid", fgColor=HDR_BG)
            cell.alignment = ctr_w
            cell.border = bdr
            ws.column_dimensions[get_column_letter(ci)].width = w
        ws.row_dimensions[1].height = 24

    # ══════════════════════════════════════════════════════════════════════════
    # Sheet 1 — Rebar Order (all items, all fields)
    # ══════════════════════════════════════════════════════════════════════════
    ws1 = wb.active
    ws1.title = "Rebar Order"
    ws1.freeze_panes = "A2"
    ws1.sheet_view.rightToLeft = True

    HDR1 = [
        ("#",             5),
        ("פאנל",          7),
        ("ציר",           5),
        ("שכבה",          6),
        ("תפקיד",        14),
        ("Ø mm",          7),
        ("מרווח mm",     10),
        ("L=bar mm",     11),
        ("Dist mm",      11),
        ("Dist quality", 13),
        ("כמות",          7),
        ("qty source",   16),
        ("hold⚠",         6),
        ("needs_review",  8),
        ("מצב",          14),
        ("ביטחון",        8),
        ("zone",         14),
        ("תוית גולמית",  30),
        ("הערות",        18),
    ]
    make_header_row(ws1, HDR1)

    for item in sorted(items, key=lambda i: i["serial"]):
        is_ph = item["item_kind"] == "placeholder"
        nr    = item.get("needs_review", False)
        hold  = item.get("near_hold", False)
        qty   = item.get("quantity")
        qs    = item.get("quantity_source", "")
        dq    = item.get("distribution_quality", "")
        dist  = item.get("distribution_length_mm")
        conf  = f"{int((item.get('confidence') or 0)*100)}%" if item.get("confidence") else ""

        row = [
            item["serial"],
            item.get("panel_id") or "",
            item.get("panel_axis") or "",
            item.get("layer_number") or "",
            ROLE_HEB.get(item.get("item_role",""), item.get("item_role","")),
            item.get("diameter_mm") or ("—" if is_ph else ""),
            item.get("spacing_mm")  or ("—" if is_ph else ""),
            item.get("length_mm")   or ("—" if is_ph else ""),
            dist if dist is not None else ("—" if is_ph else ""),
            dq,
            qty if qty is not None else ("—" if is_ph else ""),
            qs,
            "⚠" if hold else "",
            "✓" if nr else "",
            item.get("status",""),
            conf,
            item.get("zone_id") or "",
            item.get("raw_label") or ("⚠ PLACEHOLDER" if is_ph else ""),
            item.get("quantity_note") or "",
        ]
        ws1.append(row)
        ri = ws1.max_row
        ws1.row_dimensions[ri].height = 15

        if is_ph:
            row_fill = PatternFill("solid", fgColor=PH_BG)
        elif hold:
            row_fill = PatternFill("solid", fgColor=HOLD_BG)
        elif item.get("panel_axis") == "Y":
            row_fill = PatternFill("solid", fgColor=Y_BG)
        else:
            row_fill = PatternFill("solid", fgColor=X_BG)

        for ci in range(1, len(HDR1) + 1):
            cell = ws1.cell(row=ri, column=ci)
            cell.border    = bdr
            cell.alignment = ctr
            cell.font      = DATA_FONT
            if ci == 10:   # Dist quality — colour by tier
                cell.fill = DIST_Q_FILL.get(dq, row_fill)
            elif ci == 15: # Status
                cell.fill = STATUS_FILL.get(item.get("status",""), row_fill)
            else:
                cell.fill = row_fill
            if ci == 11 and qty is None and not is_ph:
                cell.font = Font(name="Arial", size=9, color="CC0000", italic=True)
            if ci in (1, 6, 7, 8, 9, 11):
                cell.font = Font(name="Courier New", size=9,
                                 color=cell.font.color.rgb if hasattr(cell.font.color,'rgb') else "000000")
            if ci == 19:   # quantity_note — wrap
                cell.alignment = left_w

    ws1.auto_filter.ref = f"A1:{get_column_letter(len(HDR1))}1"

    # ══════════════════════════════════════════════════════════════════════════
    # Sheet 2 — Needs Review
    # ══════════════════════════════════════════════════════════════════════════
    ws2 = wb.create_sheet("Needs Review")
    ws2.freeze_panes = "A2"
    ws2.sheet_view.rightToLeft = True
    make_header_row(ws2, HDR1)
    review_items = [i for i in sorted(items, key=lambda x: x["serial"])
                    if i.get("needs_review") or i.get("quantity") is None]
    for item in review_items:
        is_ph = item["item_kind"] == "placeholder"
        hold  = item.get("near_hold", False)
        qty   = item.get("quantity")
        dq    = item.get("distribution_quality", "")
        dist  = item.get("distribution_length_mm")
        conf  = f"{int((item.get('confidence') or 0)*100)}%" if item.get("confidence") else ""
        row = [
            item["serial"],
            item.get("panel_id") or "",
            item.get("panel_axis") or "",
            item.get("layer_number") or "",
            ROLE_HEB.get(item.get("item_role",""), item.get("item_role","")),
            item.get("diameter_mm") or ("—" if is_ph else ""),
            item.get("spacing_mm")  or ("—" if is_ph else ""),
            item.get("length_mm")   or ("—" if is_ph else ""),
            dist if dist is not None else "",
            dq,
            qty if qty is not None else "⚠ ENTER",
            item.get("quantity_source",""),
            "⚠" if hold else "",
            "✓",
            item.get("status",""),
            conf,
            item.get("zone_id") or "",
            item.get("raw_label") or "",
            item.get("quantity_note") or "",
        ]
        ws2.append(row)
        ri = ws2.max_row
        ws2.row_dimensions[ri].height = 15
        flag_fill = PatternFill("solid", fgColor="FFF3CC")
        for ci in range(1, len(HDR1) + 1):
            cell = ws2.cell(row=ri, column=ci)
            cell.border    = bdr
            cell.alignment = ctr
            cell.font      = DATA_FONT
            cell.fill      = flag_fill
            if ci == 10:
                cell.fill = DIST_Q_FILL.get(dq, flag_fill)
            if ci == 11 and qty is None:
                cell.font = Font(name="Arial", size=9, color="CC0000", bold=True)
                cell.fill = PatternFill("solid", fgColor="FFD6D6")

    # ══════════════════════════════════════════════════════════════════════════
    # Sheet 3 — Summary
    # ══════════════════════════════════════════════════════════════════════════
    ws3 = wb.create_sheet("Summary")
    ws3.sheet_view.rightToLeft = True
    S_HDR = [
        ("פאנל",9),("ציר",6),("שכבה",7),("סה\"כ",7),
        ("qty computed",13),("qty missing",12),("near HOLD",10),
        ("panel_span",12),("grid_refined",13),("bbox_estimate",14),
    ]
    make_header_row(ws3, S_HDR)
    by_panel = defaultdict(list)
    for item in items:
        by_panel[item.get("panel_id","?")].append(item)
    for pid, grp in sorted(by_panel.items()):
        axis  = grp[0].get("panel_axis","") if grp else ""
        layer = grp[0].get("layer_number","") if grp else ""
        ws3.append([
            pid, axis, layer, len(grp),
            sum(1 for i in grp if i.get("quantity") is not None),
            sum(1 for i in grp if i.get("quantity") is None),
            sum(1 for i in grp if i.get("near_hold")),
            sum(1 for i in grp if i.get("distribution_quality")=="panel_span"),
            sum(1 for i in grp if i.get("distribution_quality")=="grid_refined"),
            sum(1 for i in grp if i.get("distribution_quality")=="bbox_estimate"),
        ])
        ri = ws3.max_row
        for ci in range(1, len(S_HDR)+1):
            cell = ws3.cell(row=ri, column=ci)
            cell.border = bdr; cell.alignment = ctr; cell.font = DATA_FONT

    # ══════════════════════════════════════════════════════════════════════════
    # Sheet 4 — Coverage
    # ══════════════════════════════════════════════════════════════════════════
    ws4 = wb.create_sheet("Coverage")
    ws4.sheet_view.rightToLeft = True
    C_HDR = [
        ("פאנל",9),("ציר",6),("real",7),("placeholder",12),
        ("extraction_status",18),("dist_quality_dominant",22),
    ]
    make_header_row(ws4, C_HDR)
    for pid, grp in sorted(by_panel.items()):
        axis  = grp[0].get("panel_axis","") if grp else ""
        real  = sum(1 for i in grp if i.get("item_kind")=="real")
        ph    = sum(1 for i in grp if i.get("item_kind")=="placeholder")
        ex    = "extracted" if real > 0 else "unresolved"
        from collections import Counter
        dom_q = Counter(i.get("distribution_quality","?") for i in grp if i.get("item_kind")=="real").most_common(1)
        dom_q = dom_q[0][0] if dom_q else "—"
        ws4.append([pid, axis, real, ph, ex, dom_q])
        ri = ws4.max_row
        for ci in range(1, len(C_HDR)+1):
            cell = ws4.cell(row=ri, column=ci)
            cell.border = bdr; cell.alignment = ctr; cell.font = DATA_FONT

    wb.save(out_path)


# ═══════════════════════════════════════════════════════════════════════════════
# STAGE 5 — OVERLAY IMAGE
# ═══════════════════════════════════════════════════════════════════════════════

AXIS_STYLE = {
    "X": {"fill": (59,  130, 246, 22),  "border": (59,  130, 246, 220), "dot": (59,  130, 246)},
    "Y": {"fill": (249, 115,  22, 22),  "border": (249, 115,  22, 220), "dot": (249, 115,  22)},
    "?": {"fill": (128, 128, 128, 15),  "border": (128, 128, 128, 180), "dot": (128, 128, 128)},
}
PH_DOT = (220, 40, 40)


def generate_overlay(items: list[dict], panels: list[PanelDef],
                     pdf_path: str, out_path: str) -> int:
    """
    Rasterise page 1, draw panel bboxes and label dots.
    Returns rendered_items count.
    """
    SCALE = 0.30
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]
        pw, ph = page.width, page.height
        pil_img = page.to_image(resolution=int(72 * SCALE * 2.3)).original
        pil_img = pil_img.resize((int(pw * SCALE), int(ph * SCALE)), Image.LANCZOS)

    draw = ImageDraw.Draw(pil_img, "RGBA")
    iw, ih = int(pw * SCALE), int(ph * SCALE)

    # ── Panel bounding boxes ──────────────────────────────────────────────────
    for p in panels:
        sty = AXIS_STYLE.get(p.panel_axis, AXIS_STYLE["?"])
        x0  = p.x_min * pw * SCALE;  y0 = p.y_min * ph * SCALE
        x1  = p.x_max * pw * SCALE;  y1 = p.y_max * ph * SCALE
        draw.rectangle([x0, y0, x1, y1], fill=sty["fill"], outline=sty["border"], width=2)

        # Header bar
        draw.rectangle([x0, y0, x1, y0 + 20], fill=(*sty["border"][:3], 200))
        panel_items = [i for i in items if i.get("panel_id") == p.panel_id]
        real_ct = sum(1 for i in panel_items if i["item_kind"] == "real")
        ph_ct   = sum(1 for i in panel_items if i["item_kind"] == "placeholder")
        label   = f"{p.panel_id} axis={p.panel_axis}  [{real_ct} labels"
        if ph_ct:
            label += f" + {ph_ct} placeholder"
        label += "]"
        draw.text((x0 + 4, y0 + 4), label, fill="white")

        # Axis watermark
        draw.text(((x0 + x1) / 2 - 18, (y0 + y1) / 2 - 6),
                  f"axis={p.panel_axis}", fill=(*sty["border"][:3], 90))

    # ── Item dots ─────────────────────────────────────────────────────────────
    rendered = 0
    for item in items:
        bx = item["bbox"]["x"] * pw * SCALE
        by = item["bbox"]["y"] * ph * SCALE
        is_ph = item["item_kind"] == "placeholder"

        if is_ph:
            # Draw an X marker for placeholder
            r = 8
            dot_color = PH_DOT
            draw.line([bx - r, by - r, bx + r, by + r], fill=dot_color, width=2)
            draw.line([bx + r, by - r, bx - r, by + r], fill=dot_color, width=2)
        else:
            sty = AXIS_STYLE.get(item.get("panel_axis", "?"), AXIS_STYLE["?"])
            r   = 6 if item["source"] == "reversed_column" else 4
            draw.ellipse([bx - r, by - r, bx + r, by + r],
                         fill=sty["dot"], outline=(255, 255, 255), width=1)

        # Serial number label
        draw.text((bx + 8, by - 6),
                  f"#{item['serial']}",
                  fill=(0, 0, 0) if not is_ph else (180, 0, 0))
        rendered += 1

    # ── Count table (top-right) ───────────────────────────────────────────────
    tx = iw - 192
    ty = 4
    draw.rectangle([tx - 4, ty - 4, tx + 188, ty + 92],
                   fill=(255, 255, 255, 220), outline=(180, 180, 180))
    x_ct  = sum(1 for i in items if i.get("panel_axis") == "X" and i["item_kind"] == "real")
    y_ct  = sum(1 for i in items if i.get("panel_axis") == "Y" and i["item_kind"] == "real")
    ph_ct = sum(1 for i in items if i["item_kind"] == "placeholder")
    draw.text((tx, ty),      "STAGE E — FINAL COUNTS",             fill=(20, 20, 20))
    draw.text((tx, ty + 14), f"Forward  (X):  {x_ct:3d} items",    fill=(59, 130, 246))
    draw.text((tx, ty + 28), f"Reversed (Y):  {y_ct:3d} items",    fill=(200, 100, 0))
    draw.text((tx, ty + 42), f"Placeholders:  {ph_ct:3d} items",   fill=(200, 30, 30))
    draw.text((tx, ty + 56), f"Total:         {len(items):3d} items", fill=(20, 20, 20))
    draw.text((tx, ty + 70), f"Rendered:      {rendered:3d} items", fill=(20, 20, 20))

    # ── Legend (bottom-left) ──────────────────────────────────────────────────
    legy = ih - 66
    draw.rectangle([6, legy - 4, 290, legy + 60], fill=(255, 255, 255, 220), outline=(180, 180, 180))
    draw.ellipse([12, legy,     22, legy + 10],  fill=AXIS_STYLE["X"]["dot"])
    draw.text(   (26, legy),      "X-axis  (forward pass)",         fill=(30, 30, 30))
    draw.ellipse([12, legy + 18, 22, legy + 28], fill=AXIS_STYLE["Y"]["dot"])
    draw.text(   (26, legy + 18), "Y-axis  (reversed_column pass)", fill=(30, 30, 30))
    draw.text(   (12, legy + 36), "✕  Placeholder (manual required)", fill=(180, 0, 0))
    draw.text(   (12, legy + 50), "Large dot = reversed_column",    fill=(100, 100, 100))

    pil_img.save(out_path, "PNG")
    return rendered


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════════
# PIPELINE CORE — reusable, no file output (used by main() and tools/)
# ═══════════════════════════════════════════════════════════════════════════════

def run_extraction(pdf_path: str) -> dict:
    """Run stages 1-3 (extraction, grouping, coverage) and return all
    intermediate results. Writes nothing to disk and prints nothing."""
    spans          = extract_text_spans(pdf_path)
    classification = classify_drawing(spans)
    panels         = detect_panels(pdf_path)
    cross_refs     = detect_cross_refs(pdf_path)

    fwd_items = extract_forward(spans)
    rev_items = extract_reversed(spans)
    serial = 1
    for item in fwd_items + rev_items:
        item["serial"] = serial; serial += 1

    merged    = run_grouping(fwd_items + rev_items, panels)
    all_items = run_coverage_enforcement(merged, panels)
    return {
        "spans": spans, "classification": classification,
        "panels": panels, "cross_refs": cross_refs,
        "fwd_items": fwd_items, "rev_items": rev_items,
        "merged": merged, "all_items": all_items,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="RebarOS full pipeline runner")
    parser.add_argument("--pdf", required=True, help="Path to input PDF")
    parser.add_argument("--out", default="./output", help="Output directory")
    args = parser.parse_args()

    pdf_path = args.pdf
    out_dir  = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not os.path.exists(pdf_path):
        print(f"ERROR: PDF not found: {pdf_path}", file=sys.stderr)
        return 2

    print(f"\n{'='*60}")
    print(f"  RebarOS Pipeline")
    print(f"  PDF : {pdf_path}")
    print(f"  OUT : {out_dir}")
    print(f"{'='*60}\n")

    try:
        res            = run_extraction(pdf_path)
        spans, classification = res["spans"], res["classification"]
        panels, cross_refs    = res["panels"], res["cross_refs"]
        fwd_items, rev_items  = res["fwd_items"], res["rev_items"]
        merged                = res["merged"]
        print("Stage 1/5  PDF → extraction")
        print(f"           {len(spans)} text spans, sheet_type={classification.drawing_type}")
        print(f"           {len(panels)} panels: {[(p.panel_id, p.panel_axis) for p in panels]}")
        print(f"           {len(cross_refs)} cross-references detected")
        print(f"           forward pass : {len(fwd_items)} items")
        print(f"           reversed pass: {len(rev_items)} items")

        print("\nStage 2/5  grouping → zone assignment")
        by_panel = defaultdict(int)
        for item in merged:
            by_panel[item["panel_id"]]  += 1
        for p in panels:
            print(f"           {p.panel_id} axis={p.panel_axis}: {by_panel[p.panel_id]} items")

        # ── 4. Coverage enforcement ────────────────────────────────────────────
        print("\nStage 3/5  coverage enforcement")
        all_items = res["all_items"]
        ph_count  = sum(1 for i in all_items if i["item_kind"] == "placeholder")
        print(f"           placeholders inserted: {ph_count}")
        if ph_count:
            ph_panels = [i["panel_id"] for i in all_items if i["item_kind"] == "placeholder"]
            print(f"           placeholder panels: {ph_panels}")

        # ── 5. Generate table ─────────────────────────────────────────────────
        print("\nStage 4/5  table → output/table.xlsx")
        table_path = str(out_dir / "table.xlsx")
        generate_table(all_items, pdf_path, table_path)
        print(f"           written: {table_path}")

        # ── 6. Generate overlay ───────────────────────────────────────────────
        print("\nStage 5/5  overlay → output/overlay.png")
        overlay_path = str(out_dir / "overlay.png")
        rendered_items = generate_overlay(all_items, panels, pdf_path, overlay_path)
        print(f"           written: {overlay_path}")

        # ── 7. Write items.json ───────────────────────────────────────────────
        json_path = str(out_dir / "items.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_items, f, indent=2, ensure_ascii=False)
        print(f"           written: {json_path}")

        # ── Debug summary ─────────────────────────────────────────────────────
        total_items = len(all_items)
        x_items     = sum(1 for i in all_items if i["panel_axis"] == "X" and i["item_kind"] == "real")
        y_items     = sum(1 for i in all_items if i["panel_axis"] == "Y" and i["item_kind"] == "real")

        print(f"\n{'='*60}")
        print(f"  DEBUG SUMMARY")
        print(f"  total_items    : {total_items}")
        print(f"  x_items        : {x_items}")
        print(f"  y_items        : {y_items}")
        print(f"  placeholders   : {ph_count}")
        print(f"  rendered_items : {rendered_items}")

        # ── Validation ────────────────────────────────────────────────────────
        if rendered_items != total_items:
            print(f"\n  MISMATCH TABLE:")
            print(f"  {'Stage':<30} {'Count':>8}")
            print(f"  {'-'*38}")
            print(f"  {'forward pass':<30} {len(fwd_items):>8}")
            print(f"  {'reversed pass':<30} {len(rev_items):>8}")
            print(f"  {'after grouping':<30} {len(merged):>8}")
            print(f"  {'after coverage enforcement':<30} {total_items:>8}")
            print(f"  {'rendered':<30} {rendered_items:>8}")
            print(f"\n  ERROR: rendered_items ({rendered_items}) != total_items ({total_items})")
            print(f"{'='*60}\n")
            return 1

        print(f"\n  VALIDATION PASSED: rendered_items == total_items == {total_items}")
        print(f"{'='*60}\n")

        print("Output files:")
        print(f"  {json_path}")
        print(f"  {table_path}")
        print(f"  {overlay_path}\n")
        return 0

    except Exception as exc:
        import traceback
        print(f"\nFATAL ERROR: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    sys.exit(main())
