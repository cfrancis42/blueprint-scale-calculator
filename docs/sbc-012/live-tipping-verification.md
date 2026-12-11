# SBC-012 live tipping verification

The branch starts at `ab209c4`. The original Cloudflare candidate was inspected
read-only. All four files matched its SHA-256 manifest, and its homepage matched
the starting commit byte for byte.

The owner independently verified production from Mac Terminal. The homepage
returned HTTP 200 and SHA-256
`16538f82b1deed8fe7a6cbc2110342b7c980ec27933f490f2494c1459d33bafd`, an exact match.
The owner also confirmed HTTP 404 and the expected hash for a missing page.
Both paths returned HTTP 403 from the Codex environment. The cause is unresolved.
The owner accepted the independent verification as satisfying the baseline gate.

## Development checks

- Isolated Chromium tests cover the calculator at 320 × 640, 390 × 844 and
  1280 × 900, as well as sandbox navigation, support cooldown, keyboard focus
  and blocked storage.
- With all browser requests intercepted, synthetic live links opened the expected
  simulated Stripe page for each of $1, $2 and $3. The tests cover browser Back,
  origin restrictions, and empty, incomplete, duplicate, test-mode and malformed
  live configurations.
- A temporary review copy of the Cloudflare package passed all four regenerated
  SHA-256 checks. An intercepted Chromium smoke test applied the package CSP,
  ran a conversion and confirmed the support dialog reported Checkout unavailable.
- Vercel Git deployment is disabled for `sbc-012-live-tipping`. GitHub Pages
  publishes from `main`. The draft targets `sbc-012-support-modal`, which was the
  branch at the verified starting commit.

## Production approval

The Stripe connector exposed only the sandbox account. The committed
`liveTipLinks` value stays empty. Before activation, read back the three
existing live links on the intended merchant account and verify that each is
active, one-time, fixed-quantity, and exactly $1, $2 or $3 USD. Confirm the
Checkout configuration preserves those totals. Once production activation is
approved, configure the verified links in amount order and regenerate the inline
script CSP hash and package manifest for that exact artifact.

This work involved no deployment, merge, Stripe settings changes, payments or
additional costs.
