"""HTTP response decompression, charset detection, and safe UTF-8 text decoding for Browser Intelligence."""

import gzip
import logging
import re
from typing import Any, Dict, Optional
import zlib

logger = logging.getLogger("raj.browser.decoder")

try:
    import brotli  # type: ignore
except ImportError:
    try:
        import brotlicffi as brotli  # type: ignore
    except ImportError:
        brotli = None


def is_brotli_available() -> bool:
    """Check if Brotli decompression is supported in current environment."""
    return brotli is not None


def get_accept_encoding_header() -> str:
    """Build standard Accept-Encoding header based on available decompression algorithms."""
    if is_brotli_available():
        return "gzip, deflate, br"
    return "gzip, deflate"


def decompress_response_bytes(
    raw_bytes: bytes,
    content_encoding: Optional[str] = None,
) -> bytes:
    """Decompress raw HTTP response bytes using gzip, deflate/zlib, or brotli."""
    if not raw_bytes:
        return b""

    encoding = (content_encoding or "").lower().strip()

    # 1. Automatic GZIP Decompression (via header or magic bytes 1f 8b)
    if "gzip" in encoding or raw_bytes[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(raw_bytes)
        except Exception as e:
            logger.debug(f"Gzip decompression error: {e}")
            try:
                # Try raw zlib with gzip header offset
                return zlib.decompress(raw_bytes, 16 + zlib.MAX_WBITS)
            except Exception:
                pass

    # 2. Deflate / Zlib Decompression
    if "deflate" in encoding or raw_bytes[:2] in (b"\x78\x9c", b"\x78\x01", b"\x78\xda", b"\x78\x5e"):
        try:
            return zlib.decompress(raw_bytes)
        except Exception:
            try:
                # Raw deflate without zlib wrapper
                return zlib.decompress(raw_bytes, -zlib.MAX_WBITS)
            except Exception as e:
                logger.debug(f"Deflate decompression error: {e}")

    # 3. Brotli Decompression (if brotli is available)
    if "br" in encoding or (brotli is not None and encoding == ""):
        if brotli is not None:
            try:
                return brotli.decompress(raw_bytes)
            except Exception as e:
                logger.debug(f"Brotli decompression error: {e}")
        else:
            logger.debug("Brotli encoding received but brotli library not installed.")

    return raw_bytes


def detect_charset(
    data_bytes: bytes,
    content_type_header: Optional[str] = None,
) -> str:
    """Detect text charset from Content-Type header or HTML meta tags."""
    # 1. Check Content-Type header
    if content_type_header:
        m = re.search(r"charset=['\"]?([\w-]+)", content_type_header, re.IGNORECASE)
        if m:
            return m.group(1).lower()

    # 2. Inspect initial bytes for <meta charset="...">
    sample = data_bytes[:4096]
    # Meta charset
    m = re.search(rb'<meta[^>]+charset=[\'"]?([a-zA-Z0-9_-]+)', sample, re.IGNORECASE)
    if m:
        try:
            return m.group(1).decode("ascii", errors="ignore").lower()
        except Exception:
            pass

    # Meta http-equiv Content-Type
    m = re.search(rb'<meta[^>]+content=[\'"][^"\'>]*charset=([a-zA-Z0-9_-]+)', sample, re.IGNORECASE)
    if m:
        try:
            return m.group(1).decode("ascii", errors="ignore").lower()
        except Exception:
            pass

    return "utf-8"


def safe_decode_text(
    raw_bytes: bytes,
    content_type: Optional[str] = None,
    content_encoding: Optional[str] = None,
) -> str:
    """Decompress and safely decode raw HTTP bytes into clean string text."""
    if not raw_bytes:
        return ""

    # Step 1: Decompress
    decompressed_bytes = decompress_response_bytes(raw_bytes, content_encoding=content_encoding)

    # Step 2: Detect Charset
    charset = detect_charset(decompressed_bytes, content_type_header=content_type)

    # Step 3: Safe Multi-Stage Decoding
    encodings_to_try = [charset, "utf-8", "latin-1", "cp1252", "iso-8859-1"]
    seen = set()
    ordered_encodings = []
    for enc in encodings_to_try:
        if enc and enc not in seen:
            seen.add(enc)
            ordered_encodings.append(enc)

    for enc in ordered_encodings:
        try:
            text = decompressed_bytes.decode(enc)
            return text.replace("\x00", "")
        except (UnicodeDecodeError, LookupError):
            continue

    # Final fallback: UTF-8 with replacement
    return decompressed_bytes.decode("utf-8", errors="replace").replace("\x00", "")
