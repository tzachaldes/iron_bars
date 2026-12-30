# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
rule_based_extractor.py
=======================
Deterministic 4-token pattern matcher for Israeli top-raft rebar drawings,
with semantic zone assignment from zone_mapper.

Validated against: ST-(6083-01)-(97-A)-FD-M2-T.pdf

Three distinct validation dimensions:
  1. LABEL PARSING    — dia/spc/length/layer read from PDF text tokens
  2. QUANTITY         — always None; L= is bar length not distribution span
  3. ZONE ASSIGNMENT  — semantic, from panel titles + grid axis labels (zone_mapper)

Token visual order (pdfplumber left-to-right):
  [dia_mm]@[spacing_cm]  L=[length_mm]  .[layer].ש  [ע.ב|ת.ב]

  "18@15 L=900 .1.ש ע.ב"  → dia=18mm, spc=15cm→150mm, L=900mm, layer=1, top_rebar
  "22@30 L=400 .3.ש ע.ב"  → dia=22mm, spc=30cm→300mm, L=400mm, layer=3, top_rebar
  "18@15 L=600 .1.ש ת.ב"  → dia=18mm, spc=15cm→150mm, L=600mm, layer=1, bottom_rebar
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID

from app.models.models import RebarInstance
from app.services.pdf_parser import TextSpan, DrawingClassification
from app.services.zone_mapper import assign_zones


# ── Token patterns ────────────────────────────────────────────────────────────

_AT_RE    = re.compile(r'^(\d+)@(\d+)$')       # "18@15" → dia=18, spc_cm=15
_L_RE     = re.compile(r'^L=(\d+)$')            # "L=900" → length_mm=900
_LAYER_RE = re.compile(r'^\.[1-4]\.ש$')         # ".1.ש"  → layer=1
_GROUP_RE = re.compile(r'^[עת]\.ב$')            # "ע.ב" | "ת.ב"

_LINE_TOL   = 0.005   # max normalised-y gap for "same visual line"
_ROW_BUCKET = 0.04    # row bucket size for RTL serial-number sort


# ── item_role from label token ────────────────────────────────────────────────

_ROLE_MAP = {
    'ע.ב': 'top_rebar',
    'ת.ב': 'bottom_rebar',
}

def _item_role(token4: str) -> str:
    return _ROLE_MAP.get(token4, 'top_rebar')


# ── RTL sort key ──────────────────────────────────────────────────────────────

@dataclass
class _Detection:
    raw_label:    str
    page:         int
    norm_x:       float
    norm_y:       float
    norm_w:       float
    norm_h:       float
    sheet_type:   str
    item_role:    str
    layer_number: int
    diameter_mm:  float
    spacing_cm:   float
    spacing_mm:   float
    length_mm:    float


def _rtl_key(d: _Detection) -> tuple:
    """page asc → row bucket asc → x desc (rightmost first within row)."""
    return (d.page, round(d.norm_y / _ROW_BUCKET), -d.norm_x)


# ── Core extraction ───────────────────────────────────────────────────────────

def extract_instances(
    spans: list[TextSpan],
    classification: DrawingClassification,
    project_id: UUID,
    upload_id: UUID,
) -> tuple[list[RebarInstance], list[dict]]:
    """
    Pass 1 — strict 4-token sequential scan → FULL_MATCH detections.
    Pass 2 — zone_mapper assigns every detection to a semantic zone.

    Returns (orm_instances, debug_list).

    quantity is always None (quantity_source="unknown") because L= is bar
    length, not a distribution span. No quantity is ever invented.
    """
    sheet_type = classification.drawing_type

    # Sort page→y→x so consecutive tokens on the same line are adjacent
    spans_sorted = sorted(
        spans,
        key=lambda s: (s.page, round(s.abs_y0), s.abs_x0),
    )

    # ── Pass 1: 4-token sequential match ─────────────────────────────────────
    raw_detections: list[_Detection] = []
    i = 0
    while i < len(spans_sorted) - 3:
        s0, s1, s2, s3 = (
            spans_sorted[i], spans_sorted[i+1],
            spans_sorted[i+2], spans_sorted[i+3],
        )

        if not (s0.page == s1.page == s2.page == s3.page):
            i += 1; continue

        if not (
            abs(s0.norm_y - s1.norm_y) < _LINE_TOL and
            abs(s1.norm_y - s2.norm_y) < _LINE_TOL and
            abs(s2.norm_y - s3.norm_y) < _LINE_TOL
        ):
            i += 1; continue

        m0 = _AT_RE.match(s0.text)
        m1 = _L_RE.match(s1.text)
        m2 = _LAYER_RE.match(s2.text)
        m3 = _GROUP_RE.match(s3.text)

        if not (m0 and m1 and m2 and m3):
            i += 1; continue

        dia_mm     = float(m0.group(1))
        spacing_cm = float(m0.group(2))
        length_mm  = float(m1.group(1))
        layer      = int(s2.text[1])
        spacing_mm = spacing_cm * 10.0

        pw, ph = s0.page_w, s0.page_h
        abs_x0 = s0.abs_x0;  abs_x1 = s3.abs_x1
        abs_y0 = min(s.abs_y0 for s in (s0, s1, s2, s3))
        abs_y1 = max(s.abs_y1 for s in (s0, s1, s2, s3))

        raw_detections.append(_Detection(
            raw_label    = f"{s0.text} {s1.text} {s2.text} {s3.text}",
            page         = s0.page,
            norm_x       = abs_x0 / pw,
            norm_y       = abs_y0 / ph,
            norm_w       = max((abs_x1 - abs_x0) / pw, 0.005),
            norm_h       = max((abs_y1 - abs_y0) / ph, 0.003),
            sheet_type   = sheet_type,
            item_role    = _item_role(s3.text),
            layer_number = layer,
            diameter_mm  = dia_mm,
            spacing_cm   = spacing_cm,
            spacing_mm   = spacing_mm,
            length_mm    = length_mm,
        ))
        i += 4

    # RTL-then-top-to-bottom serial ordering
    raw_detections.sort(key=_rtl_key)

    # ── Pass 2: semantic zone assignment ──────────────────────────────────────
    zone_inputs = [
        {
            "serial":       idx,
            "nx":           d.norm_x,
            "ny":           d.norm_y,
            "layer_number": d.layer_number,
            "diameter_mm":  d.diameter_mm,
            "spacing_mm":   d.spacing_mm,
        }
        for idx, d in enumerate(raw_detections, start=1)
    ]
    zone_assignments = assign_zones(zone_inputs)

    # ── Build ORM instances + debug records ───────────────────────────────────
    instances:  list[RebarInstance] = []
    debug_list: list[dict]          = []

    for serial, (det, za) in enumerate(
        zip(raw_detections, zone_assignments), start=1
    ):
        reasoning = (
            f"LABEL PARSED: dia={det.diameter_mm}mm "
            f"spc={det.spacing_cm}cm→{det.spacing_mm}mm "
            f"L={det.length_mm}mm layer={det.layer_number} "
            f"role={det.item_role} sheet={det.sheet_type}. "
            f"QUANTITY: not derivable — L= is bar length not distribution span. "
            f"ZONE: {za.zone_id} via panel title + grid axes "
            f"(panel={za.panel_id} dir={za.panel_direction} band={za.band_id}). "
            f"CLUSTER: {za.cluster_id}."
        )

        inst = RebarInstance(
            id              = uuid.uuid4(),
            project_id      = project_id,
            upload_id       = upload_id,
            serial_number   = serial,
            sheet_type      = det.sheet_type,
            item_role       = det.item_role,
            layer_number    = det.layer_number,
            page_number     = det.page,
            bbox_x          = det.norm_x,
            bbox_y          = det.norm_y,
            bbox_w          = det.norm_w,
            bbox_h          = det.norm_h,
            diameter_mm     = det.diameter_mm,
            spacing_mm      = det.spacing_mm,
            length_mm       = det.length_mm,
            quantity        = None,
            quantity_source = "unknown",
            zone_id         = za.zone_id,
            cluster_id      = za.cluster_id,
            panel_id        = za.panel_id,
            band_id         = za.band_id,
            panel_direction = za.panel_direction,
            raw_label       = det.raw_label,
            confidence      = 0.92,
            reasoning_note  = reasoning,
            status          = "needs_review",
            notes           = "",
        )
        instances.append(inst)

        debug_list.append({
            "serial":          serial,
            "raw_label":       det.raw_label,
            "page":            det.page,
            "bbox": {
                "x": round(det.norm_x, 4), "y": round(det.norm_y, 4),
                "w": round(det.norm_w, 4), "h": round(det.norm_h, 4),
            },
            "sheet_type":      det.sheet_type,
            "item_role":       det.item_role,
            "layer_number":    det.layer_number,
            "diameter_mm":     det.diameter_mm,
            "spacing_mm":      det.spacing_mm,
            "length_mm":       det.length_mm,
            "quantity":        None,
            "quantity_source": "unknown",
            "zone_id":         za.zone_id,
            "cluster_id":      za.cluster_id,
            "panel_id":        za.panel_id,
            "band_id":         za.band_id,
            "panel_direction": za.panel_direction,
            "label_position":  za.label_position_in_zone,
            "label_confidence": 0.92,
            "status":          "needs_review",
            "reasoning_note":  reasoning,
        })

    return instances, debug_list
