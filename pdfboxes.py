"""Bezpieczne ustawianie CropBox strony PDF.

Program na chwilę rozszerza CropBox do całej strony (wstawianie na arkusz, spady, skalowanie, białe marginesy)
i potem go przywraca. PyMuPDF przy `set_cropbox` przelicza ramkę na współrzędne PDF i porównuje ją ostro
z MediaBox — dwa przypadki kończyły się błędem „CropBox not in MediaBox”, choć plik jest poprawny:

1. CropBox w pliku wystaje poza MediaBox (nawet o 0,0001 pt; czytniki pokazują część wspólną) — 0.6.1.
2. MediaBox nie zaczyna się od zera, np. [0 8.130016 283.5 404.88] (zgłoszony plik „Bonusowe ID.pdf”): przeliczenie
   404.88 − 396.749984 daje 8.1300159999… < 8.130016 — ramka równa całej stronie „wystaje” o błąd zaokrąglenia.

Dlatego ramka jest liczona tu samodzielnie: przycinana do MediaBox, krawędzie bliskie krawędziom MediaBox
(< 0,001 pt) przyjmują dokładnie jej wartości, i zapisywana wprost do słownika strony.
"""
from __future__ import annotations

import pymupdf as fitz

SNAP = 1e-3   # pt — różnice mniejsze to błędy zaokrąglenia


def media_area(page: fitz.Page) -> fitz.Rect:
    """MediaBox w układzie CropBox/TrimBox MuPDF (y od górnej krawędzi MediaBox)."""
    media = fitz.Rect(page.mediabox)
    return fitz.Rect(media.x0, 0, media.x1, media.height)


def _number(value: float) -> str:
    text = f'{value:.6f}'.rstrip('0').rstrip('.')
    return '0' if text in ('', '-0') else text


def set_cropbox_within(page: fitz.Page, rect) -> None:
    """Ustawia CropBox (układ MuPDF, jak `page.cropbox`) przycięty do MediaBox; gdy nic nie zostaje — cała strona."""
    mb = fitz.Rect(page.mediabox)                      # współrzędne PDF
    r = fitz.Rect(rect)
    edges = [r.x0, mb.y1 - r.y1, r.x1, mb.y1 - r.y0]   # x0, y0, x1, y1 w PDF (y od dołu)
    limits = [mb.x0, mb.y0, mb.x1, mb.y1]
    for i, (low, high) in enumerate(((mb.x0, mb.x1), (mb.y0, mb.y1), (mb.x0, mb.x1), (mb.y0, mb.y1))):
        edges[i] = min(max(edges[i], low), high)
        if abs(edges[i] - limits[i]) < SNAP:
            edges[i] = limits[i]
    if edges[2] - edges[0] <= SNAP or edges[3] - edges[1] <= SNAP:
        edges = limits
    page.parent.xref_set_key(page.xref, 'CropBox', '[' + ' '.join(_number(v) for v in edges) + ']')
