# Blueprint Scale Calculator

Convert between drawing measurements and actual sizes.

## SBC-012 draft

The calculator starts from the verified payment-free Cloudflare release at
`6c6a1b025981b3045c5fce6ef4c360ef2f7f7f43`. This draft replaces the earlier
PR #2 tip prototype and keeps its localhost-only test URL guard. Live Stripe
links appear only on the designated Cloudflare production origin.

The automatic support prompt appears after a successful conversion and uses the
approved seven-day cooldown. Opening support manually is always available and
restarts the cooldown. A browser that blocks storage retains manual support.

## Local verification

Run `python3 tests/regression.py` with Python Playwright and Chromium installed.
Set `CHROMIUM_BIN` to use a system browser. The regression intercepts every
Checkout request and uses synthetic URLs.

[Desktop and mobile previews](docs/sbc-012/previews/README.md) show the
payment-free draft and the sandbox fixture.

If an approved release later packages this HTML for Cloudflare, regenerate the
inline script CSP hash in `_headers` and the package checksums before review.
Keep the existing production artifact and recorded rollback version as-is.

## Stripe sandbox preparation

The existing $1 and $3 links can be reused after read-back confirms active
one-time USD amounts, quantity one, `livemode: false`, and a Stripe
`https://buy.stripe.com/test_…` URL. The approved $2.00 link was created in the same sandbox with automatic tax
disabled. The $1, $2 and $3 link amounts and non-live status were verified by
reading the link and line item for each.

In an untracked copy of `index.html`, set `testTipLinks` to the three verified
links in $1, $2, $3 order. Serve that copy on HTTP loopback only, for example
`python3 -m http.server 4173 --bind 127.0.0.1 --directory <local-copy>`.
The committed sandbox configuration is empty. Verify the Stripe Sandbox banner and
amount before entering official Stripe test data. Keep Stripe's CAPTCHA frame
available and leave optional save-details enrollment off. For each amount,
independently read the Checkout Session and PaymentIntent and verify non-live
mode, paid/completed state, succeeded intent, and the exact USD amount.
Use browser Back on a fresh session and verify it is unpaid with no
PaymentIntent. [Stripe test data](https://docs.stripe.com/testing)

## Live tipping draft

The draft supports three fixed Stripe-hosted tip links on the exact Cloudflare
production origin. The owner visually verified the three configured live links.
The final candidate awaits explicit production approval. The loopback sandbox
workflow above remains available. See the [verification report](docs/sbc-012/live-tipping-verification.md).
