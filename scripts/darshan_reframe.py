#!/usr/bin/env python3
"""Print files for works whose print is NOT a crop of the gallery picture: one bigger master, cut to each plate.

    "/Volumes/AKARA SSD/T Shirt Printing/.venv/bin/python" scripts/darshan_reframe.py D085 [D103 ...]

Needs print/D###/master.png (Midjourney reframe + 4K, looked at by eye) and one line in WORKS below.
Writes, per work:
  print/D###/D###-m{S,L}-Front.jpg + preview + meta.json ("reframed": the job it came from)
  frontend/public/akara/darshan/print/D###-{S,L}.webp    small, watermarked: what the Buy panel shows
The files that were there before move to print/D###/before-reframe/.
Then run darshan_buy.py and ship buy.json with the .webp files. Runbook: docs/DARSHAN_BUY.md
"""
import json, os, shutil, sys
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRINT = os.environ.get("AKARA_PRINT_ROOT", "/Volumes/AKARA SSD/T Shirt Printing") + "/04_print/_darshan/print"
SITE = ROOT + "/frontend/public/akara/darshan/print"
FONT = "/System/Library/Fonts/Supplemental/Georgia.ttf"
# c = where the cut window sits along the cut side: 0 = keep the top/left, 50 = middle, 100 = keep the bottom/right.
# S / L = an exact window in master pixels instead (D085: the middle cut would slice Sita's lower hand).
WORKS = {
    "D085": {"c": 0, "job": "a485d7c2-04c2-4524-9ed5-5fe909501352", "S": (8, 0, 4760, 3168)},
    "D103": {"c": 25, "job": "0b6a6341-88aa-4aca-8bec-c01f24c263a7"},
    "D343": {"c": 50, "job": "398bd14c-5b44-43ed-b8e3-46c3f227c2b6"},
    "D487": {"c": 50, "job": "805015ab-6aea-4868-9cf3-2206405254c5 (side paper only; the middle is the owner's file)"},
    "D707": {"c": 12, "job": "651b911c-f371-4c1a-9444-d2cc2a7e3da1"},
}
PLATES = {"S": (2, 3, 8.0), "L": (3, 4, 12.0)}   # ratio short:long, short side in inches at which dpi is measured


def window(w, h, plate, c):
    a, b, _ = PLATES[plate]
    r = b / a if w > h else a / b
    if w / h > r:
        n = round(h * r); lo = round((w - n) * c / 100); return (lo, 0, lo + n, h)
    n = round(w / r); lo = round((h - n) * c / 100); return (0, lo, w, lo + n)


def marked(im):
    im = im.convert("RGBA"); im.thumbnail((1000, 1000), Image.LANCZOS)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f = ImageFont.truetype(FONT, round(max(im.size) * .038)); t = "\u00a9 AKARA"; w = d.textlength(t, font=f)
    for i, fy in enumerate((.18, .5, .82)):
        for fx in ((.25, .75) if i != 1 else (.5,)):
            p = (im.width * fx - w / 2, im.height * fy)
            d.text((p[0] + 1, p[1] + 1), t, font=f, fill=(0, 0, 0, 60)); d.text(p, t, font=f, fill=(255, 255, 255, 88))
    return Image.alpha_composite(im, lay).convert("RGB")


def build(code):
    s, d = WORKS[code], "%s/%s" % (PRINT, code)
    m = json.load(open(d + "/meta.json"))
    im = Image.open(d + "/master.png").convert("RGB")
    old = d + "/before-reframe"
    if not m.get("reframed"):
        os.makedirs(old, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith(".jpg") or f == "meta.json":
                shutil.copy2(d + "/" + f, old + "/" + f)
    m.update(landscape=im.width > im.height, reframed=s["job"], master_px=list(im.size), c=s["c"], plates={})
    os.makedirs(SITE, exist_ok=True)
    for p, (_, _, inch) in PLATES.items():
        box = s.get(p) or window(*im.size, p, s["c"]); cut = im.crop(box); name = "%s-m%s-Front.jpg" % (code, p)
        cut.save(d + "/" + name, "JPEG", quality=97, subsampling=0, dpi=(300, 300))
        pv = cut.copy(); pv.thumbnail((1200, 1200)); pv.save("%s/%s-m%s-preview.jpg" % (d, code, p), quality=88)
        marked(cut).save("%s/%s-%s.webp" % (SITE, code, p), quality=80, method=6)
        dpi = round(min(cut.size) / inch)
        m["plates"][p] = {"file": name, "master_crop": list(box), "px": list(cut.size), "native_dpi": dpi, "dpi": dpi, "upscale": "Midjourney"}
    json.dump(m, open(d + "/meta.json", "w"), indent=1, ensure_ascii=False)
    print(code, {k: (v["px"], v["dpi"]) for k, v in m["plates"].items()})


for c in sys.argv[1:] or sys.exit(__doc__):
    build(c)
