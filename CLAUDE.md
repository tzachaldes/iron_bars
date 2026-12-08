# CLAUDE.md — RebarOS (iron_bars)

Converts Israeli structural drawing PDFs into rebar order tables.
Full background in README.md (business context, validated results).

## Layout
- `main.py` — CLI pipeline. `run_extraction(pdf)` = stages 1-3, pure (no I/O);
  `main()` adds Excel / overlay / items.json output.
- `server.py` — Flask UI + quantity/calibration engine (port 5050).
- `backend/app/services/` — pdf_parser (text spans, reversed Hebrew),
  zone_mapper (panels), cross_ref_detector, extractors.
- `tools/` — token-saving helpers (below). `samples/` — test PDFs + golden outputs.

## Working with PDFs — save tokens
- **Never read a drawing PDF as images.** Use the tools and read their text output:
  - `python tools/inspect_pdf.py samples/X.pdf` — compact summary (panels, item counts)
  - `... --items` item table, `... --grep "REGEX"` matching text spans with positions
  - `... --crop x0,y0,x1,y1 --png <scratchpad>/c.png --dpi 100` — render ONE small
    region (normalized coords) only when text output is not enough.
- After any change to extraction code run `python tools/compare_golden.py`
  (prints only diffs). Update a golden file (`--update`) only when the user
  confirms the new output is correct.
- Pipeline handles page 1 only. Scanned PDFs (no text layer) are not supported.

## Conventions
- Hebrew in these PDFs is often stored char-reversed; see pdf_parser.py docstring.
- Quantities are computed only after real calibration — never invent a quantity;
  unknown = null + manual_required.
- Every panel must yield ≥1 item (placeholder if extraction fails).

## Setup
`pip install -r requirements-runner.txt` (+ `flask` for server.py).
