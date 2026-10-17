# Compliance and safety

These guardrails are enforced in code, not just documented here.

## Data collection

- **Public data only.** Never log in to Instagram, never scrape private
  accounts, never bypass or solve CAPTCHAs, never use stealth or
  fingerprint-spoofing plugins.
- If a fetch is blocked, record `fetch_blocked`, back off, and move on.
- Respect `robots.txt` on third-party websites unless
  `OUTREACH_CRAWL__RESPECT_ROBOTS=false` is explicitly set.
- Store only the fields needed to personalize a message and to prove its
  sources. A delete-by-handle path is provided.

## Messaging

- **No automated Instagram DMs.** Instagram has no API for cold DMs and
  automating them violates Meta's terms. DMs are copy/paste; the user marks them
  sent.
- Every email carries a real sender identity, a physical business address
  (`OUTREACH_EMAIL__BUSINESS_ADDRESS`), a working unsubscribe link, and
  `List-Unsubscribe` headers.
- A global `do_not_contact` list is checked before every send and follow-up.
- Messages must be **grounded**: every claim in a draft maps to a stored source
  fact. No invented facts, prices, or promises.

## Terms-of-service caution

The custom Google scraper and any Instagram page fetching **may violate those
sites' terms of service.** When you want a supported path, use the SERP API
search adapter (`serper` or `serpapi`) and a licensed profile-data provider
rather than the custom scraper. You are responsible for how you run this tool.

The custom Google scraper (`custom_google`) enforces these guardrails in code:

- On any block (`/sorry/` redirect, "unusual traffic" page, or CAPTCHA) it raises
  `BlockedError`, records a cooldown, and refuses further calls until
  `SEARCH__CUSTOM_GOOGLE__COOLDOWN_MINUTES` has elapsed.
- It **never** solves or bypasses a CAPTCHA, uses stealth or fingerprint-spoofing
  plugins, or rotates identities automatically.
- It sleeps a random delay between `MIN_DELAY_S` and `MAX_DELAY_S` before each
  request and reuses a single browser context per adapter instance.
- A provider block ends a run gracefully (the chain falls through or the run stops
  with a clear message), never with a stack trace.
