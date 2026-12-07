#!/usr/bin/env python3
"""Sync the Meta US catalog (Instagram product tags) from Shopify + Printify.

Catalog "AKARA US — Printify (product tags)" 2242392293379523 feeds the US
Instagram Shop (commerce account 29571440762508885). Meta blocks shops for
India, so this catalog holds only what a US buyer can buy:
  Printify-made products (Printify shop with sales_channel "shopify")
  that the Shopify Storefront says are availableForSale in country US.

Item id = "US-<Shopify variant id>", group = "US-<Shopify product id>".
USD = INR / 93.93 (same rate as the site's ?region=us switch).
Link = https://www.akara.studio/shop/<handle>?region=us. Meta checkout goes to
https://www.akara.studio/checkout.html (frontend/public/checkout.html).

Stock and price are read in the US market (@inContext(country: US)). The
default India market reports Printify items as sold out: that bug once marked
all 22 items out of stock. The run stops if most items look unavailable.

Items that leave the source are set "out of stock", never deleted.

Usage:
  python3 scripts/meta_us_catalog.py            # dry run: print the diff
  python3 scripts/meta_us_catalog.py --apply    # send it to Meta
Secrets: Meta Page token = instagram_long_lived_token in
infra/terraform/terraform.tfvars; Printify token = PRINTIFY_TOKEN in
~/.akara/printify.env. Output never prints a token.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CATALOG = "2242392293379523"
GRAPH = "https://graph.facebook.com/v21.0"
STORE = "srfvqf-tj.myshopify.com"
SF_TOKEN = "c19a6e5993655118c7b44df70ec9a3ad"   # public Storefront token (also in lib.jsx)
SF_VERSION = "2025-07"
RATE = 93.93
TFVARS = Path(__file__).resolve().parent.parent / "infra/terraform/terraform.tfvars"
PRINTIFY_ENV = Path.home() / ".akara/printify.env"

_SECRETS = []

def redact(s):
    s = str(s)
    for t in _SECRETS:
        s = s.replace(t, "REDACTED")
    return re.sub(r"EAA[A-Za-z0-9]{20,}", "REDACTED", s)

def say(*a):
    print(redact(" ".join(str(x) for x in a)))

def secret(path, pattern):
    m = re.search(pattern, path.read_text(), re.M)
    if not m:
        sys.exit(f"secret not found in {path}")
    _SECRETS.append(m.group(1))
    return m.group(1)

def http_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data, headers or {})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(redact(f"HTTP {e.code} {url.split('?')[0]}: {e.read()[:400]!r}"))

# ---- sources ---------------------------------------------------------------

def printify_shopify_ids():
    tok = secret(PRINTIFY_ENV, r"^PRINTIFY_TOKEN=(\S+)")
    h = {"Authorization": "Bearer " + tok, "User-Agent": "akara-tools"}
    shops = http_json("https://api.printify.com/v1/shops.json", headers=h)
    shop = [s for s in shops if s["sales_channel"] == "shopify"][0]["id"]
    ids, page = set(), 1
    while True:
        r = http_json(f"https://api.printify.com/v1/shops/{shop}/products.json?limit=50&page={page}", headers=h)
        for p in r["data"]:
            ext = (p.get("external") or {}).get("id")
            if ext:
                ids.add(str(ext))
        if page >= r.get("last_page", 1):
            return ids
        page += 1

def storefront_us():
    q = """query($after: String) @inContext(country: US) {
      products(first: 100, after: $after) { pageInfo { hasNextPage endCursor }
        nodes { id handle title description availableForSale
          images(first: 10) { nodes { url } }
          variants(first: 20) { nodes { id title availableForSale price { amount currencyCode } } } } } }"""
    out, after = [], None
    while True:
        body = json.dumps({"query": q, "variables": {"after": after}}).encode()
        d = http_json(f"https://{STORE}/api/{SF_VERSION}/graphql.json", body,
                      {"Content-Type": "application/json", "X-Shopify-Storefront-Access-Token": SF_TOKEN})
        if d.get("errors"):
            sys.exit(f"storefront error: {d['errors'][0].get('message')}")
        page = d["data"]["products"]
        out += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return out
        after = page["pageInfo"]["endCursor"]

def num(gid):
    return gid.rsplit("/", 1)[-1]

def wanted_items():
    pf = printify_shopify_ids()
    items, unavailable = {}, 0
    for p in storefront_us():
        pid = num(p["id"])
        if pid not in pf or not p["availableForSale"]:
            continue
        imgs = [i["url"] for i in p["images"]["nodes"]]
        if not imgs:
            continue
        for v in p["variants"]["nodes"]:
            if v["price"]["currencyCode"] != "INR":
                sys.exit(f"unexpected currency {v['price']['currencyCode']}: the USD rate assumes INR")
            if not v["availableForSale"]:
                unavailable += 1
            inr = round(float(v["price"]["amount"]))
            usd = max(1, round(inr / RATE))
            rid = "US-" + num(v["id"])
            items[rid] = {
                "id": rid, "item_group_id": "US-" + pid, "title": p["title"][:200],
                "description": (f"US price: ${usd}. Free US shipping. Checkout shows the same price in "
                                f"Indian rupees (₹{inr:,}); your card converts it back to dollars. "
                                + (p["description"] or p["title"]))[:5000],
                "availability": "in stock" if v["availableForSale"] else "out of stock",
                "condition": "new", "price": f"{usd:.2f} USD",
                "link": f"https://www.akara.studio/shop/{p['handle']}?region=us",
                "image_link": imgs[0], "additional_image_link": imgs[1:10],
                "brand": "AKARA", "size": v["title"][:100],
            }
    total = len(items)
    if total == 0 or unavailable > total / 2:
        sys.exit(f"STOP: {unavailable}/{total} variants unavailable in US. "
                 "Is the US market context working? Nothing sent.")
    return items, len(pf)

# ---- Meta ------------------------------------------------------------------

def meta_items(token):
    out = {}
    url = f"{GRAPH}/{CATALOG}/products?" + urllib.parse.urlencode(
        {"fields": "retailer_id,availability,price,name,url", "limit": 500, "access_token": token})
    while url:
        d = http_json(url)
        for x in d.get("data", []):
            out[x["retailer_id"]] = x
        url = d.get("paging", {}).get("next")
    return out

def meta_price(s):   # "$59.00" -> "59.00 USD"
    m = re.search(r"([\d,]+(?:\.\d+)?)", s or "")
    return f"{float(m.group(1).replace(',', '')):.2f} USD" if m else ""

def diff(want, have):
    reqs, counts = [], {"CREATE": 0, "UPDATE": 0, "GONE": 0, "same": 0}
    for rid, it in want.items():
        cur = have.get(rid)
        if not cur:
            reqs.append({"method": "CREATE", "data": it}); counts["CREATE"] += 1
        elif (cur.get("availability") != it["availability"] or meta_price(cur.get("price")) != it["price"]
              or cur.get("name") != it["title"] or cur.get("url") != it["link"]):
            reqs.append({"method": "UPDATE", "data": it}); counts["UPDATE"] += 1
        else:
            counts["same"] += 1
    for rid, cur in have.items():
        if rid not in want and cur.get("availability") != "out of stock":
            reqs.append({"method": "UPDATE", "data": {"id": rid, "availability": "out of stock"}})
            counts["GONE"] += 1
    return reqs, counts

def main():
    apply = "--apply" in sys.argv
    token = secret(TFVARS, r'instagram_long_lived_token\s*=\s*"([^"]+)"')
    want, n_pf = wanted_items()
    have = meta_items(token)
    reqs, counts = diff(want, have)
    say(f"Printify products in Shopify: {n_pf}. US-buyable variants: {len(want)}. In Meta now: {len(have)}.")
    say("Plan:", counts)
    for r in reqs[:15]:
        d = r["data"]
        say(f"  {r['method']:6} {d['id']} {d.get('price', '')} {d.get('availability', '')} {d.get('title', '')[:60]}")
    if len(reqs) > 15:
        say(f"  ... {len(reqs) - 15} more")
    if not apply or not reqs:
        say("Dry run. Nothing sent." if not apply else "Nothing to send.")
        return
    for i in range(0, len(reqs), 1000):
        body = urllib.parse.urlencode({"item_type": "PRODUCT_ITEM", "requests": json.dumps(reqs[i:i + 1000]),
                                       "access_token": token}).encode()
        r = http_json(f"{GRAPH}/{CATALOG}/items_batch", body)
        say(f"sent {len(reqs[i:i + 1000])}: handles {len(r.get('handles', []))}")
    time.sleep(30)
    after = meta_items(token)
    oos = sum(1 for k in want if after.get(k, {}).get("availability") != "in stock" and want[k]["availability"] == "in stock")
    missing = sum(1 for k in want if k not in after)
    say(f"Check: {len(after)} items in Meta; {missing} not yet listed; {oos} wrongly not in stock.")

if __name__ == "__main__":
    main()
