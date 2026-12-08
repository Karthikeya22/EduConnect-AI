"""Demo-course files are readable only behind the local mock flag and only by plain filename."""
import pytest

import grading_server.app as app_mod


@pytest.fixture
def demo_dir(tmp_path, monkeypatch):
    (tmp_path / "paper.pdf").write_bytes(b"%PDF-demo")
    monkeypatch.setattr(app_mod, "_DEMO_FILES_DIR", tmp_path)
    return tmp_path


def test_flag_off_falls_through(demo_dir, monkeypatch):
    monkeypatch.delenv("EDUCONNECT_LOCAL_MOCK_GRADE", raising=False)
    assert app_mod._read_demo_file("/demo-files/paper.pdf") is None


def test_flag_on_reads_file(demo_dir, monkeypatch):
    monkeypatch.setenv("EDUCONNECT_LOCAL_MOCK_GRADE", "1")
    assert app_mod._read_demo_file("/demo-files/paper.pdf") == b"%PDF-demo"


@pytest.mark.parametrize("url", [
    "/demo-files/../.env",
    "/demo-files/sub/paper.pdf",
    "/demo-files/..%2F.env",
    "https://evil.example/demo-files/paper.pdf",
])
def test_rejects_non_plain_names(demo_dir, monkeypatch, url):
    monkeypatch.setenv("EDUCONNECT_LOCAL_MOCK_GRADE", "1")
    assert app_mod._read_demo_file(url) is None


def test_course_file_download_reads_demo_before_canvas_rewrite(demo_dir, monkeypatch):
    monkeypatch.setenv("EDUCONNECT_LOCAL_MOCK_GRADE", "1")
    data = app_mod._download_canvas_file_bytes(
        file_url="/demo-files/paper.pdf", canvas_file_id="900001", canvas_token=None,
    )
    assert data == b"%PDF-demo"


def test_missing_file_errors(demo_dir, monkeypatch):
    monkeypatch.setenv("EDUCONNECT_LOCAL_MOCK_GRADE", "1")
    with pytest.raises(ValueError):
        app_mod._read_demo_file("/demo-files/nope.pdf")
