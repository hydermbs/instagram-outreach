"""CSS selectors and pure parsing helpers for the Google results page.

Google's markup changes often, so everything brittle lives here behind a pure
``parse_results_html`` function that the scraper and the tests both use. The
scraper never parses HTML itself.
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlencode, urlparse

from selectolax.lexbor import LexborHTMLParser, LexborNode

from outreach.domain.search import SearchResult

# Ordered fallbacks; Google renames these classes periodically.
RESULT_CONTAINER_CLASSES = ("g", "tF2Cxc", "MjjYud", "Gx5Zad")
SNIPPET_SELECTORS = ("div.VwiC3b", "div.IsZvec", "div[data-sncf]", "span.aCOpRe")
CONSENT_BUTTON_SELECTORS = (
    "button#L2AGLb",
    "button[aria-label='Accept all']",
    "form[action*='consent'] button",
    "div#CXQnmb button",
)

# Markers that mean Google blocked us rather than returned results.
_BLOCK_MARKERS = (
    "our systems have detected unusual traffic",
    "detected unusual traffic from your computer network",
    "to continue, please type the characters",
    "recaptcha",
    "/sorry/index",
)


def parse_results_html(html: str) -> list[SearchResult]:
    """Extract organic results from a Google results page. Never raises."""
    tree = LexborHTMLParser(html)
    results: list[SearchResult] = []
    seen: set[str] = set()
    for title_node in tree.css("h3"):
        anchor = _nearest_anchor(title_node)
        if anchor is None:
            continue
        url = _unwrap_redirect(anchor.attributes.get("href"))
        title = title_node.text(strip=True)
        if url is None or not title or url in seen:
            continue
        seen.add(url)
        results.append(
            SearchResult(
                title=title,
                url=url,
                snippet=_snippet_for(title_node),
                position=len(results) + 1,
            )
        )
    return results


def is_block_page(html: str, url: str) -> bool:
    """True when the page is a CAPTCHA / unusual-traffic / sorry interstitial."""
    if "/sorry/" in url.lower():
        return True
    lowered = html.lower()
    return any(marker in lowered for marker in _BLOCK_MARKERS)


def build_search_url(query: str, *, page: int, num: int, country: str, language: str) -> str:
    params = urlencode(
        {
            "q": query,
            "num": num,
            "start": (page - 1) * num,
            "hl": language,
            "gl": country,
        }
    )
    return f"https://www.google.com/search?{params}"


def _nearest_anchor(node: LexborNode) -> LexborNode | None:
    current = node.parent
    while current is not None:
        if current.tag == "a" and current.attributes.get("href"):
            return current
        current = current.parent
    return None


def _nearest_container(node: LexborNode) -> LexborNode | None:
    current = node.parent
    while current is not None:
        classes = (current.attributes.get("class") or "").split()
        if current.tag == "div" and any(name in classes for name in RESULT_CONTAINER_CLASSES):
            return current
        current = current.parent
    return None


def _snippet_for(title_node: LexborNode) -> str | None:
    container = _nearest_container(title_node)
    if container is None:
        return None
    for selector in SNIPPET_SELECTORS:
        found = container.css_first(selector)
        if found is not None:
            text = found.text(strip=True)
            if text:
                return text
    return None


def _unwrap_redirect(href: str | None) -> str | None:
    if not href:
        return None
    parsed = urlparse(href)
    if parsed.path == "/url":
        target = parse_qs(parsed.query).get("q")
        return target[0] if target else None
    return href if href.startswith("http") else None
