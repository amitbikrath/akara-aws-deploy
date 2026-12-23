# Shop v3: LIVE since 2026-12-09 (owner's yes, option A)

## What is live
- New shop page: `frontend/public/akara/shop-v3/` → https://www.akara.studio/akara/shop-v3/index.html
  (built from `juice-store-designs/shop-v3/index.html` by `scripts/build-shop-v3.mjs`; webp/png are git-ignored, rebuild before shipping).
- CloudFront Function `akara-www-url-rewrite` (code: `docs/shop-v3-cloudfront-function.js`) on distribution
  EBWBTLYBASPTD, default behaviour, viewer-request. It is the old `akara-admin-url-rewrite` + one rule:
  /shop, /shop/{handle}, /products, /products/{handle} → /akara/shop-v3/index.html. No redirect hop.
  The /content/* behaviours and the admin distribution still use `akara-admin-url-rewrite` (unchanged).
- `app.jsx` `AK_SHOP_V3 = true`: homepage Shop buttons and old `/#shop` go to /shop.

## Change the shop later
1. Edit `juice-store-designs/shop-v3/index.html` (in this repo since 2026-12-23; commit it with the built copy).
2. `cd akara && node scripts/build-shop-v3.mjs && node scripts/shop-preflight.mjs` → must print `0 failed`.
3. `scripts/ship.sh frontend/public/akara/shop-v3/index.html` (plus any changed art).

## Undo (about 5 minutes)
1. CloudFront (root keys): put `arn:aws:cloudfront::738983679688:function/akara-admin-url-rewrite` back on the
   default behaviour of EBWBTLYBASPTD. The config before the change is in `_backup_cloudfront_2026-12-09_004555/`.
2. `app.jsx`: `AK_SHOP_V3 = false`, then `scripts/ship.sh frontend/public/akara/app.jsx`
   (old app.js: `_backup_ship_2026-12-09_010052/`).
3. Bags made in the new shop (`ak3.cart`) are not read by the old shop.

## Checks done before go-live
- Preflight 97/97. Owner opened a checkout by hand on a phone: UPI and cards shown.
- After go-live (headless, analytics blocked): /shop/{handle}, /products/{handle}?utm, ?region=us ($),
  homepage Shop button, /#shop, no script errors; /, /darshan, /rudrashtakam, /checkout.html, admin unchanged.

## 2026-12-09: Account link + member email at checkout
- Menu "Account" went to `akara.studio/#account`, which opened the homepage. It is now "Your orders" → Shopify customer account (same as the header icon).
- A buyer signed in on akara.studio (`localStorage["akara.auth.tokens"]`, id_token `email`) now gets that email sent in `cartCreate.buyerIdentity.email`, so checkout opens with the email filled in. If Shopify refuses the email, the cart is made again without it.
- Verified live with a fake signed-in member: checkout email field = the member email. Prototype backup: `juice-store-designs/shop-v3/index.before-account-2026-12-09.html`; live backup `_backup_ship_2026-12-09_102319`.

## 2026-12-16: link previews per product (LIVE)
- Every /shop/{handle} link showed the shop's T-shirt picture on X/WhatsApp/Facebook.
- `scripts/shop-og-pages.mjs` writes `frontend/public/akara/shop-v3/og/{handle}.html` (341 pages). Run it after adding products, then `ship.sh` the new pages.
- `akara-www-url-rewrite` now sends link-preview bots (Twitterbot, facebookexternalhit, WhatsApp, …) to that page; people still get the shop page. Code: `docs/shop-v3-cloudfront-function.js`.
- Undo: publish the previous code from `_backup_cf_fn_2026-12-16_120342/live.js` (root keys).
