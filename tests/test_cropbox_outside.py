"""Błąd „CropBox not in MediaBox” (zgłoszony przez użytkownika): CropBox wystający poza MediaBox albo MediaBox
nie od zera (błąd zaokrąglenia w PyMuPDF).

Niektóre programy zapisują CropBox minimalnie większy albo przesunięty względem MediaBox. Czytniki pokazują wtedy
część wspólną obu ramek; PyMuPDF odmawia ustawienia takiej ramki. Program na chwilę rozszerza CropBox i potem go
przywraca — przywracana ramka jest teraz przycinana do MediaBox (pdfboxes.set_cropbox_within).
"""
import pytest

fitz = pytest.importorskip('pymupdf')
from engine import Job, Project, Settings, export_pdf, pt  # noqa: E402
import pdftools  # noqa: E402

W, H = pt(100.01), pt(139.96)          # wymiary jak w zgłoszonym pliku
CASES = {
    'wiekszy': ('[0 0 %f %f]' % (W, H), '[-5 -5 %f %f]' % (W + 5, H + 5), '[0 0 %f %f]' % (W, H)),
    'o_wlos': ('[0 0 %.6f %.6f]' % (W, H), '[0 0 %.6f %.6f]' % (W + 1e-4, H + 1e-4), None),
    'przesuniety_media': ('[20 30 %f %f]' % (W + 20, H + 30), '[15 25 %f %f]' % (W + 25, H + 35),
                          '[20 30 %f %f]' % (W + 20, H + 30)),
    # „Bonusowe ID.pdf” (0.6.1 nadal z błędem): MediaBox od y = 8.130016, wszystkie ramki równe MediaBox —
    # przeliczenie w PyMuPDF daje 8.1300159999… < 8.130016 i ramka równa stronie „wystaje” o zaokrąglenie.
    'media_od_8_13': ('[0 8.130016 283.5 404.88]', '[0 8.130016 283.5 404.88]', '[0 8.130016 283.5 404.88]'),
}


def broken_pdf(folder, name):
    media, crop, trim = CASES[name]
    doc = fitz.open()
    page = doc.new_page(width=W, height=H)
    page.draw_rect(page.rect, color=None, fill=(0, 0, 1))
    doc.xref_set_key(page.xref, 'MediaBox', media)
    doc.xref_set_key(page.xref, 'CropBox', crop)
    if trim:
        doc.xref_set_key(page.xref, 'TrimBox', trim)
    path = folder / f'{name}.pdf'
    doc.save(path)
    doc.close()
    return str(path)


@pytest.mark.parametrize('name', CASES)
@pytest.mark.parametrize('scale, white', [('Wypełnij', False), ('Wypełnij', True), ('Dopasuj', False),
                                          ('Bez skalowania', False)])
def test_imposition_accepts_crop_outside_media(tmp_path, name, scale, white):
    s = Settings(sheet_w=450, sheet_h=320, trim_w=100, trim_h=140, bleed=1.5, scale_mode=scale, white_trim=white,
                 mode='Dwustronnie')
    if scale == 'Bez skalowania' and name == 'o_wlos':
        s = Settings(**{**s.__dict__, 'trim_w': 100.01, 'trim_h': 139.96})
    out = tmp_path / 'wynik.pdf'
    assert export_pdf(Project(s, [Job(broken_pdf(tmp_path, name))]), str(out)) == 2
    with fitz.open(out) as doc:
        pix = doc[0].get_pixmap(dpi=20, alpha=False)
    assert (0, 0, 255) in {pix.pixel(x, y) for x in range(0, pix.width, 5) for y in range(0, pix.height, 5)}


@pytest.mark.parametrize('name', CASES)
def test_tools_accept_crop_outside_media(tmp_path, name):
    src = broken_pdf(tmp_path, name)
    pdftools.add_bleed(src, str(tmp_path / 'spady.pdf'), (3, 3, 3, 3), (1, 1, 1, 1), (0, 0, 0, 0))
    pdftools.scale_pages(src, str(tmp_path / 'skala.pdf'), 50, None, percent=True)
    for out in ('spady.pdf', 'skala.pdf'):
        with fitz.open(tmp_path / out) as doc:
            assert len(doc) == 1
