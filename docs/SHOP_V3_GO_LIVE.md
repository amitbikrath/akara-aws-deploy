# Shop v3 go-live (needs the owner's yes before step 3)

Nothing here has run. Written 2026-12-09 with the preflight.

## Before
1. `cd akara && node scripts/build-shop-v3.mjs && node scripts/shop-preflight.mjs` must print `0 failed`.
2. Open one Shopify checkout by hand on a phone (add a tee, press Checkout, see the Razorpay/UPI page, close it). A script cannot do this: Shopify's bot shield answers scripts with 403.
   Done 2026-12-09 by the owner on a phone (new page from the Mac over Wi-Fi): checkout opened, UPI and cards shown.

## Go live: option B (no AWS change, recommended first)
3. Upload the new page. It is a new folder, so nothing live is overwritten:
   `scripts/ship.sh $(find frontend/public/akara/shop-v3 -type f)`
   Check: https://www.akara.studio/akara/shop-v3/index.html loads the new shop.
4. Turn on the switch: in `frontend/public/akara/app.jsx` set `const AK_SHOP_V3 = true;`, then
   `scripts/ship.sh frontend/public/akara/app.jsx`. ship.sh backs up the live app.js first
   (folder `_backup_ship_<date>`) and byte-checks the upload.
5. Check on a phone: /shop, /shop/<a handle>, /products/<a handle>?utm_source=x, /shop?region=us,
   the homepage "Shop" buttons. Each must land on the new shop.

Cost of option B: one extra page hop (old shell → new page) on the first visit, about 0.5–1.5 s on 4G.

## Option A (later, faster): CloudFront Function
- Code: `docs/shop-v3-cloudfront-function.js`. Serves the new page at /shop, /shop/{handle}, /products/{handle} with no hop.
- Needs the account root keys and the owner's OK. Do step 3 first.

## Undo (under 5 minutes)
- Option B: set `AK_SHOP_V3 = false` and `scripts/ship.sh frontend/public/akara/app.jsx`
  (or restore `app.js` from the `_backup_ship_<date>` folder ship.sh made). The old shop comes back.
  Bags made in the new shop stay in the browser (`ak3.cart`); the old shop does not read them.
- Option A: detach the function from distribution EBWBTLYBASPTD.
- The /akara/shop-v3/ files can stay; nothing links to them when the switch is off.
