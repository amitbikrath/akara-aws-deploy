# Buy a print on /darshan

Live since 2026-12-24. A visitor picks a picture, pays in full, and we print and send it by hand.

## How it works

1. `buy.json` lists the works that can be bought. No entry = no Buy sign.
2. **Work with its own shop page** (43): Buy opens that page. Those orders go to Qikink by themselves.
3. **All other print-ready works** (379): Buy opens a panel with up to 4 prints, then the Shopify checkout.
   They are all sold through ONE hidden Shopify product, so the shop is not filled with 379 products.
   The order line carries `Artwork`, `Picture no.` (D-code), `Shape`, and hidden `_work_id`, `_page`.

| Print | SKU | Price | Qikink cost with GST, before courier |
|---|---|---|---|
| Paper 12 x 18 | DARSHAN-p12x18 | 399 | 70.80 |
| Framed 12 x 18 | DARSHAN-f12x18 | 1299 | 378.78 |
| Metal 8 x 11.7 | DARSHAN-mS | 1499 | 470.82 |
| Metal 11.7 x 15.7 | DARSHAN-mL | 2499 | 756.38 |

India only, free delivery, prepaid only. Prices live in Shopify. After a price change run `darshan_buy.py`
and ship `buy.json`; until then the panel sees the difference and shows the buyer the new price first.

## When an order comes (line title "Darśana Print — the artwork you chose")

1. Read `Picture no.`, the SKU and `_work_id` on the order line. Run:
   `python3 scripts/darshan_order.py <Picture no.> <SKU> <_work_id>`
   It gives the exact print file, or says STOP.
2. Look at the proof picture. It must be the picture the buyer chose (open `_page`).
3. Qikink dashboard: Create Order, the product and size from step 1, upload the print file, buyer's address
   and phone. Paper, framed: check that the picture fills the box. Save. The order is On Hold.
4. **Owner:** wallet has money -> Move to Live. This is the step that spends money.
5. Tracking number into Shopify. **Not proven yet: no real order has run.** The stock location "AKARA Darshan
   Prints" is our own fulfilment service. The Shopify connector CANNOT do this step: it has no
   `assigned_fulfillment_orders` permission (checked 2026-12-24). Do it in Shopify Admin: open the order; if it says
   "requested", choose "..." -> Request cancellation, then mark it as fulfilled with the tracking number.
   If Admin refuses, send the buyer the tracking link by e-mail or WhatsApp, and write here what worked.

**First order, look at once:** the order must read "Unfulfilled" or "Fulfilment requested", and the buyer must NOT
have a "shipped" mail. That Shopify only requests, and does not mark it shipped, is assumed, from orders that went to
the Qikink location. If it reads "Fulfilled", turn off automatic fulfilment (Settings -> General -> Order processing).
Also watch the Qikink form with an uploaded paper or framed file: that has not run from this helper yet.

Never move the hidden product to `Qikink_Fulfillment`: Qikink's app would pull it as well.

## Add or remove works

- `python3 scripts/darshan_buy.py`, then `scripts/ship.sh frontend/public/akara/darshan/buy.json`.
- It takes new owner approvals, new print files and new listings by itself.
- To stop one work: add its number to `HOLD` in `scripts/darshan_buy.py`. To stop everything: in Shopify set the
  hidden product to Draft and ship a `buy.json` with empty `works`.
- On 2026-12-24: 724 works, 422 with Buy. The other 302: 212 need a new crop in Midjourney, 48 dropped by the
  owner, 28 too few pixels, 11 new, 3 without a print file.
- **Prints that are bigger than the gallery picture** (85, 103, 343, 487, 707): Midjourney painted more around the
  picture so that nothing is cut. `scripts/darshan_reframe.py D###` cuts `master.png` to the plates and writes the
  small watermarked previews in `public/akara/darshan/print/`. `buy.json` marks them `pv`, and the panel shows that preview.
- When a `pv` work goes on sale for the first time: the owner looks at the new paint first (`anatomy_sheet.py seen`).
  Ship its `.webp` files before `buy.json`.
- 103 was named Shiva-Parvati by mistake; renamed Sita-Rama on 2026-12-24. Its web address keeps the old words on
  purpose, so old links work. The meaning-search numbers for 103 were made from the old text and are not remade.

## Shopify ids

Product 15627604820042 (Unlisted) · service 67748823114 · location 98919776330 · delivery profile 117923577930
· published to Akara Headless 178207457354 and India 231284899914.

## Checks done 2026-12-24

Print crop on the page against the print file: 150 works, all match. Checkout: right price, artwork name, no tax,
phone field, INR 0 delivery in India, no delivery option for USA and Germany. No order was placed, so steps 3 to 5
have not run with a real order yet.
Local test: `docs/tests/darshan_proxy.py 8793`, then http://localhost:8793/darshan (add `?buy=1` to a work page
to open the panel).
