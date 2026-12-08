import fitz

from grading_server.utils import file_parsers


def _pdf(with_text: bool) -> tuple[bytes, bytes]:
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 120, 80), False)
    pix.set_rect(pix.irect, (200, 30, 30))
    figure = pix.tobytes("png")
    doc = fitz.open()
    page = doc.new_page()
    if with_text:
        page.insert_text((72, 72), "Results. Figure 1 shows grades by condition. " * 3)
    page.insert_image(fitz.Rect(72, 200, 312, 360), stream=figure)
    return doc.tobytes(), figure


def _sent_image(monkeypatch, pdf: bytes) -> bytes:
    sent = []
    monkeypatch.setattr(file_parsers, "_describe_visual", lambda img, *a, **k: sent.append(img) or "a red chart")
    text = file_parsers._parse_pdf(pdf, api_key="k", provider="openrouter")
    assert "a red chart" in text
    assert len(sent) == 1
    return sent[0]


def test_text_page_sends_only_the_embedded_figure(monkeypatch):
    pdf, _ = _pdf(with_text=True)
    sent = fitz.Pixmap(_sent_image(monkeypatch, pdf))
    assert (sent.width, sent.height) == (120, 80)


def test_scanned_page_without_text_still_sends_whole_page(monkeypatch):
    pdf, _ = _pdf(with_text=False)
    sent = fitz.Pixmap(_sent_image(monkeypatch, pdf))
    assert (sent.width, sent.height) == (595, 842)  # whole A4 page at 1.0x
