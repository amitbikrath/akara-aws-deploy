#!/usr/bin/env python3
"""Put shop tags (US Instagram Shop) on an Instagram post that is already up.

    ig_tag_post.py <post url or media id> <product id> [<product id> ...]          # dry run
    ig_tag_post.py <post url or media id> <product id> ... --apply                 # send

Product ids are Meta catalog product ids (posts/META_PRODUCT_TAGS.md, row "<CODE> Meta
product ids"). Photos and carousels only (a carousel gets the tags on its first slide; tags sit in a row
near the bottom). Meta refuses tags on a reel after it is up: tag reels when publishing.
Stops when a product is not review_status=approved: Meta refuses those tags.
Token: instagram_long_lived_token in infra/terraform/terraform.tfvars (never printed).
WHY: no publish step adds tags yet (2026-12-15: RDRA reel + carousel carried none).
"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

IG = "17841478364914106"
CATALOG = "2242392293379523"
G = "https://graph.facebook.com/v21.0/"
TFVARS = Path(__file__).resolve().parents[1] / "infra/terraform/terraform.tfvars"
TOKEN = re.search(r'instagram_long_lived_token\s*=\s*"([^"]+)"', TFVARS.read_text()).group(1)


def call(path, data=None, **q):
    q["access_token"] = TOKEN
    url = G + path
    req = (urllib.request.Request(url, data=urllib.parse.urlencode({**q, **data}).encode())
           if data is not None else url + "?" + urllib.parse.urlencode(q))
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit("Meta said: " + e.read().decode()[:500].replace(TOKEN, "<token>"))


def find_media(ref):
    if ref.isdigit():
        return ref
    code = re.search(r"/(?:p|reel)/([^/?]+)", ref)
    if not code:
        sys.exit("Not a post link or media id: " + ref)
    url = G + IG + "/media"
    q = {"fields": "id,permalink", "limit": 50}
    while url:
        r = call(url[len(G):], **q) if url.startswith(G) else json.load(urllib.request.urlopen(url))
        for m in r.get("data", []):
            if code.group(1) in (m.get("permalink") or ""):
                return m["id"]
        url, q = r.get("paging", {}).get("next"), {}
    sys.exit("Post not found in the last pages of @akaraxstudio: " + ref)


def main():
    args = [a for a in sys.argv[1:] if a != "--apply"]
    if len(args) < 2:
        sys.exit(__doc__)
    apply = "--apply" in sys.argv
    media = find_media(args[0])
    pids = args[1:]
    m = call(media, fields="media_type,media_product_type,permalink,children{id,media_type}")
    target, kind = media, m["media_type"]
    if kind == "CAROUSEL_ALBUM":
        first = m["children"]["data"][0]
        target, kind = first["id"], first["media_type"]
    print(f"post {m.get('permalink')} ({m['media_type']}) -> tag media {target} ({kind})")
    if kind != "IMAGE":
        # Meta: updated_tags "applies only to images" (IG Media Product Tags reference).
        # 2026-12-15: RDRA reel -> error 100 / subcode 2207037 for every product.
        sys.exit("Meta cannot add tags to a reel/video after it is up. Tag it by hand in the "
                 "Instagram app (Edit -> Tag products), or put product_tags on the REELS "
                 "container when publishing. Nothing sent.")

    elig = call(IG, fields="shopping_product_tag_eligibility").get("shopping_product_tag_eligibility")
    if not elig:
        sys.exit("Account not eligible for product tags now.")
    bad = []
    for pid in pids:
        p = call(pid, fields="name,review_status,retailer_id")
        # catalog_product_search carries review_status; the product node may not
        status = p.get("review_status") or None     # the node answers "" here
        if status is None:
            word = re.split(r"\W+", p.get("name", ""))[0]
            hits = call(IG + "/catalog_product_search", catalog_id=CATALOG, q=word,
                        limit=100).get("data", [])
            status = next((h.get("review_status") for h in hits
                           if str(h.get("product_id")) == pid
                           or h.get("retailer_id") == p.get("retailer_id")), "unknown")
        print(f"  {pid} {status} {p.get('name', '')[:60]}")
        if status != "approved":
            bad.append(pid)
    if bad:
        sys.exit(f"Not approved yet: {' '.join(bad)}. Try again later. Nothing sent.")

    tags = []
    for i, pid in enumerate(pids):
        t = {"product_id": pid}
        if kind == "IMAGE":
            t.update(x=round((i + 1) / (len(pids) + 1), 3), y=0.9)
        tags.append(t)
    print("now on post:", call(target + "/product_tags").get("data"))
    if not apply:
        print("Dry run. Nothing sent. Add --apply to tag:", json.dumps(tags))
        return
    print("sent:", call(target + "/product_tags", data={"updated_tags": json.dumps(tags)}))
    print("now on post:", call(target + "/product_tags").get("data"))


if __name__ == "__main__":
    main()
