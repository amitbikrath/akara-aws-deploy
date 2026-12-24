#!/usr/bin/env python3
"""Build frontend/public/akara/darshan/buy.json: which Darshana works show a Buy button.

    python3 scripts/darshan_buy.py            write the file
    python3 scripts/darshan_buy.py --check    compare only (exit 1 when the file is out of date)

Reads only. Sources:
  T Shirt Printing/04_print/_darshan/approvals.json   the owner's yes / no per picture (tile number)
  T Shirt Printing/04_print/_darshan/triage.json      tile number -> gallery id
  T Shirt Printing/04_print/_darshan/print/D###/      finished print files + meta.json (crop, real dpi)
  T Shirt Printing/_catalog/wallart/us.json           USA listings
  live catalog.json                                   what the gallery shows now
  Shopify Storefront API                              what the shop sells now (public token)

Two results per work:
  listed  the work already has its own shop page -> Buy opens that page
  works   the work is sold through the one hidden product DARSHAN-* -> Buy opens the print panel
Anything else gets no button. Run again after new approvals or new listings, then ship buy.json.
Runbook: docs/DARSHAN_BUY.md
"""
import collections, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS = os.environ.get("AKARA_PRINT_ROOT", "/Volumes/AKARA SSD/T Shirt Printing")
DAR = TS + "/04_print/_darshan"
OUT = ROOT + "/frontend/public/akara/darshan/buy.json"
CATALOG = "https://www.akara.studio/akara/darshan/catalog.json"
SHOP = "https://srfvqf-tj.myshopify.com/api/2025-07/graphql.json"
TOKEN = "c19a6e5993655118c7b44df70ec9a3ad"   # public storefront token, same as lib.jsx
HANDLE = "darshana-print-the-artwork-you-chose"

# Print choices. plate S = the 2:3 file, L = the 3:4 file. native_dpi in meta.json is
# measured at an 8 in (S) or 12 in (L) short side, so a 12 in wide print has S dpi * 8/12.
KINDS = [
    # key       sku               plate short side  short in, long in
    ("paper",  "DARSHAN-p12x18", "S", 12, 8),
    ("framed", "DARSHAN-f12x18", "S", 12, 8),
    ("metalS", "DARSHAN-mS",     "S", 8,  8),
    ("metalL", "DARSHAN-mL",     "L", 12, 12),
]
MIN_DPI = 100

# Approved pictures held back after a look at the print file: {tile: "reason"}.
# 2026-12-24: the new, bigger prints are ready (darshan_reframe.py). They wait for the owner's look at the new paint.
HOLD = {n: "new paint, owner has not looked yet" for n in (85, 103, 343, 487, 707)}

# Works listed in the shop before the D-codes existed: tile -> SKU prefix of the listing.
OLD = {240: "GJLK", 267: "JMBV", 291: "BHSN", 292: "BHSH", 506: "VSHW", 598: "ANTA", 599: "BHFL"}


def get(url, body=None):
    h = {"User-Agent": "akara-tools"}
    if body is not None:
        body = json.dumps(body).encode()
        h.update({"Content-Type": "application/json", "X-Shopify-Storefront-Access-Token": TOKEN})
    with urllib.request.urlopen(urllib.request.Request(url, body, h), timeout=30) as r:
        return json.load(r)


def shop(query, country):
    d = get(SHOP, {"query": "query @inContext(country: %s) %s" % (country, query)})
    if d.get("errors"):
        raise SystemExit("Shopify said: %s" % d["errors"])
    return d["data"]


def shop_products(country, search):
    out, after = [], ""
    while True:
        p = shop('{products(first:100%s,query:"%s"){nodes{handle tags availableForSale variants(first:1){nodes{sku}}} pageInfo{hasNextPage endCursor}}}'
                 % (after, search), country)["products"]
        out += p["nodes"]
        if not p["pageInfo"]["hasNextPage"]:
            return out
        after = ',after:"%s"' % p["pageInfo"]["endCursor"]


def main():
    approvals = json.load(open(DAR + "/approvals.json"))
    triage = {r["tile"]: r for r in json.load(open(DAR + "/triage.json"))}
    live = {i["id"].lower(): i for i in get(CATALOG)["items"]}

    # the hidden product: ids and prices come from the shop, never typed here
    p = shop('{product(handle:"%s"){variants(first:20){nodes{id sku availableForSale price{amount}}}}}' % HANDLE, "IN")["product"]
    if not p:
        raise SystemExit("The hidden product %s is not on sale" % HANDLE)
    by_sku = {v["sku"]: v for v in p["variants"]["nodes"]}
    kinds = {}
    for key, sku, plate, _, _ in KINDS:
        v = by_sku[sku]
        if not v["availableForSale"]:
            raise SystemExit(sku + " cannot be bought in India")
        kinds[key] = {"v": v["id"].split("/")[-1], "p": int(float(v["price"]["amount"])), "f": plate}

    # works that have their own shop page
    listed = {}
    india = {}
    for n in shop_products("IN", "tag:'Wall Art'"):
        if "US" in n["tags"] or not n["availableForSale"]:
            continue
        india[(n["variants"]["nodes"][0]["sku"] or "").split("-")[0]] = n["handle"]
    us_live = {n["handle"] for n in shop_products("US", "tag:US") if n["availableForSale"]}
    us = {}
    for code, w in json.load(open(TS + "/_catalog/wallart/us.json")).items():
        for m in ("Framed", "Canvas", "Metal", "Paper", "Acrylic"):
            h = (w["products"].get(m) or {}).get("handle", "").split("/products/")[-1]
            if h and h in us_live:
                us[code] = h
                break

    why = collections.Counter()
    works = {}
    for tile, r in sorted(triage.items()):
        wid, code = r["id"].lower(), "D%03d" % tile
        if wid not in live:
            why["not in the gallery now"] += 1
            continue
        a = india.get(code) or india.get(OLD.get(tile, "-"))
        if a:
            listed[wid] = {"in": a, **({"us": us[code]} if code in us else {})}
            continue
        ap = approvals.get(str(tile)) or {}
        if ap.get("d") != "ok":
            why["not approved: " + str(ap.get("d"))] += 1
            continue
        if tile in HOLD:
            why["held back"] += 1
            continue
        mf = "%s/print/%s/meta.json" % (DAR, code)
        if not os.path.exists(mf):
            why["approved, no print file"] += 1
            continue
        m = json.load(open(mf))
        it = live[wid]
        if m["id"].lower() != wid or m["source"][0] != it["fileKey"].lstrip("/"):
            why["gallery picture changed since the print file"] += 1
            continue
        W, H = m["source_px"]
        e = {"c": code, "k": []}
        for key, _, plate, inch, base in KINDS:
            pl = m["plates"].get(plate)
            if not pl or ap.get(plate) is False or pl["native_dpi"] * base / inch < MIN_DPI:
                continue
            if not os.path.exists("%s/print/%s/%s" % (DAR, code, pl["file"])):
                continue
            e["k"].append(key)
            if m.get("reframed"):              # bigger than the gallery picture: the panel shows its own preview
                pv = "%s/frontend/public/akara/darshan/print/%s-%s.webp" % (ROOT, code, plate)
                if not os.path.exists(pv):
                    raise SystemExit("No panel preview " + pv + ": run scripts/darshan_reframe.py " + code)
                e["pv"] = 1
                continue
            x0, y0, x1, y1 = pl["crop"]
            e[plate] = [round(x0 / W, 4), round(y0 / H, 4), round(x1 / W, 4), round(y1 / H, 4)]
        if not e["k"]:
            why["too few pixels for any size"] += 1
            continue
        if "pv" not in e:
            e["r"] = round(W / H, 4)
        if m["landscape"]:
            e["w"] = 1
        if len(m["source"]) > 1:
            e["n"] = len(m["source"])          # joined strip: this many slides side by side
        if us.get(code):
            e["us"] = us[code]
        works[wid] = e
    why["new, nobody has looked yet"] = len(set(live) - {r["id"].lower() for r in triage.values()})

    data = {"kinds": kinds, "works": works, "listed": listed}
    text = json.dumps(data, separators=(",", ":"), sort_keys=True) + "\n"
    n = collections.Counter(k for w in works.values() for k in w["k"])
    print("%d works in the gallery: %d open the print panel, %d open their own shop page, %d have no button"
          % (len(live), len(works), len(listed), len(live) - len(works) - len(listed)))
    print("  sizes:", dict(n))
    for k, c in why.most_common():
        print("  no button, %s: %d" % (k, c))
    old = open(OUT).read() if os.path.exists(OUT) else ""
    if "--check" in sys.argv:
        print("buy.json is " + ("up to date" if old == text else "OUT OF DATE"))
        sys.exit(old != text)
    if len(works) < 200 and "--force" not in sys.argv:
        raise SystemExit("Only %d works: something is wrong with the sources. Nothing written." % len(works))
    open(OUT, "w").write(text)
    print("wrote %s (%d KB)" % (OUT, len(text) // 1024))


main()
