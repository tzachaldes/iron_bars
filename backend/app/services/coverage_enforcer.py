# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
coverage_enforcer.py
====================
Structural workflow completeness enforcement.

INVARIANT
---------
For any 2-D reinforcement sheet (raft, slab, mat, deck):
    Every expected axis MUST produce at least one item.

Zero-output axes are forbidden.
Extraction failure is NOT a valid reason for missing output.

PIPELINE POSITION
-----------------
Called AFTER all extraction passes (forward + reversed_column + rotated)
and AFTER zone assignment. Takes the merged item list and the panel list,
returns the same items plus any coverage-enforced placeholders.

EXPECTED AXES
-------------
Sheet type is determined from the detected panel set:
  - If the panel set contains both X-axis AND Y-axis panels
    → sheet is bidirectional (raft/slab/mat/deck)
    → expected_axes = ["X", "Y"] for the sheet as a whole
  - If only X panels → expected_axes = ["X"]
  - If only Y panels → expected_axes = ["Y"]  (unusual but handled)

Per panel, the expected axis is the panel's declared axis (from its title string).
Coverage enforcement then asks: for each declared-axis panel, does the merged
item list contain at least one item assigned to that panel?

PLACEHOLDER FIELDS
------------------
Placeholders carry the exact structure specified:
  item_kind          = "placeholder"
  extraction_status  = "unresolved"
  blocking           = True
  source             = "coverage_enforced_placeholder"
  reason_code        = "axis_expected_but_no_labels_detected"
  status             = "manual_required"
  confidence         = 0.0
  spec.diameter_mm   = None
  spec.spacing_cm    = None
  spec.length_mm     = None
  spec.quantity      = None

EXPORT GATE
-----------
export_blocked() returns True if ANY item has blocking=True.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
import uuid as _uuid


# ── Spec for a placeholder item (JSON-serialisable) ──────────────────────────

PLACEHOLDER_SPEC = {
    "diameter_mm": None,
    "spacing_cm":  None,
    "length_mm":   None,
    "quantity":    None,
}


# ── Per-panel coverage report ─────────────────────────────────────────────────

@dataclass
class PanelCoverageRow:
    panel_id:           str
    panel_axis:         str            # "X" | "Y"
    expected_axes:      list[str]      # always [panel_axis] for now
    detected_axes:      list[str]      # axes that have ≥1 real item
    items_per_axis:     dict           # {"X": count, "Y": count}
    placeholders_created: list[str]   # axes for which a placeholder was emitted
    coverage_status:    str            # "complete" | "partial" | "placeholder_only"

    def to_dict(self) -> dict:
        return {
            "panel_id":             self.panel_id,
            "panel_axis":           self.panel_axis,
            "expected_axes":        self.expected_axes,
            "detected_axes":        self.detected_axes,
            "items_per_axis":       self.items_per_axis,
            "placeholders_created": self.placeholders_created,
            "coverage_status":      self.coverage_status,
        }


@dataclass
class CoverageEnforcementResult:
    items:            list          # original items + any placeholders (ORM objects or dicts)
    placeholders:     list          # only the newly created placeholders
    panel_coverage:   list[PanelCoverageRow]
    export_blocked:   bool
    blocking_reasons: list[str]

    @property
    def total_items(self) -> int:
        return len(self.items)

    @property
    def placeholder_count(self) -> int:
        return len(self.placeholders)

    def coverage_debug(self) -> list[dict]:
        return [r.to_dict() for r in self.panel_coverage]


# ── Main enforcement function ─────────────────────────────────────────────────

def enforce_coverage(
    items:       list,           # RebarInstance ORM objects (or dicts with same fields)
    panels:      list,           # list[PanelDef] from zone_mapper
    project_id,
    upload_id,
    start_serial: int = 1,
) -> CoverageEnforcementResult:
    """
    Enforce structural completeness. Add placeholders for any panel whose
    declared axis has zero items after all extraction passes.

    Parameters
    ----------
    items        : merged list of all RebarInstance objects from all passes
    panels       : list of PanelDef from detect_panels()
    project_id   : UUID
    upload_id    : UUID
    start_serial : serial number for first placeholder (should be max_serial + 1)

    Returns
    -------
    CoverageEnforcementResult with items list extended by any placeholders
    """
    from app.models.models import RebarInstance

    # Determine which axes exist in the panel set
    all_panel_axes = {p.panel_axis for p in panels}
    is_bidirectional = len(all_panel_axes) > 1   # both X and Y panels present

    # Count real items per panel
    # Use panel_id attribute (set by zone assignment) or bbox to assign
    items_by_panel: dict[str, list] = {}
    for p in panels:
        items_by_panel[p.panel_id] = []

    for item in items:
        pid = getattr(item, 'panel_id', None) or getattr(item, '_panel_id', None)
        if pid and pid in items_by_panel:
            items_by_panel[pid].append(item)

    # Enforce per panel
    new_placeholders: list      = []
    panel_rows:       list[PanelCoverageRow] = []
    serial = start_serial
    blocking_reasons: list[str] = []

    for p in panels:
        pid          = p.panel_id
        panel_axis   = p.panel_axis
        panel_items  = items_by_panel.get(pid, [])

        # Real items in this panel
        real_items = [i for i in panel_items if _item_kind(i) == 'real']
        real_count = len(real_items)

        detected_axes = [panel_axis] if real_count > 0 else []
        items_per_axis = {panel_axis: real_count}
        placeholders_created: list[str] = []

        if real_count == 0:
            # INVARIANT VIOLATION — create coverage-enforced placeholder
            reason = (
                f"Panel {pid} (axis={panel_axis}, layer={p.layer}): "
                f"0 items extracted across all passes. "
                f"Panel exists on this sheet — reinforcement may be present "
                f"but was not extracted. Manual entry required."
            )
            blocking_reasons.append(reason)

            ph = _make_placeholder(
                panel=p,
                project_id=project_id,
                upload_id=upload_id,
                serial=serial,
                reason=reason,
                RebarInstance=RebarInstance,
            )
            new_placeholders.append(ph)
            items_by_panel[pid].append(ph)
            serial += 1
            placeholders_created.append(panel_axis)
            items_per_axis[panel_axis] = 0   # real=0, placeholder emitted

        # Coverage status
        if real_count > 0:
            coverage_status = 'complete'
        elif placeholders_created:
            coverage_status = 'placeholder_only'
        else:
            coverage_status = 'partial'

        panel_rows.append(PanelCoverageRow(
            panel_id=pid,
            panel_axis=panel_axis,
            expected_axes=[panel_axis],
            detected_axes=detected_axes,
            items_per_axis=items_per_axis,
            placeholders_created=placeholders_created,
            coverage_status=coverage_status,
        ))

    # Final item list: originals + new placeholders
    all_items = list(items) + new_placeholders

    export_blocked = bool(new_placeholders) or any(
        _is_blocking(i) for i in items
    )

    return CoverageEnforcementResult(
        items=all_items,
        placeholders=new_placeholders,
        panel_coverage=panel_rows,
        export_blocked=export_blocked,
        blocking_reasons=blocking_reasons,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _item_kind(item) -> str:
    """Return 'real' or 'placeholder' for any item type."""
    # Check ORM attribute first, then dict
    ik = getattr(item, 'item_kind', None)
    if ik is None and isinstance(item, dict):
        ik = item.get('item_kind')
    return ik if ik in ('real', 'placeholder') else 'real'


def _is_blocking(item) -> bool:
    """Return True if this item blocks export."""
    b = getattr(item, 'blocking', None)
    if b is None and isinstance(item, dict):
        b = item.get('blocking', False)
    if b:
        return True
    # Also check status
    status = getattr(item, 'status', None)
    if status is None and isinstance(item, dict):
        status = item.get('status')
    return status == 'manual_required'


def _make_placeholder(panel, project_id, upload_id, serial, reason, RebarInstance):
    """Create a coverage-enforced placeholder RebarInstance."""
    import uuid

    ph = RebarInstance(
        id              = uuid.uuid4(),
        project_id      = project_id,
        upload_id       = upload_id,
        serial_number   = serial,
        sheet_type      = 'unknown',
        item_role       = 'top_rebar',
        layer_number    = panel.layer,
        page_number     = 1,
        bbox_x          = (panel.x_min + panel.x_max) / 2.0,
        bbox_y          = (panel.y_min + panel.y_max) / 2.0,
        bbox_w          = 0.005,
        bbox_h          = 0.003,
        diameter_mm     = None,
        spacing_mm      = None,
        length_mm       = None,
        quantity        = None,
        quantity_source = 'unknown',
        raw_label       = None,
        confidence      = 0.0,
        reasoning_note  = reason,
        status          = 'manual_required',
        notes           = '',
    )
    # Coverage-enforcement-specific fields (set as attributes;
    # backed by DB columns added in migration 0005)
    ph.item_kind         = 'placeholder'
    ph.extraction_status = 'unresolved'
    ph.blocking          = True
    ph.source            = 'coverage_enforced_placeholder'
    ph.reason_code       = 'axis_expected_but_no_labels_detected'
    ph.panel_id          = panel.panel_id
    ph.panel_direction   = panel.panel_axis
    ph.zone_id           = f"{panel.panel_id}_coverage_placeholder"
    ph.cluster_id        = f"{panel.panel_id}_coverage_placeholder"
    ph.band_id           = None

    return ph


# ── Export gate ───────────────────────────────────────────────────────────────

def export_blocked(items: list) -> tuple[bool, list[str]]:
    """
    Return (blocked: bool, reasons: list[str]).
    Export is blocked if ANY item has blocking=True or status='manual_required'
    and has not been resolved.
    """
    blocking: list[str] = []
    for item in items:
        if not _is_blocking(item):
            continue
        # Check if resolved
        status = getattr(item, 'status', None)
        if isinstance(item, dict):
            status = item.get('status')
        if status in ('resolved', 'approved'):
            continue
        pid    = getattr(item, 'panel_id', None) or '?'
        serial = getattr(item, 'serial_number', None) or '?'
        ik     = _item_kind(item)
        rcode  = getattr(item, 'reason_code', None) or ''
        blocking.append(
            f"#{serial} panel={pid} kind={ik} reason={rcode or 'manual_required'}"
        )
    return bool(blocking), blocking
