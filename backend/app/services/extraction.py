# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
extraction.py  —  Full rebar extraction pipeline with coverage enforcement
==========================================================================

PASS ORDER
----------
1. Forward extractor       (X-axis panels: "18@15 L=900 .1.ש ע.ב")
2. Reversed-column pass    (Y-axis panels: stacked char-reversed tokens)
3. Rotated-crop pass       (Y-axis fallback: 90° rotation + forward extractor)
4. Merge all items
5. Zone assignment
6. Coverage enforcement    (MANDATORY — fills any zero-output panel with placeholder)
7. Cross-ref detection
8. Coverage report

INVARIANT (must never break)
-----------------------------
Every panel in the detected panel set MUST produce ≥1 item.
If extraction yields 0 for a panel, a coverage-enforced placeholder is inserted.
Placeholders carry  item_kind="placeholder", blocking=True, status="manual_required".
Export is gated by blocking=True items.

Zero-output panels are forbidden. Extraction failure is not a valid reason
for missing output.
"""
from __future__ import annotations

import uuid as _uuid
import re as _re
from dataclasses import dataclass
from uuid import UUID

from app.services.pdf_parser               import extract_text_spans, classify_drawing, TextSpan, DrawingClassification
from app.services.rule_based_extractor     import extract_instances
from app.services.reversed_label_extractor import extract_reversed_instances
from app.services.zone_mapper              import detect_panels, assign_zones, build_coverage_report, zone_summary, PanelDef
from app.services.cross_ref_detector       import detect_cross_refs
from app.services.coverage_enforcer        import enforce_coverage, export_blocked as _export_blocked
from app.models.models                     import RebarInstance

import re as _re
_DIR_CTRL_INLINE = _re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u202c]")


# ── Source tagging helpers ────────────────────────────────────────────────────

def _tag_instances(instances: list[RebarInstance], source: str) -> None:
    """Stamp source, item_kind, extraction_status on a batch of real instances."""
    for inst in instances:
        inst.item_kind         = 'real'
        inst.extraction_status = 'extracted'
        inst.blocking          = False
        inst.source            = source
        inst.reason_code       = None


# ── Rotated crop pass ─────────────────────────────────────────────────────────

@dataclass
class YPanelPassResult:
    panel_id:         str
    original_count:   int    # reversed-column
    rotated_count:    int    # rotated-crop
    chosen_pass:      str    # "reversed_column" | "rotated_crop" | "placeholder"
    fallback_used:    bool
    instances:        list[RebarInstance]
    debug_candidates: list[dict]


def _rotated_crop_pass(
    pdf_path:       str,
    panel:          PanelDef,
    classification: DrawingClassification,
    project_id:     UUID,
    upload_id:      UUID,
    start_serial:   int,
) -> tuple[list[RebarInstance], list[dict]]:
    """
    Crop the Y panel, rotate 90° CW, run forward extractor, transform coords back.
    Returns (instances, debug) in original page coordinates.
    """
    import pdfplumber

    try:
        with pdfplumber.open(pdf_path) as pdf:
            page = pdf.pages[0]
            pw, ph = float(page.width), float(page.height)
            crop   = page.crop((
                panel.x_min * pw, panel.y_min * ph,
                panel.x_max * pw, panel.y_max * ph,
            ))
            cw, ch   = float(crop.width), float(crop.height)
            rotated  = crop.rotate(-90, expand=True)
            rw, rh   = float(rotated.width), float(rotated.height)
            rot_words = rotated.extract_words(x_tolerance=3, y_tolerance=3)

        if not rot_words:
            return [], []

        rot_spans = [
            TextSpan(
                text   = _DIR_CTRL_INLINE.sub('', w['text']).strip(),
                abs_x0 = float(w['x0']),  abs_y0 = float(w['top']),
                abs_x1 = float(w['x1']),  abs_y1 = float(w['bottom']),
                page_w = rw, page_h = rh, page = 1,
            )
            for w in rot_words
            if _DIR_CTRL_INLINE.sub('', w['text']).strip()
        ]

        rot_insts, rot_debug = extract_instances(
            rot_spans, classification,
            project_id=project_id, upload_id=upload_id,
        )

        if not rot_insts:
            return [], []

        # Transform coords back to original page space
        # CW 90°: new_x = orig_y, new_y = cw - orig_x
        # Inverse: orig_crop_x = cw - (ry + rh), orig_crop_y = rx
        for offset, (inst, dbg) in enumerate(zip(rot_insts, rot_debug)):
            rx, ry = inst.bbox_x * rw, inst.bbox_y * rh
            rw_b, rh_b = inst.bbox_w * rw, inst.bbox_h * rh
            ocx = cw - (ry + rh_b)
            ocy = rx
            inst.serial_number = start_serial + offset
            inst.bbox_x = (panel.x_min * pw + ocx) / pw
            inst.bbox_y = (panel.y_min * ph + ocy) / ph
            inst.bbox_w = rh_b / pw
            inst.bbox_h = rw_b / ph
            inst.reasoning_note = f"ROTATED-CROP PASS (90° CW): {inst.reasoning_note or ''}"
            dbg['serial'] = inst.serial_number
            dbg['bbox']   = {'x': round(inst.bbox_x,4), 'y': round(inst.bbox_y,4),
                              'w': round(inst.bbox_w,4), 'h': round(inst.bbox_h,4)}
            dbg['pass']   = 'rotated_crop'

        _tag_instances(rot_insts, 'rotated_crop')
        return rot_insts, rot_debug

    except Exception:
        return [], []


# ── Y-panel orchestrator ──────────────────────────────────────────────────────

def _run_y_panel(
    pdf_path:       str,
    panel:          PanelDef,
    all_spans:      list[TextSpan],
    classification: DrawingClassification,
    project_id:     UUID,
    upload_id:      UUID,
    start_serial:   int,
) -> YPanelPassResult:
    """
    Run BOTH passes for one Y panel. Choose the one with more results.
    Does NOT create placeholders here — coverage_enforcer does that.
    """
    # Pass A: reversed column
    panel_spans = [
        s for s in all_spans
        if panel.x_min <= s.norm_x < panel.x_max
        and panel.y_min <= s.norm_y <= panel.y_max
    ]
    rev_insts, rev_debug = extract_reversed_instances(
        panel_spans, classification,
        project_id=project_id, upload_id=upload_id,
        start_serial=start_serial,
    )
    _tag_instances(rev_insts, 'reversed_column')
    original_count = len(rev_insts)

    # Pass B: rotated crop
    rot_start = start_serial + original_count
    rot_insts, rot_debug = _rotated_crop_pass(
        pdf_path, panel, classification, project_id, upload_id, rot_start,
    )
    rotated_count = len(rot_insts)

    # Choose better pass
    if rotated_count > original_count:
        chosen_insts = rot_insts
        chosen_debug = rot_debug
        chosen_pass  = 'rotated_crop'
        fallback_used = True
    else:
        chosen_insts = rev_insts
        chosen_debug = rev_debug
        chosen_pass  = 'reversed_column'
        fallback_used = False

    # Re-serial
    for i, (inst, dbg) in enumerate(zip(chosen_insts, chosen_debug)):
        inst.serial_number = start_serial + i
        dbg['serial']      = start_serial + i

    return YPanelPassResult(
        panel_id=panel.panel_id,
        original_count=original_count,
        rotated_count=rotated_count,
        chosen_pass=chosen_pass,
        fallback_used=fallback_used,
        instances=chosen_insts,
        debug_candidates=chosen_debug,
    )


# ── Top-level pipeline ────────────────────────────────────────────────────────

def run_extraction(pdf_path: str, project_id: UUID, upload_id: UUID) -> dict:
    """
    Full extraction pipeline with coverage enforcement.

    Strict pass order:
      1. Text + classification
      2. Panel detection
      3. Forward extractor  (X panels)
      4. Reversed-column + rotated-crop  (Y panels)
      5. Merge
      6. Zone assignment
      7. Coverage enforcement  ← MANDATORY, zero-output panels filled here
      8. Cross-refs
      9. Coverage report

    Returns dict with:
      instances          — final item list (real + placeholders)
      panels             — detected PanelDef list
      cross_refs
      coverage_report
      zone_map
      coverage_debug     — per-panel coverage enforcement report
      y_panel_debug      — Y-panel pass selection log
      export_blocked     — bool
      blocking_reasons   — list[str]
      debug_info         — full blob for Upload.debug_info
    """
    # ── 1. Text extraction + classification ──────────────────────────────────
    spans          = extract_text_spans(pdf_path)
    classification = classify_drawing(spans)

    # ── 2. Panel detection ────────────────────────────────────────────────────
    panels = detect_panels(pdf_path)

    # ── 3. X-axis panels — forward extractor ─────────────────────────────────
    x_instances, x_debug = extract_instances(
        spans, classification,
        project_id=project_id, upload_id=upload_id,
    )
    _tag_instances(x_instances, 'forward')

    # ── 4. Y-axis panels — dual pass ─────────────────────────────────────────
    y_panel_results: list[YPanelPassResult] = []
    y_instances: list[RebarInstance]        = []
    next_serial = len(x_instances) + 1

    for panel in panels:
        if panel.panel_axis != 'Y':
            continue
        result = _run_y_panel(
            pdf_path, panel, spans, classification,
            project_id, upload_id, next_serial,
        )
        y_panel_results.append(result)
        y_instances.extend(result.instances)
        next_serial += len(result.instances)

    # ── 5. Merge ──────────────────────────────────────────────────────────────
    merged = x_instances + y_instances

    # ── 6. Zone assignment ────────────────────────────────────────────────────
    det_dicts = [
        {
            'serial':      inst.serial_number,
            'nx':          inst.bbox_x,
            'ny':          inst.bbox_y,
            'diameter_mm': inst.diameter_mm or 0,
            'spacing_mm':  inst.spacing_mm  or 0,
            'length_mm':   inst.length_mm   or 0,
        }
        for inst in merged
    ]
    zone_assignments = assign_zones(det_dicts, panels=panels)

    for inst, za in zip(merged, zone_assignments):
        if not getattr(inst, 'zone_id', None) or 'placeholder' not in str(inst.zone_id):
            inst.zone_id         = za.zone_id
            inst.cluster_id      = za.cluster_id
            inst.panel_id        = za.panel_id
            inst.band_id         = za.band_id
            inst.panel_direction = za.panel_axis

    # ── 7. Coverage enforcement ───────────────────────────────────────────────
    enf = enforce_coverage(
        items=merged,
        panels=panels,
        project_id=project_id,
        upload_id=upload_id,
        start_serial=next_serial,
    )
    all_instances = enf.items

    # ── 8. Cross-references ───────────────────────────────────────────────────
    cross_refs = detect_cross_refs(pdf_path)

    # ── 9. Coverage report ────────────────────────────────────────────────────
    # Re-run zone assignment for placeholders so they appear in zone_summary
    ph_dicts = [
        {
            'serial':      ph.serial_number,
            'nx':          ph.bbox_x,
            'ny':          ph.bbox_y,
            'diameter_mm': 0,
            'spacing_mm':  0,
            'length_mm':   0,
        }
        for ph in enf.placeholders
    ]
    if ph_dicts:
        ph_assignments = assign_zones(ph_dicts, panels=panels)
        for ph, za in zip(enf.placeholders, ph_assignments):
            ph.zone_id         = za.zone_id + '_placeholder'
            ph.cluster_id      = za.cluster_id + '_placeholder'
            ph.panel_direction = za.panel_axis

    full_assignments = zone_assignments + (
        [type('Z', (), {'zone_id': ph.zone_id, 'cluster_id': ph.cluster_id,
                        'panel_id': ph.panel_id, 'panel_axis': ph.panel_direction,
                        'band_index': 0})()
         for ph in enf.placeholders]
    )

    cov_report   = build_coverage_report(panels, zone_assignments, cross_refs=cross_refs)
    zmap         = zone_summary(zone_assignments)
    blocked, reasons = _export_blocked(all_instances)

    # ── Y-panel debug log ─────────────────────────────────────────────────────
    y_panel_debug = [
        {
            'panel_id':             r.panel_id,
            'original_label_count': r.original_count,
            'rotated_label_count':  r.rotated_count,
            'chosen_pass':          r.chosen_pass,
            'fallback_used':        r.fallback_used,
        }
        for r in y_panel_results
    ]

    # ── Debug blob ────────────────────────────────────────────────────────────
    all_debug = x_debug + [d for r in y_panel_results for d in r.debug_candidates]

    debug_info = {
        'sheet_type':       classification.drawing_type,
        'confidence':       round(classification.confidence, 3),
        'detected_title':   classification.detected_title,
        'title_page':       classification.title_page,
        'evidence':         classification.evidence,
        'total_spans':      len(spans),
        'total_instances':  len(all_instances),
        'x_instances':      len(x_instances),
        'y_instances':      len(y_instances),
        'placeholder_count': enf.placeholder_count,
        'candidates':       all_debug,
        'panels':           [p.to_dict() for p in panels],
        'y_panel_debug':    y_panel_debug,
        'coverage_debug':   enf.coverage_debug(),
        'export_blocked':   blocked,
        'blocking_reasons': reasons,
        'cross_refs': [
            {
                'referenced_sheet_id': cr.referenced_sheet_id,
                'context_text':        cr.context_text,
                'note_location':       cr.note_location,
                'note_nx':             cr.note_nx,
                'note_ny':             cr.note_ny,
                'applies_to_rebar':    cr.applies_to_rebar,
                'confidence':          cr.confidence,
            }
            for cr in cross_refs
        ],
        'coverage_report': {
            'total_labels':             cov_report.total_labels,
            'x_label_count':            cov_report.x_label_count,
            'y_label_count':            cov_report.y_label_count,
            'x_cluster_count':          cov_report.x_cluster_count,
            'y_cluster_count':          cov_report.y_cluster_count,
            'unresolved_panels':        cov_report.unresolved_panels,
            'low_coverage_panels':      cov_report.low_coverage_panels,
            'has_coverage_warning':     cov_report.has_coverage_warning,
            'coverage_warning_summary': cov_report.coverage_warning_summary,
            'per_panel':                cov_report.per_panel,
            'per_axis':                 cov_report.per_axis,
        },
        'zone_summary': {
            zid: {
                'zone_id':     z['zone_id'],
                'panel_id':    z['panel_id'],
                'panel_axis':  z['panel_axis'],
                'label_count': z['label_count'],
                'serials':     z['serials'],
                'clusters':    z['clusters'],
            }
            for zid, z in zmap.items()
        },
    }

    return {
        'instances':       all_instances,
        'panels':          panels,
        'cross_refs':      cross_refs,
        'coverage_report': cov_report,
        'zone_map':        zmap,
        'coverage_debug':  enf.coverage_debug(),
        'y_panel_debug':   y_panel_debug,
        'export_blocked':  blocked,
        'blocking_reasons': reasons,
        'debug_info':      debug_info,
    }
