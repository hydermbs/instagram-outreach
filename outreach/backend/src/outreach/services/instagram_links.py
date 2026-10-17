"""Parse Instagram URLs and extract candidate profile handles. Pure, no IO.

Phase 2 validates every handle against the live profile; here we only classify
URLs and surface plausible handles, so text ``@mentions`` are a secondary signal
flagged with ``from_text=True``.
"""

from __future__ import annotations

import re
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel

from outreach.domain.search import SearchResult

UrlKind = Literal["profile", "post", "reel", "story", "tag", "explore", "hub", "other"]

_ALLOWED_HOSTS = frozenset(
    {"instagram.com", "www.instagram.com", "m.instagram.com", "instagr.am"}
)
_HANDLE_RE = re.compile(r"^[A-Za-z0-9._]{1,30}$")
# A real @mention: the @ must not sit inside an email local part.
_MENTION_RE = re.compile(r"(?<![A-Za-z0-9._])@([A-Za-z0-9._]{1,30})")

# First path segments that are Instagram's own routes, never a profile handle.
_HUB_WORDS = frozenset(
    {
        "accounts", "direct", "about", "legal", "developer",
        "directory", "web", "challenge", "popular",
    }
)
_RESERVED = _HUB_WORDS | frozenset(
    {"p", "reel", "reels", "tv", "stories", "explore", "tags", "locations"}
)

# Kinds whose ``handle`` identifies a profile worth registering as a lead.
_PROFILE_KINDS: frozenset[UrlKind] = frozenset({"profile", "post", "reel", "story"})


class ParsedUrl(BaseModel):
    kind: UrlKind
    handle: str | None = None


class ParsedLink(BaseModel):
    handle: str
    source_url: str
    kind: Literal["profile"] = "profile"
    from_text: bool = False


def parse_instagram_url(url: str) -> ParsedUrl:
    """Classify an Instagram URL and extract its profile handle when present."""
    host, segments = _split(url)
    if host not in _ALLOWED_HOSTS:
        return ParsedUrl(kind="other")
    if not segments:
        return ParsedUrl(kind="hub")
    first = segments[0].lower()
    if first in _RESERVED:
        return _parse_reserved(first, segments)
    if not _HANDLE_RE.match(segments[0]):
        return ParsedUrl(kind="other")
    return _parse_owned(first, segments)


def extract_profile_handles(results: list[SearchResult]) -> list[ParsedLink]:
    """One ``ParsedLink`` per distinct handle, URL matches before text mentions."""
    links: list[ParsedLink] = []
    seen: set[str] = set()
    for result in results:
        _add_url_handle(result, links, seen)
    for result in results:
        _add_text_handles(result, links, seen)
    return links


def _split(url: str) -> tuple[str, list[str]]:
    cleaned = url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", cleaned):
        cleaned = f"https://{cleaned}"
    parsed = urlparse(cleaned)
    host = parsed.netloc.lower().split(":")[0]
    segments = [segment for segment in parsed.path.split("/") if segment]
    return host, segments


def _parse_reserved(first: str, segments: list[str]) -> ParsedUrl:
    if first == "p":
        return ParsedUrl(kind="post")
    if first in ("reel", "reels"):
        return ParsedUrl(kind="reel")
    if first == "stories":
        return ParsedUrl(kind="story", handle=_owner_at(segments, 1))
    if first == "explore":
        second = segments[1].lower() if len(segments) > 1 else ""
        return ParsedUrl(kind="tag" if second == "tags" else "explore")
    if first == "tags":
        return ParsedUrl(kind="tag")
    if first in _HUB_WORDS:
        return ParsedUrl(kind="hub")
    return ParsedUrl(kind="other")  # tv, locations


def _parse_owned(owner: str, segments: list[str]) -> ParsedUrl:
    second = segments[1].lower() if len(segments) > 1 else ""
    if second == "p":
        return ParsedUrl(kind="post", handle=owner)
    if second in ("reel", "reels"):
        return ParsedUrl(kind="reel", handle=owner)
    return ParsedUrl(kind="profile", handle=owner)


def _owner_at(segments: list[str], index: int) -> str | None:
    if len(segments) <= index:
        return None
    candidate = segments[index]
    if candidate.lower() in _RESERVED or candidate.lower() == "highlights":
        return None
    return candidate.lower() if _HANDLE_RE.match(candidate) else None


def _add_url_handle(result: SearchResult, links: list[ParsedLink], seen: set[str]) -> None:
    parsed = parse_instagram_url(result.url)
    if parsed.handle is None or parsed.kind not in _PROFILE_KINDS or parsed.handle in seen:
        return
    seen.add(parsed.handle)
    links.append(ParsedLink(handle=parsed.handle, source_url=result.url))


def _add_text_handles(result: SearchResult, links: list[ParsedLink], seen: set[str]) -> None:
    for text in (result.title, result.snippet):
        for match in _MENTION_RE.findall(text or ""):
            handle = match.strip(".").lower()
            if not handle or handle in _RESERVED or handle in seen or not _HANDLE_RE.match(handle):
                continue
            seen.add(handle)
            links.append(ParsedLink(handle=handle, source_url=result.url, from_text=True))
