"""Content Extractor converting HTML into clean structured Markdown and metadata."""

import hashlib
import html
import logging
import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

logger = logging.getLogger("raj.browser.extractor")


class ContentExtractor:
    """Strips web boilerplate and converts HTML into clean semantic Markdown."""

    # Tags to remove entirely along with their inner contents
    NOISE_TAGS = re.compile(
        r"<(?:script|style|nav|footer|header|aside|noscript|svg|iframe|form|canvas|audio|video|select|option)[^>]*>.*?</(?:script|style|nav|footer|header|aside|noscript|svg|iframe|form|canvas|audio|video|select|option)>",
        re.IGNORECASE | re.DOTALL,
    )

    # HTML Comments
    COMMENT_PATTERN = re.compile(r"<!--.*?-->", re.DOTALL)

    def extract(self, raw_html: str, base_url: str = "") -> Tuple[str, str, List[str]]:
        """Extract clean Markdown text, page title, and list of outbound links.

        Returns:
            (markdown_text, title, outbound_links)
        """
        if not raw_html or not raw_html.strip():
            return "", "Empty Page", []

        # 1. Extract Page Title
        title = self._extract_title(raw_html, base_url)

        # 2. Extract Outbound Links before stripping
        links = self._extract_links(raw_html, base_url)

        # 3. Strip noisy tags and comments
        cleaned = self.COMMENT_PATTERN.sub("", raw_html)
        cleaned = self.NOISE_TAGS.sub("", cleaned)

        # 4. Extract main content container if available (e.g. <main>, <article>, <body>)
        body_match = re.search(r"<(?:main|article|body)[^>]*>(.*?)</(?:main|article|body)>", cleaned, re.IGNORECASE | re.DOTALL)
        if body_match:
            cleaned = body_match.group(1)

        # 5. Convert HTML tags to Markdown representations
        markdown = self._html_to_markdown(cleaned)

        # 6. Normalize whitespace
        markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()

        return markdown, title, links

    def _extract_title(self, raw_html: str, base_url: str) -> str:
        """Extract title from <title> or <meta property="og:title">."""
        # Check og:title
        og_match = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', raw_html, re.IGNORECASE)
        if og_match:
            return html.unescape(og_match.group(1).strip())

        # Check <title>
        title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.IGNORECASE | re.DOTALL)
        if title_match:
            t = re.sub(r"\s+", " ", title_match.group(1)).strip()
            return html.unescape(t)

        # Fallback to URL host
        if base_url:
            return urlparse(base_url).netloc
        return "Web Document"

    def _extract_links(self, raw_html: str, base_url: str) -> List[str]:
        """Extract unique absolute links from <a> tags."""
        links = set()
        for match in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\']', raw_html, re.IGNORECASE):
            href = match.group(1).strip()
            if href.startswith(("javascript:", "mailto:", "tel:", "#")):
                continue
            if base_url:
                full_url = urljoin(base_url, href)
            else:
                full_url = href

            if full_url.startswith(("http://", "https://")):
                links.add(full_url)

        return sorted(list(links))[:50]

    def _html_to_markdown(self, html_text: str) -> str:
        """Convert standard HTML tags to Markdown formatting."""
        text = html_text

        # Headings (<h1> to <h6>)
        for level in range(1, 7):
            prefix = "#" * level + " "
            text = re.sub(
                rf"<h{level}[^>]*>(.*?)</h{level}>",
                lambda m: f"\n\n{prefix}{self._strip_tags(m.group(1)).strip()}\n\n",
                text,
                flags=re.IGNORECASE | re.DOTALL,
            )

        # Fenced Code Blocks (<pre><code> or <pre>)
        text = re.sub(
            r"<pre[^>]*><code[^>]*>(.*?)</code></pre>",
            lambda m: f"\n\n```\n{html.unescape(self._strip_tags(m.group(1))).strip()}\n```\n\n",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"<pre[^>]*>(.*?)</pre>",
            lambda m: f"\n\n```\n{html.unescape(self._strip_tags(m.group(1))).strip()}\n```\n\n",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Inline Code (<code>)
        text = re.sub(
            r"<code[^>]*>(.*?)</code>",
            lambda m: f"`{html.unescape(self._strip_tags(m.group(1))).strip()}`",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Bold & Strong
        text = re.sub(
            r"<(?:strong|b)[^>]*>(.*?)</(?:strong|b)>",
            lambda m: f"**{self._strip_tags(m.group(1)).strip()}**",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Italic & Em
        text = re.sub(
            r"<(?:em|i)[^>]*>(.*?)</(?:em|i)>",
            lambda m: f"*{self._strip_tags(m.group(1)).strip()}*",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # List Items (<li>)
        text = re.sub(
            r"<li[^>]*>(.*?)</li>",
            lambda m: f"\n- {self._strip_tags(m.group(1)).strip()}",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Blockquotes (<blockquote>)
        text = re.sub(
            r"<blockquote[^>]*>(.*?)</blockquote>",
            lambda m: f"\n\n> {self._strip_tags(m.group(1)).strip()}\n\n",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Paragraphs (<p>) and line breaks (<br>)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(
            r"<p[^>]*>(.*?)</p>",
            lambda m: f"\n\n{self._strip_tags(m.group(1)).strip()}\n\n",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        # Strip any remaining stray HTML tags
        text = self._strip_tags(text)
        return html.unescape(text)

    def _strip_tags(self, text: str) -> str:
        """Remove remaining HTML tags from string."""
        return re.sub(r"<[^>]+>", " ", text)
