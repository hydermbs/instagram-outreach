from __future__ import annotations

import pytest

from outreach.domain.search import SearchResult
from outreach.services.instagram_links import (
    extract_profile_handles,
    parse_instagram_url,
)

# (url, expected_kind, expected_handle)
URL_CASES: list[tuple[str, str, str | None]] = [
    # Profiles, host and scheme variants.
    ("https://www.instagram.com/jane.yoga/", "profile", "jane.yoga"),
    ("http://instagram.com/Jane_Yoga", "profile", "jane_yoga"),
    ("instagram.com/jane.yoga", "profile", "jane.yoga"),
    ("www.instagram.com/jane.yoga/", "profile", "jane.yoga"),
    ("https://m.instagram.com/jane.yoga/", "profile", "jane.yoga"),
    ("https://instagr.am/jane.yoga/", "profile", "jane.yoga"),
    ("HTTPS://INSTAGRAM.COM/JaneYoga/", "profile", "janeyoga"),
    ("https://www.instagram.com/jane.yoga/?hl=en", "profile", "jane.yoga"),
    ("https://www.instagram.com/jane.yoga/#section", "profile", "jane.yoga"),
    ("https://www.instagram.com/jane.yoga/?igshid=abc&hl=en", "profile", "jane.yoga"),
    ("https://www.instagram.com/a.b_c.d/", "profile", "a.b_c.d"),
    ("https://www.instagram.com/jane.yoga/tagged/", "profile", "jane.yoga"),
    ("https://www.instagram.com/jane.yoga/followers/", "profile", "jane.yoga"),
    # Posts and reels carrying an owner handle.
    ("https://www.instagram.com/jane.yoga/p/Cabc123/", "post", "jane.yoga"),
    ("https://www.instagram.com/jane.yoga/reel/CabcReel/", "reel", "jane.yoga"),
    ("https://www.instagram.com/jane.yoga/reels/CabcReel/", "reel", "jane.yoga"),
    # Ownerless posts/reels are rejected as profiles.
    ("https://www.instagram.com/p/CabcXyz/", "post", None),
    ("https://www.instagram.com/reel/CabcXyz/", "reel", None),
    ("https://www.instagram.com/reels/CabcXyz/", "reel", None),
    ("https://www.instagram.com/tv/CabcXyz/", "other", None),
    # Stories.
    ("https://www.instagram.com/stories/jane.yoga/123456/", "story", "jane.yoga"),
    ("https://www.instagram.com/stories/highlights/123/", "story", None),
    # Tags / explore / hub / system routes.
    ("https://www.instagram.com/explore/tags/yoga/", "tag", None),
    ("https://www.instagram.com/explore/", "explore", None),
    ("https://www.instagram.com/tags/yoga/", "tag", None),
    ("https://www.instagram.com/accounts/login/", "hub", None),
    ("https://www.instagram.com/direct/inbox/", "hub", None),
    ("https://www.instagram.com/about/", "hub", None),
    ("https://www.instagram.com/legal/terms/", "hub", None),
    ("https://www.instagram.com/developer/", "hub", None),
    ("https://www.instagram.com/directory/profiles/", "hub", None),
    ("https://www.instagram.com/web/search/", "hub", None),
    ("https://www.instagram.com/challenge/", "hub", None),
    ("https://www.instagram.com/popular/", "hub", None),
    ("https://www.instagram.com/locations/123/place/", "other", None),
    ("https://www.instagram.com/", "hub", None),
    # Reserved words as first segment are never profiles.
    ("https://www.instagram.com/explore", "explore", None),
    # Non-Instagram and redirect hosts are rejected.
    ("https://l.instagram.com/?u=https%3A%2F%2Fexample.com", "other", None),
    ("https://example.com/jane.yoga/", "other", None),
    ("https://facebook.com/jane.yoga", "other", None),
    ("https://instagram.com.evil.com/jane.yoga", "other", None),
    # Handle too long (> 30 chars) or with illegal chars.
    ("https://www.instagram.com/" + "a" * 31 + "/", "other", None),
    ("https://www.instagram.com/jane yoga/", "other", None),
    # Unicode handles are not valid Instagram handles.
    ("https://www.instagram.com/jänë/", "other", None),
    ("https://www.instagram.com/ヨガ/", "other", None),
]


@pytest.mark.parametrize(("url", "kind", "handle"), URL_CASES)
def test_parse_instagram_url(url: str, kind: str, handle: str | None) -> None:
    parsed = parse_instagram_url(url)
    assert parsed.kind == kind
    assert parsed.handle == handle


def test_extract_dedupes_and_preserves_first_seen_order() -> None:
    results = [
        SearchResult(title="a", url="https://www.instagram.com/first/"),
        SearchResult(title="b", url="https://www.instagram.com/second/p/Cxyz/"),
        SearchResult(title="c", url="https://www.instagram.com/first/"),  # duplicate
        SearchResult(title="d", url="https://www.instagram.com/p/Cnoowner/"),  # ownerless
    ]
    links = extract_profile_handles(results)
    assert [link.handle for link in links] == ["first", "second"]
    assert all(link.kind == "profile" for link in links)
    assert all(link.from_text is False for link in links)


def test_text_mentions_are_secondary_and_flagged() -> None:
    results = [
        SearchResult(
            title="Follow @studio.flow",
            url="https://www.instagram.com/jane.yoga/",
            snippet="collab with @jane.yoga and email me at hello@brand.com",
        )
    ]
    links = extract_profile_handles(results)
    by_handle = {link.handle: link for link in links}
    assert by_handle["jane.yoga"].from_text is False  # URL match wins over mention
    assert by_handle["studio.flow"].from_text is True
    assert "brand.com" not in by_handle  # email local part is not a mention


def test_reserved_mentions_are_ignored() -> None:
    results = [
        SearchResult(title="see @explore and @p", url="https://example.com/not-instagram")
    ]
    assert extract_profile_handles(results) == []
