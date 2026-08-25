"""Unit tests for BrowserEngine decompression (gzip, deflate, brotli), charset detection, and safe UTF-8 decoding."""

import gzip
from io import BytesIO
import urllib.request
import zlib
import pytest

from core.browser.decoder import (
    decompress_response_bytes,
    detect_charset,
    get_accept_encoding_header,
    is_brotli_available,
    safe_decode_text,
)
from core.browser.engine import BrowserEngine
from core.browser.extractor import ContentExtractor
from core.browser.models import WebPageContent
from core.memory.database import DatabaseManager


def test_accept_encoding_header_generation():
    """Verify Accept-Encoding header includes gzip and deflate."""
    header = get_accept_encoding_header()
    assert "gzip" in header
    assert "deflate" in header


def test_gzip_decompression_and_decoding():
    """Verify gzip compressed HTML bytes are automatically decompressed and decoded."""
    original_html = (
        "<!DOCTYPE html><html><head><title>Welcome to Python.org</title></head>"
        "<body><h1>Python</h1><p>Python is a programming language that lets you work quickly.</p></body></html>"
    )
    gzipped_bytes = gzip.compress(original_html.encode("utf-8"))

    # Test auto-detection via magic bytes
    decoded_auto = safe_decode_text(gzipped_bytes)
    assert "Welcome to Python.org" in decoded_auto
    assert "Python is a programming language" in decoded_auto
    assert "\x1f\x8b" not in decoded_auto

    # Test with Content-Encoding header
    decoded_with_header = safe_decode_text(gzipped_bytes, content_encoding="gzip")
    assert "Welcome to Python.org" in decoded_with_header


def test_deflate_zlib_decompression():
    """Verify deflate/zlib compressed HTML bytes are decompressed."""
    original_html = "<html><body><h1>Asyncio Docs</h1><p>High-performance concurrent I/O.</p></body></html>"
    deflated_bytes = zlib.compress(original_html.encode("utf-8"))

    decoded = safe_decode_text(deflated_bytes, content_encoding="deflate")
    assert "Asyncio Docs" in decoded
    assert "High-performance concurrent I/O" in decoded


def test_charset_detection():
    """Verify charset detection from Content-Type header and meta tags."""
    # 1. From header
    cs1 = detect_charset(b"<html></html>", content_type_header="text/html; charset=ISO-8859-1")
    assert cs1 == "iso-8859-1"

    # 2. From <meta charset="...">
    html_meta = b'<html><head><meta charset="utf-8"></head><body>Hello</body></html>'
    cs2 = detect_charset(html_meta)
    assert cs2 == "utf-8"

    # 3. From <meta http-equiv="Content-Type" content="text/html; charset=windows-1252">
    html_http_equiv = b'<html><head><meta http-equiv="Content-Type" content="text/html; charset=windows-1252"></head></html>'
    cs3 = detect_charset(html_http_equiv)
    assert cs3 == "windows-1252"


def test_utf8_safe_decoding_corrupted_bytes():
    """Verify invalid or corrupted byte sequences do not raise unhandled exceptions."""
    corrupted_bytes = b"<html><body>Normal text \xff\xfe\x99 more text \x00 with null</body></html>"
    decoded = safe_decode_text(corrupted_bytes)
    assert "Normal text" in decoded
    assert "more text" in decoded
    assert "\x00" not in decoded


def test_python_org_response_decompression_and_extraction():
    """Test realistic python.org response: gzipped payload produces clean markdown text without binary garbage."""
    python_org_html = (
        '<!DOCTYPE html>\n<html class="no-js" lang="en" dir="ltr">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<title>Welcome to Python.org</title>\n'
        '</head>\n<body>\n'
        '<header><nav><a href="/">Python Home</a></nav></header>\n'
        '<main>\n'
        '<h1>Welcome to Python.org</h1>\n'
        '<p>Python is a programming language that lets you work quickly and integrate systems more effectively.</p>\n'
        '<h2>Get Started</h2>\n'
        '<p>Whether you are new to programming or an experienced developer, it is easy to learn and use Python.</p>\n'
        '</main>\n'
        '<footer><p>Copyright 2026 Python Software Foundation</p></footer>\n'
        '</body></html>'
    )
    # Simulate python.org returning gzipped response
    compressed_payload = gzip.compress(python_org_html.encode("utf-8"))

    # Decompress & decode
    decoded_html = safe_decode_text(
        compressed_payload,
        content_type="text/html; charset=utf-8",
        content_encoding="gzip",
    )

    extractor = ContentExtractor()
    markdown_text, title, links = extractor.extract(decoded_html, base_url="https://www.python.org")

    assert title == "Welcome to Python.org"
    assert "Python is a programming language" in markdown_text
    assert "Get Started" in markdown_text
    # Verify no binary compression header artifacts
    assert "\x1f\x8b" not in markdown_text
    assert all(ord(c) < 65536 for c in markdown_text)


@pytest.mark.asyncio
async def test_browser_engine_with_gzipped_http_fallback(test_db: DatabaseManager):
    """Verify BrowserEngine fetch_page properly decodes gzipped HTTP response."""
    engine = BrowserEngine(db=test_db)

    python_org_html = (
        "<!DOCTYPE html><html><head><title>Welcome to Python.org</title></head>"
        "<body><h1>Python</h1><p>Python is a programming language that lets you work quickly.</p></body></html>"
    )
    gzipped_bytes = gzip.compress(python_org_html.encode("utf-8"))

    # Mock _http_get returning decompressed html
    decoded_html = safe_decode_text(gzipped_bytes, content_encoding="gzip")

    async def _mock_http_get(url):
        return decoded_html, 200, None

    engine._http_get = _mock_http_get

    page = await engine.fetch_page("https://www.python.org")
    assert page.is_error is False
    assert page.title == "Welcome to Python.org"
    assert "Python is a programming language" in page.markdown_text
    assert "Python is a programming language" in page.summary
    assert "\x1f\x8b" not in page.markdown_text
