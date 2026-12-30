# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
"""
pdf_parser.py
=============
PDF text extraction using pdfplumber.
Handles reversed-character Hebrew text (common in Israeli structural PDF exports).

Key finding from ST-(6083-01)-(97-A)-FD-M2-T.pdf:
  Hebrew title-block words are stored character-reversed by the PDF generator.
  "עליון" appears as "ןוילע", "ברזל" as "לזרב", "תחתון" as "ןותחת".
  Rebar label tokens (ע.ב, ת.ב, .1.ש etc.) are NOT reversed — they are
  short enough that the font/encoding preserves them intact.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional
import pdfplumber


_DIR_CTRL = re.compile(r'[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u202c]')

def _clean(text: str) -> str:
    return _DIR_CTRL.sub('', text).strip()


@dataclass
class TextSpan:
    text: str
    page: int
    abs_x0: float
    abs_y0: float
    abs_x1: float
    abs_y1: float
    page_w: float
    page_h: float

    @property
    def norm_x(self) -> float:
        return self.abs_x0 / self.page_w

    @property
    def norm_y(self) -> float:
        return self.abs_y0 / self.page_h

    @property
    def norm_w(self) -> float:
        return max((self.abs_x1 - self.abs_x0) / self.page_w, 0.002)

    @property
    def norm_h(self) -> float:
        return max((self.abs_y1 - self.abs_y0) / self.page_h, 0.003)

    def to_bbox_dict(self) -> dict:
        return {"x": self.norm_x, "y": self.norm_y, "w": self.norm_w, "h": self.norm_h}


@dataclass
class DrawingClassification:
    drawing_type: str        # "top" | "bottom" | "unknown"
    confidence: float
    detected_title: str
    title_page: int
    evidence: list[str] = field(default_factory=list)


# ── Classification patterns ───────────────────────────────────────────────────
# Hebrew text in this PDF class is character-reversed by the generator.
# Both normal and reversed forms are checked.

# Normal (in case some PDFs encode correctly)
_TOP_NORMAL = re.compile(r'(עליו[ןנ]|ברזל.{0,4}עלי|תוכנית.{0,10}ברזל)', re.U)
_BTM_NORMAL = re.compile(r'(תחתו[ןנ]|ברזל.{0,4}תחת)', re.U)

# Reversed (actual encoding in this drawing family)
# "עליון"→"ןוילע", "ברזל"→"לזרב", "תחתון"→"ןותחת", "תוכנית"→"תינכות"
_TOP_REV = re.compile(r'(ןוילע|לזרב.{0,10}ןוילע|תינכות.{0,15}לזרב)', re.U)
_BTM_REV = re.compile(r'(ןותחת|ןותחת.{0,10}לזרב)', re.U)


def extract_text_spans(pdf_path: str) -> list[TextSpan]:
    spans: list[TextSpan] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_idx, page in enumerate(pdf.pages):
            page_num = page_idx + 1
            pw = page.width
            ph = page.height
            words = page.extract_words(x_tolerance=3, y_tolerance=3)
            for w in words:
                text = _clean(w['text'])
                if not text:
                    continue
                spans.append(TextSpan(
                    text=text,
                    page=page_num,
                    abs_x0=w['x0'],
                    abs_y0=w['top'],
                    abs_x1=w['x1'],
                    abs_y1=w['bottom'],
                    page_w=pw,
                    page_h=ph,
                ))
    return spans


def classify_drawing(spans: list[TextSpan]) -> DrawingClassification:
    """
    Classify sheet type from title-block text.
    Handles both normal and character-reversed Hebrew (the latter is common
    in Israeli structural PDFs generated from Revit/AutoCAD via Ghostscript).
    """
    evidence: list[str] = []
    top_score = 0
    btm_score = 0
    detected_title = ""
    title_page = 1

    all_text = ' '.join(s.text for s in spans)

    for pat, label, score_target in [
        (_TOP_NORMAL, "TOP-normal",  "top"),
        (_TOP_REV,    "TOP-reversed","top"),
        (_BTM_NORMAL, "BTM-normal",  "bottom"),
        (_BTM_REV,    "BTM-reversed","bottom"),
    ]:
        hits = pat.findall(all_text)
        if hits:
            count = len(hits)
            evidence.append(f"{label}: {count} hit(s) — e.g. '{hits[0][:30]}'")
            if score_target == "top":
                top_score += count
                if not detected_title:
                    detected_title = hits[0]
            else:
                btm_score += count
                if not detected_title:
                    detected_title = hits[0]

    # Also scan for title-block line that has both "לזרב" and "ןוילע" close together
    for span in spans:
        if 'ןוילע' in span.text and 'לזרב' in span.text:
            evidence.append(f"Single span with both TOP keywords: '{span.text[:40]}' p{span.page}")
            top_score += 2
            if not detected_title:
                detected_title = span.text
                title_page = span.page

    total = top_score + btm_score
    if total == 0:
        return DrawingClassification("unknown", 0.4, detected_title, title_page, evidence)

    if top_score >= btm_score:
        conf = min(top_score / total, 1.0)
        return DrawingClassification("top", round(conf, 2), detected_title, title_page, evidence)
    else:
        conf = min(btm_score / total, 1.0)
        return DrawingClassification("bottom", round(conf, 2), detected_title, title_page, evidence)


def get_page_dimensions(pdf_path: str) -> dict[int, tuple[float, float]]:
    dims: dict[int, tuple[float, float]] = {}
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            dims[i + 1] = (page.width, page.height)
    return dims
