"""Bezpieczne ustawianie CropBox strony PDF.

Część programów zapisuje PDF-y z CropBox choćby minimalnie większym niż MediaBox (np. 0,0001 pt, przesunięty albo
z zapasem). Według specyfikacji PDF liczy się wtedy część wspólna obu ramek i czytniki pokazują stronę normalnie,
ale PyMuPDF odmawia ustawienia takiej ramki („CropBox not in MediaBox”). Program na chwilę rozszerza CropBox do
całej strony (wstawianie na arkusz, spady, skalowanie, białe marginesy) i potem go przywraca — tu ramka jest
najpierw przycinana do MediaBox, czyli dostaje dokładnie ten obszar, który i tak był widoczny.
"""
from __future__ import annotations

import pymupdf as fitz


def media_area(page: fitz.Page) -> fitz.Rect:
    """MediaBox w układzie CropBox/TrimBox MuPDF (y od górnej krawędzi MediaBox)."""
    media = fitz.Rect(page.mediabox)
    return fitz.Rect(media.x0, 0, media.x1, media.height)


def set_cropbox_within(page: fitz.Page, rect) -> None:
    """Ustawia CropBox przycięty do MediaBox; gdy nic nie zostaje — cała strona."""
    media = media_area(page)
    area = fitz.Rect(rect) & media
    page.set_cropbox(media if area.is_empty or area.width <= 0 or area.height <= 0 else area)
