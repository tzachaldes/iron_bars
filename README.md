# RebarOS — Rebar Order Automation from Structural PDFs

> © 2026 Tzach Aldes (צח אלדס). All rights reserved. See [LICENSE](LICENSE).
**Last updated: April 2026 session series**

## What this is
A working prototype that converts structural drawing PDFs into rebar order tables:
PDF → label extraction → panel/zone detection → calibrated quantity calculation → interactive review UI → Excel/JSON export.

## Quick start
```bash
pip install flask pdfplumber openpyxl pillow
python server.py
# open http://localhost:5050
# upload PDF → Run pipeline → Calibrate (enter known dimension) → review table → download Excel
```
CLI only (no UI):
```bash
python main.py --pdf path/to/drawing.pdf --out ./output
```

## Validated against
ST-(6083-01)-(97-A)-FD-M2-T.pdf — Israeli raft slab drawing, 4 panels (L.1–L.4),
38 rebar labels total: 20 forward (X-axis) + 18 character-reversed (Y-axis).

## Key technical achievements
1. **Reversed Hebrew label extraction** — Y-axis labels are stored char-reversed
   in vertical token columns (ב.ע / ש.N. / NNN=L / 51@81). Solved in
   backend/app/services + reimplemented ORM-free in main.py.
2. **Priority-order distribution length** (server.py):
   A. dimension_matched — real dimension annotation from drawing (≥40% of panel span)
   B. grid_refined — structural grid rows (EE…OO) band spans
   C. panel_span — full panel span fallback
   D. no_reliable_span — quantity=null, manual required
3. **HOLD blocking** — items near HOLD zones get quantity=null, blocked_by_hold.
4. **Honest calibration** — quantity ONLY when user provides a real-world dimension.
   quantity = ceil(distribution_length_mm / spacing_mm) + 1
5. **Coverage enforcement** — every panel always produces ≥1 item (placeholder if
   extraction fails). Zero-output panels are forbidden.

## File map
- `server.py`  — Flask UI + quantity engine (THE main file, 1019 lines)
- `main.py`    — CLI pipeline + Excel/overlay generators (800 lines)
- `backend/app/services/` — pdf_parser, zone_mapper, cross_ref_detector, etc.
- `Dockerfile` — containerized runner

## Verified results (test drawing, calibrated at L.1 Y-span=14000mm)
- scale_factor = 9.6265 mm/pt
- 34 items calibrated, 4 HOLD-blocked
- Quality: dimension_matched=15, grid_refined=20, panel_span=3
- Example: item #21 → 671pts × 9.6265 = 6459.4mm → ceil(6459.4/150)+1 = 45 bars

## Business context (from strategy sessions)
- Target user: site engineers doing manual takeoff (also factories selling takeoff service)
- Pricing model: usage packages (10/20 plans, enterprise)
- **CRITICAL LIMITING FACTOR: extraction rate on unseen drawings.**
  Everything validated on ONE drawing. Next step is NOT more code —
  it's collecting 30-50 real drawings from different offices to measure
  and improve coverage. See conversation history for full 3-phase plan.
- Missing engineering pieces: bar shapes/bending schedules (sketch column),
  weight calculation (kg), ת"י 466 bar schedule output format.

## How to resume work with Claude
1. Upload this ZIP at the start of the session
2. Upload the test PDF (or new drawings!)
3. Say: "unzip rebar-runner.zip, read README.md, and run the smoke test"
