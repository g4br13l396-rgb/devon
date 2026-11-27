#!/usr/bin/env python3
"""Anteprima statica: legge watchface.xml e lo disegna come apparirebbe a un'ora fissa.

Uso: python3 tools/preview.py [HH:MM:SS] [uscita.png]
Scrive anche app/src/main/res/drawable/preview.png (anteprima mostrata dall'orologio).
"""
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
t = (sys.argv[1] if len(sys.argv) > 1 else "10:08:36").split(":")
H, M, S = int(t[0]), int(t[1]), float(t[2])
SRC = {"HOUR_0_23": H, "MINUTE": M, "SECOND": int(S), "SECOND_MILLISECOND": S,
       "DAY": 27, "BATTERY_PERCENT": 87, "STEP_COUNT": 6842}
STR = {"DAY_OF_WEEK_S": "ven", "MONTH_S": "nov"}


def ev(e):
    e = e.replace("floor", "math.floor")
    e = re.sub(r"\[(\w+)\]", lambda m: str(SRC[m.group(1)]), e)
    if "?" in e:  # solo forme "cond ? a : b" semplici
        c, rest = e.split("?", 1)
        a, b = rest.rsplit(":", 1)
        c = c.replace("&&", " and ")
        return ev(a) if eval(c) else ev(b)
    return eval(e)


def fmt(tmpl, vals):
    out, i = "", 0
    for m in re.finditer(r"%(0?\d*)([ds%])", tmpl):
        pass
    def rep(m):
        nonlocal i
        if m.group(2) == "%":
            return "%"
        v = vals[i]; i += 1
        return ("%" + m.group(1) + m.group(2)) % (int(v) if m.group(2) == "d" else v)
    return re.sub(r"%(0?\d*)([ds%])", rep, tmpl)


root = ET.parse(os.path.join(RES, "raw/watchface.xml")).getroot()
W = int(root.get("width"))
img = Image.new("RGBA", (W, W), (0, 0, 0, 255))
grp = root.find("Scene/Group")
for el in grp:
    if el.tag == "PartImage":
        x, y = float(el.get("x")), float(el.get("y"))
        w, h = float(el.get("width")), float(el.get("height"))
        for tr in el.findall("Transform"):
            if tr.get("target") == "x":
                x = ev(tr.get("value"))
        res = el.find("Image").get("resource")
        im = Image.open(os.path.join(RES, "drawable", res + ".png")).convert("RGBA").resize((round(w), round(h)), Image.LANCZOS)
        img.alpha_composite(im, (round(x), round(y)))
    elif el.tag == "PartText":
        x, y = float(el.get("x")), float(el.get("y"))
        w, h = float(el.get("width")), float(el.get("height"))
        alpha = 255
        for tr in el.findall("Transform"):
            e = tr.get("value")
            if tr.get("target") in ("x", "y") and "?" in e:
                continue  # scatto a riposo: posizione = attributi x/y
            if tr.get("target") == "alpha" and "SECOND_MILLISECOND" in e:
                alpha = 0
                continue
            v = ev(e)
            if tr.get("target") == "x": x = v
            if tr.get("target") == "y": y = v
            if tr.get("target") == "alpha": alpha = v
        if alpha <= 0:
            continue
        font = el.find(".//Font")
        tp = el.find(".//Template")
        vals = [STR.get(p.get("expression").strip("[]"), None) if p.get("expression").strip("[]") in STR
                else ev(p.get("expression")) for p in tp.findall("Parameter")]
        s = fmt(tp.text or "", vals)
        if el.find(".//Upper") is not None:
            s = s.upper()
        f = ImageFont.truetype(os.path.join(RES, "font", font.get("family") + ".ttf"), round(float(font.get("size"))))
        layer = Image.new("RGBA", img.size)
        ImageDraw.Draw(layer).text((x + w / 2, y + h / 2), s, font=f, fill=(237, 237, 237, int(alpha)), anchor="mm")
        img.alpha_composite(layer)
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RES, "drawable/preview.png")
img.save(out)
print(out)
