import os
import subprocess
import sys

from reportlab.pdfgen import canvas
from roadster.extract.isolation import extract_pdf_isolated


def test_socket_guard_blocks_socket_creation():
    code = (
        "from roadster.extract.worker import install_socket_guard; "
        "install_socket_guard(); import socket; socket.socket()"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode != 0
    assert "network disabled" in result.stderr


def test_isolated_pdf_extraction_reads_synthetic_document(tmp_path):
    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(72, 720, "SYNTHETIC")
    writer.save()

    result = extract_pdf_isolated(path)

    assert result.pages[0].words[0].text == "SYNTHETIC"
    assert result.coverage.checked == 1


def test_timeout_is_unreadable_coverage(tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="worker", timeout=1)

    monkeypatch.setattr(subprocess, "run", timeout)
    result = extract_pdf_isolated(tmp_path / "synthetic.pdf")

    assert result.error == "UNREADABLE"
    assert result.coverage.unassessed == 1


def test_worker_environment_strips_proxies(monkeypatch):
    from roadster.extract.isolation import worker_environment

    monkeypatch.setenv("HTTPS_PROXY", "http://example.invalid")
    monkeypatch.setenv("http_proxy", "http://example.invalid")
    env = worker_environment()
    assert "HTTPS_PROXY" not in env
    assert "http_proxy" not in env
    assert env.get("PATH") == os.environ.get("PATH")
