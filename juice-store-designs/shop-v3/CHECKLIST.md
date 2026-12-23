# AKARA shop v3: e-commerce checklist (2026-12-08)

The test phone is 390px wide, 3x screen, on slow 4G (1.6 Mbps, 150 ms delay) with a CPU 4x slower than a Mac. The theme is Murti.

## Speed on phone

| Check | Target | Before | Now |
|---|---|---|---|
| Main photo visible (LCP) | under 2.5 s | 4.4 s ✗ | 2.5–3.5 s ~ (it changes from run to run) |
| First text visible | under 1.8 s | 0.7 s ✓ | 0.9 s ✓ |
| Layout jumps (CLS) | under 0.1 | 0 ✓ | 0 ✓ |
| Screen freezes (blocking JS) | under 200 ms | 0 ✓ | 0 ✓ |
| Page weight at first load | about 1 MB | 1.9 MB ✗ | 1.4 MB ~ |
| Photos sized for the screen | srcset | ✗ | ✓ |
| Hidden 2nd hero photo not downloaded on phone | — | ✗ | ✓ |
| Theme icons are small thumbnails | — | 125 KB each ✗ | 2 KB each ✓ |
| Product descriptions load only when a product opens | — | ✗ | ✓ |
| Products appear after the first page of the catalog loads | — | ✗ | ✓ |

These are left for the live build:
- Write the hero photo into the HTML, not with JS.
- Host the fonts ourselves. They are 224 KB.
- Make the page smaller by not drawing all 74 cards at once.

## Click-through and buying

| Check | Result |
|---|---|
| Price on every card | ✓ |
| Add to bag in 2 taps or fewer | ✓ ("+ Add" adds at once when there is only one option) |
| Size must be chosen before adding, with no size pre-picked | ✓ |
| Add button stays on screen on phone | ✓ |
| Bag icon and count visible on phone | ✓ (fixed: it was pushed off the screen) |
| Bag kept between visits | ✓ |
| Shipping, delivery time and "prepaid only" shown before checkout | ✓ |
| Fit guide next to sizes | ~ one-line note; a real size chart is missing (needs the supplier chart) |
| Sold-out options shown as disabled | ✓ |
| Search: typos, synonyms, many words, a helpful empty result | ✓ |
| Share a product (WhatsApp or phone share sheet) | ✓ added |
| Upsell in the bag, cheaper and same deity | ✓ |
| WhatsApp help on the product and in the footer | ✓ |
| Tap targets at least 44 px on phone | ✓ chips, sort and arrows raised to 40–44 px |
| Wishlist / recently viewed | ✗ not built (low value at 74 products) |
| Reviews | gated: hidden until 5 approved reviews (same rule as the live shop) |

## Trust and legal

| Check | Result |
|---|---|
| Claims match the live shop's facts only | ✓ (no size exchange, no COD, no returns) |
| Shipping, replacement, privacy and terms links | ✓ privacy and terms added |
| Currency shown and region switch | ✓ |
| "Sale" badges come from Shopify compare-at prices | ⚠ only the hoodie and tee have these prices. Remove them in Shopify if no sale is running. |

## Tracking and sharing

| Check | Result |
|---|---|
| GA4 and Meta events: view item, add to cart, begin checkout | ✓ fires when gtag/fbq exist (the live page loads them) |
| Campaign source (UTM) passed to checkout | ✓ |
| Link preview (Open Graph) for WhatsApp shares | ✓ for the shop page |
| Each product has its own real URL (not `#/p/…`) | ✗ needed in the live build, for Google and ads |
| Product data for Google (JSON-LD) | ✗ needed in the live build |

## Accessibility

| Check | Result |
|---|---|
| Pop-ups take keyboard focus, Esc closes | ✓ |
| Text contrast on Murti grey | ✓ (about 6:1) |
| Reduced motion turns off all Murti animation | ✓ |
