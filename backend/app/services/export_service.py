# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""Excel export — one row per instance, no merging."""
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROLE_LABELS = {
    "top_rebar": "Top rebar", "bottom_rebar": "Bottom rebar",
    "chair": "Chair", "starter": "Starter",
}
STATUS_LABELS = {
    "needs_review": "Needs review", "manual_required": "Manual required",
    "resolved": "Resolved", "approved": "Approved",
}
STATUS_FILLS = {
    "needs_review":    PatternFill("solid", fgColor="FFCCCC"),
    "manual_required": PatternFill("solid", fgColor="FFF3CC"),
    "resolved":        PatternFill("solid", fgColor="CCE5FF"),
    "approved":        PatternFill("solid", fgColor="CCFFCC"),
}
HDR_FILL = PatternFill("solid", fgColor="1E2535")
HDR_FONT = Font(bold=True, color="E8ECF4", size=11)


def _hdr(ws, headers, widths):
    ws.append(headers)
    for ci, w in enumerate(widths, 1):
        cell = ws.cell(row=1, column=ci)
        cell.font = HDR_FONT
        cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        from openpyxl.utils import get_column_letter
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.row_dimensions[1].height = 20


def build_excel(instances: list, export_type: str, project_name: str) -> bytes:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Draft" if export_type == "DRAFT" else "Final Order"
    ws1.freeze_panes = "A2"

    headers = [
        "#", "Sheet type", "Item role", "Layer", "Page",
        "Ø mm", "Spacing mm", "Length mm",
        "Qty", "Qty source", "Status", "Conf%", "Raw label", "Notes",
    ]
    widths = [5, 10, 14, 6, 5, 8, 10, 10, 6, 13, 16, 8, 22, 24]
    _hdr(ws1, headers, widths)

    for inst in instances:
        qty_display = inst.quantity if inst.quantity is not None else "— enter manually"
        row = [
            inst.serial_number,
            getattr(inst, "sheet_type", "") or "",
            ROLE_LABELS.get(getattr(inst, "item_role", ""), ""),
            getattr(inst, "layer_number", "") or "",
            inst.page_number,
            inst.diameter_mm or "",
            inst.spacing_mm or "",
            getattr(inst, "length_mm", "") or "",
            qty_display,
            inst.quantity_source,
            STATUS_LABELS.get(inst.status, inst.status),
            f"{round((inst.confidence or 0)*100)}%" if inst.confidence else "",
            inst.raw_label or "",
            inst.notes or "",
        ]
        ws1.append(row)
        ri = ws1.max_row
        fill = STATUS_FILLS.get(inst.status)
        if fill:
            ws1.cell(row=ri, column=11).fill = fill
        if inst.quantity is None:
            ws1.cell(row=ri, column=9).font = Font(color="CC0000", italic=True)

    # Summary sheet
    ws2 = wb.create_sheet("Summary")
    _hdr(ws2, ["Sheet type", "Item role", "Layer", "Count", "Qty known", "Qty unknown"], [12, 14, 8, 8, 10, 12])
    from collections import defaultdict
    groups = defaultdict(list)
    for inst in instances:
        key = (
            getattr(inst, "sheet_type", "") or "?",
            getattr(inst, "item_role", "") or "?",
            getattr(inst, "layer_number", "") or "",
        )
        groups[key].append(inst)
    for (st, role, layer), insts in sorted(groups.items()):
        known = sum(1 for i in insts if i.quantity is not None)
        unknown = len(insts) - known
        ws2.append([st, ROLE_LABELS.get(role, role), layer, len(insts), known, unknown])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
