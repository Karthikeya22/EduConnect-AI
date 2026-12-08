import io
import threading
import time

from pptx import Presentation
from pptx.util import Inches

from grading_server.utils import file_parsers


def _png(color: int) -> bytes:
    import fitz

    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
    pix.set_rect(pix.irect, (color, 100, 100))
    return pix.tobytes("png")


def _deck(n_pictures: int) -> bytes:
    prs = Presentation()
    for i in range(n_pictures):
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = f"Slide {i + 1}"
        slide.shapes.add_picture(io.BytesIO(_png(i * 40)), Inches(1), Inches(2))
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_slide_pictures_are_described_in_parallel_and_capped(monkeypatch):
    active, peak, calls = 0, 0, []
    lock = threading.Lock()

    def fake_describe(img, mime, api_key=None, provider=None):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            calls.append(img)
        time.sleep(0.2)
        with lock:
            active -= 1
        return f"chart #{len(calls)}"

    monkeypatch.setattr(file_parsers, "_describe_visual", fake_describe)
    text = file_parsers._parse_pptx(_deck(4), api_key="k", provider="openrouter")

    assert len(calls) == 3
    assert peak > 1
    assert text.count("[FIGURE / VISUAL on slide") == 3
    assert "image(s)/chart(s) embedded on this slide" in text.split("=== Slide 4 ===")[1]


def test_no_key_keeps_text_only_behaviour(monkeypatch):
    monkeypatch.setattr(file_parsers, "_describe_visual", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    text = file_parsers._parse_pptx(_deck(1))
    assert "Slide 1" in text and "embedded on this slide" in text
