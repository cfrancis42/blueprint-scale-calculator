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

## Owner review and authorization

The owner reported that independent review of draft PR #4 at
`121bb254ba065acd8de8f1dbe25dfecf35c86345` found no blocking issues and explicitly
authorized preparation and isolated testing of the final candidate. The owner
visually verified the amounts, one-time payment configuration, and business
information in Stripe Checkout. This was visual owner verification. There was
no live Stripe API read-back. The accountant’s tax review and actual live payment
verification remain outstanding.

| Tip | Approved Stripe Checkout URL |
| --- | --- |
| $1 USD | `https://buy.stripe.com/5kQ14m7fU5938XIg343ZK00` |
| $2 USD | `https://buy.stripe.com/fZudR857McBva1M7wy3ZK01` |
| $3 USD | `https://buy.stripe.com/00w4gybwabxr3Do18a3ZK02` |

## Final candidate

The separate package is at `/private/tmp/sbc-012-final-cloudflare-candidate`.
Its homepage matches the PR source byte for byte. The original candidate and its
manifest were preserved. Compared with that candidate, the package changes the
homepage, its inline script CSP digest, and the checksum manifest. The inline
script digest is `sha256-mjJHRg2hGxq2nRrvRzoCQjWAN0oE3quCU4XIpVf7wfc=`.

| File | SHA-256 |
| --- | --- |
| `public/index.html` | `daee1f77516e7ff01354c540e3dac3707982c9a69cdf98a078155e7f5ed44bd1` |
| `public/404.html` | `296ec23db975def11438dd28047f56c4cbed8a458eebb68afd721908c20c8fcb` |
| `public/_headers` | `a4c9cde9a3f110a4af839c0a371069f68b9a99dee8933e574573e4df03aeff77` |
| `wrangler.jsonc` | `4b47c4315915541fa852a63a6a19c857b07823285dbaf64170f138e385131c42` |
| `SHA256SUMS` | `6fc66b4689af570beeb3c0c477dc76cb5b346f628f5701eba6332fbe3463fba5` |

## Isolated verification

- All four manifest entries passed. Chromium served the exact package bytes
  with the packaged CSP and checked the packaged 404 response.
- Calculator regression and layout passed at 320 × 640, 390 × 844 and 1280 × 900.
  Axe reported zero violations on the calculator and open support dialog at
  those sizes. Keyboard focus, Escape, Maybe later, focus restoration, cooldown,
  blocked storage, and browser Back passed. Native Safari and manual
  assistive-technology checks were outside this run.
- Each tip’s accessible label and destination matched the approved amount and
  URL. The browser test intercepted every request, blocked service workers, and
  fulfilled the Stripe navigations locally. No request reached Stripe.
- Origin and configuration fixtures exercised the production-only live links,
  loopback-only sandbox links and rejected inputs. Vercel Git deployment remains
  disabled for `sbc-012-live-tipping`. GitHub Pages publishes from `main`.

To reproduce the browser checks, run `python3 tests/regression.py` with
`CLOUDFLARE_CANDIDATE` set to the package directory and `AXE_JS` set to a local
axe-core 4.11.1 bundle. Set `CHROMIUM_BIN` if using system Chrome.

## Deployment after explicit owner approval

1. Confirm approval for the exact manifest digest above. From the candidate
   directory, run `shasum -a 256 SHA256SUMS` and
   `shasum -a 256 -c SHA256SUMS`. Verify the Cloudflare account, Free plan and
   named Worker `blueprint-scale-calculator`. Record the currently serving
   payment-free version ID and confirm its homepage hash and CSP against the
   owner-verified baseline. Resolve any discrepancy before publishing.
2. Using the approved Cloudflare account and installed Wrangler, run
   `wrangler deploy --config wrangler.jsonc` from the exact candidate
   directory. Record the resulting deployment and version IDs.
3. From an environment with production access, verify HTTP 200 and the approved
   homepage hash and CSP, HTTP 404 and the expected 404 hash, both conversion
   directions, support behavior and all three anchor destinations without
   opening Checkout. Confirm the existing calculator URLs, directory and TTC
   redirect still match their preflight behavior.
   [Cloudflare Wrangler deployment](https://developers.cloudflare.com/workers/wrangler/commands/workers/#deploy)

## Rollback after explicit owner approval

If a release smoke check fails, restore only Blueprint’s confirmed preflight
payment-free Worker version at 100% using the Cloudflare Deployments dashboard
or `wrangler rollback <verified-preflight-version-id> --config wrangler.jsonc`.
Issue #46 records `42382c38-f971-4857-b834-c2ab1bfae3cb` as a historical
payment-free version. Confirm the current payment-free version before relying
on that ID. Keep the original verified package available in case the confirmed
version is no longer retained. After rollback, verify the payment-free homepage
hash and CSP, the 404, both conversion directions, and the absence of active
tip links on Blueprint. Already shared Stripe URLs remain usable unless changed
separately at Stripe. [Cloudflare rollback](https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/)

No deployment, merge, Stripe settings change, financial transaction, other
application change or additional cost was incurred. The exact package awaits
explicit owner production approval.
