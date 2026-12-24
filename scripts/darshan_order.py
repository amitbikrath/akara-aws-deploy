#!/usr/bin/env python3
"""One paid Darshana print order -> the exact print file and the Qikink steps. Reads only.

    python3 scripts/darshan_order.py D649 DARSHAN-f12x18 000404c3-7197-4db3-a35b-e31271b4f4d5
                                     |    |              |
                    "Picture no." ---+    +- line SKU    +- "_work_id" on the order line

Stops when the number, the work id and the print file do not belong together.
Runbook: docs/DARSHAN_BUY.md
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRINT = os.environ.get("AKARA_PRINT_ROOT", "/Volumes/AKARA SSD/T Shirt Printing") + "/04_print/_darshan/print"
# Shopify SKU -> plate, words to search on Qikink's product form, size, cost with GST (read 2026-11-21).
FORM = {
    "DARSHAN-p12x18": ("S", "Poster (pick the 2nd result; the 1st is Acrylic)", "12x18", 70.80, 399),
    "DARSHAN-f12x18": ("S", "Framed Poster (pick the Black frame, or Save does nothing)", "12x18", 378.78, 1299),
    "DARSHAN-mS": ("S", "Metal Posters", "8x11.7", 470.82, 1499),
    "DARSHAN-mL": ("L", "Metal Posters", "11.7x15.7", 756.38, 2499),
}
KIND = {"DARSHAN-p12x18": "paper", "DARSHAN-f12x18": "framed", "DARSHAN-mS": "metalS", "DARSHAN-mL": "metalL"}


def plan(code, sku, work_id):
    if sku not in FORM:
        raise SystemExit("STOP. %s is not a Darshana print. Known: %s" % (sku, ", ".join(FORM)))
    plate, word, size, cost, price = FORM[sku]
    folder = "%s/%s" % (PRINT, code)
    if not os.path.exists(folder + "/meta.json"):
        raise SystemExit("STOP. No print file for %s. Is AKARA SSD plugged in?" % code)
    m = json.load(open(folder + "/meta.json"))
    if m["id"].lower() != work_id.lower():
        raise SystemExit("STOP. %s is '%s', but the work id on the order is a different picture. Ask the buyer."
                         % (code, m["title"]))
    w = json.load(open(ROOT + "/frontend/public/akara/darshan/buy.json"))["works"].get(work_id.lower())
    if not w or KIND[sku] not in w["k"]:
        raise SystemExit("STOP. %s is not on sale for %s now. Look at the print file before you print." % (sku, code))
    pl = m["plates"][plate]
    path = "%s/%s" % (folder, pl["file"])
    if not os.path.exists(path):
        raise SystemExit("STOP. The file is missing: " + path)
    return {"code": code, "title": m["title"], "file": path, "proof": "%s/%s-m%s-preview.jpg" % (folder, code, plate),
            "px": pl["px"], "wide": bool(m["landscape"]), "form": word, "size": size, "cost": cost, "price": price}


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    p = plan(*sys.argv[1:])
    print("""%(code)s  %(title)s
PRINT FILE  %(file)s
LOOK AT     %(proof)s   (must be the picture on the order)
SHAPE       %(shape)s, %(w)d x %(h)d px
QIKINK      Create Order -> search "%(form)s" -> size %(size)s
COST        Rs %(cost).2f + courier (about Rs 64 paper, up to Rs 127 metal). Buyer paid Rs %(price)d.
THEN        address + phone from the Shopify order -> Save -> compare the picture -> Move to Live (charges the wallet)
LAST        when Qikink gives the tracking number, put it in Shopify Admin: see docs/DARSHAN_BUY.md, step 5"""
          % dict(p, shape="WIDE" if p["wide"] else "TALL", w=p["px"][0], h=p["px"][1]))


if __name__ == "__main__":
    main()
