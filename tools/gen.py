#!/usr/bin/env python3
"""Genera grafica e watchface.xml della watchface Devon (Razor) per Watch Face Format v2.

Uso: python3 tools/gen.py
Legge tools/src/content.jpg (meccanismo ripulito, coordinate sorgente 1254x1254)
e tools/src/bezel.png (lunetta circolare, coordinate di uscita 1254x1254).

Strati (dal basso):
  base -> nastri diagonali -> patch1 -> nastro ore -> patch2 -> rulli minuti
  -> nastro secondi -> coperchio con finestre + lunetta -> testi (data, batteria, passi)
I numeri dei nastri si vedono solo attraverso le finestre del coperchio.
"""
import os
import re
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app/src/main/res")
SRC = os.path.join(ROOT, "tools/src")
FONT = os.path.join(RES, "font/roboto_cond_semibold.ttf")

N = 1254          # lato immagine sorgente
OUT = 450         # lato watchface
Z = 0.9           # riduzione del meccanismo dentro la lunetta
B = Z * OUT / N   # da coordinate sorgente a px watchface
A = (N / 2 - N / 2 * Z) * OUT / N


def ox(v):  # coordinata sorgente -> watchface
    return A + B * v


# ------------------------------------------------------------------ finestre (coordinate sorgente)
RECTS = {
    "hourW": (258, 462, 436, 640),
    "hourL": (20, 458, 212, 646),
    "next": (858, 452, 1180, 664),
    "strip": (0, 724, 1254, 796),
}
POLYS = {
    "minT": [(560, 500), (668, 500), (636, 628), (552, 628)],
    "minU": [(676, 500), (800, 500), (790, 628), (646, 628)],
    "dA": [(792, 85), (942, 85), (724, 445), (574, 445)],
    "dB": [(948, 85), (1065, 85), (880, 445), (730, 445)],
    "dL": [(491, 812), (690, 812), (531, 1065), (340, 1065)],
}


def mask_of(names):
    m = np.zeros((N, N), np.uint8)
    for k in names:
        if k in RECTS:
            x0, y0, x1, y1 = RECTS[k]
            cv2.rectangle(m, (x0, y0), (x1, y1), 255, -1)
        else:
            cv2.fillPoly(m, [np.array(POLYS[k], np.int32)], 255)
    return m


def to_out(img, interp=cv2.INTER_LINEAR):
    """sorgente 1254 -> spazio di uscita 1254 (riduzione Z attorno al centro)."""
    c = N / 2
    M = np.float32([[Z, 0, c - c * Z], [0, Z, c - c * Z]])
    return cv2.warpAffine(img, M, (N, N), flags=interp, borderMode=cv2.BORDER_REPLICATE)


def save_rgba(arr_bgra, name, size=OUT):
    im = Image.fromarray(cv2.cvtColor(arr_bgra, cv2.COLOR_BGRA2RGBA))
    im = im.resize((size, size), Image.LANCZOS)
    im.save(os.path.join(RES, "drawable", name + ".png"), optimize=True)


def circle_alpha():
    yy, xx = np.mgrid[0:N, 0:N]
    r = np.hypot(xx - (N - 1) / 2, yy - (N - 1) / 2)
    return np.clip(N / 2 - r, 0, 1)


def build_images():
    content = to_out(cv2.imread(os.path.join(SRC, "content.jpg")))
    bezel = cv2.imread(os.path.join(SRC, "bezel.png"), cv2.IMREAD_UNCHANGED)  # BGRA
    circ = circle_alpha()

    def rgba(bgr, alpha):
        return np.dstack([bgr, (alpha * 255).astype(np.uint8)])

    # base: meccanismo intero
    save_rgba(rgba(content, circ), "base")

    # patch: pezzi di base sopra cui scorrono i nastri ore / minuti
    p1 = to_out(mask_of(["hourW", "hourL", "next", "minT", "minU"]), cv2.INTER_NEAREST) / 255.0
    p2 = to_out(mask_of(["minT", "minU"]), cv2.INTER_NEAREST) / 255.0
    save_rgba(rgba(content, p1), "patch1")
    save_rgba(rgba(content, p2), "patch2")

    # coperchio: meccanismo con le finestre bucate + bordi del nastro secondi + cornice + icona passi + lunetta
    holes = to_out(mask_of(list(RECTS) + list(POLYS)), cv2.INTER_NEAREST)
    holes = cv2.GaussianBlur(holes, (3, 3), 0) / 255.0
    # fuori dal cerchio: nero pieno, così nulla sporge oltre la lunetta
    cov = content.astype(np.float32) * circ[..., None]
    alpha = 1 - holes * circ

    def paint_rect(x0, y0, x1, y1, col, a=1.0):
        nonlocal cov, alpha
        X0, Y0, X1, Y1 = [int(round(N / 2 + (v - N / 2) * Z)) for v in (x0, y0, x1, y1)]
        cov[Y0:Y1, X0:X1] = cov[Y0:Y1, X0:X1] * (1 - a) + np.array(col, np.float32) * a
        alpha[Y0:Y1, X0:X1] = np.maximum(alpha[Y0:Y1, X0:X1], a)

    paint_rect(0, 722, 1254, 724, (62, 58, 58))   # bordi nastro secondi
    paint_rect(0, 796, 1254, 798, (62, 58, 58))
    layer = np.dstack([cov, alpha * 255]).astype(np.uint8)

    # cornice fissa del secondo (src: centro x 563, 86x88) e impronte nel riquadro passi
    pil = Image.fromarray(cv2.cvtColor(layer, cv2.COLOR_BGRA2RGBA))
    d = ImageDraw.Draw(pil)

    def o(v):
        return N / 2 + (v - N / 2) * Z
    x0, y0, x1, y1 = o(563 - 43), o(716), o(563 + 43), o(804)
    d.rounded_rectangle([x0, y0, x1, y1], radius=9, outline=(0, 0, 0, 255), width=9)
    d.rounded_rectangle([x0, y0, x1, y1], radius=9, outline=(217, 218, 222, 255), width=5)
    cx, cy = o(918), o(954)
    s = Z
    for ex, ey, rx, ry in ((-14, -6, 11, 18), (-16, 22, 8, 7), (14, -18, 11, 18), (16, 10, 8, 7)):
        d.ellipse([cx + (ex - rx) * s, cy + (ey - ry) * s, cx + (ex + rx) * s, cy + (ey + ry) * s],
                  fill=(241, 241, 241, 255))
    layer = cv2.cvtColor(np.array(pil), cv2.COLOR_RGBA2BGRA)

    # lunetta sopra a tutto
    ba = bezel[..., 3:4].astype(np.float32) / 255
    out = layer.astype(np.float32)
    out[..., :3] = out[..., :3] * (1 - ba) + bezel[..., :3] * ba
    out[..., 3:4] = np.maximum(out[..., 3:4], ba * 255)
    save_rgba(out.astype(np.uint8), "cover")

    # always-on: meccanismo molto scuro con le finestre piene di nero
    aod = content.astype(np.float32) * 0.22
    hm = holes[..., None]
    aod = aod * (1 - hm)
    aod = aod * (1 - ba) + bezel[..., :3] * ba * 0.35
    save_rgba(np.dstack([aod, circ * 255]).astype(np.uint8), "aod")

    # nastro dei secondi: secondi da -45 a 105 (periodico), 2x per nitidezza
    PX = 82.33 / 5
    k0, k1 = -45, 105
    w_src = (k1 - k0) * PX
    SC = 2 * B
    W, H = int(round(w_src * SC)), int(round(72 * SC))
    st = Image.new("RGBA", (W, H), (7, 7, 7, 255))
    d = ImageDraw.Draw(st)
    f = ImageFont.truetype(FONT, int(round(34 * SC * 1.05)))
    for k in range(k0, k1 + 1):
        x = (k - k0) * PX * SC
        v = k % 60
        if v % 5 == 0:
            d.text((x, H / 2), f"{v:02d}", font=f, fill=(234, 234, 234, 255), anchor="mm")
        elif v % 5 in (2, 3):
            d.rectangle([x - 1.5 * SC, (750 - 724) * SC, x + 1.5 * SC, (772 - 724) * SC], fill=(207, 207, 207, 255))
        else:
            d.rectangle([x - 1.5 * SC, (782 - 724) * SC, x + 1.5 * SC, (792 - 724) * SC], fill=(106, 106, 112, 255))
    st.save(os.path.join(RES, "drawable", "strip.png"), optimize=True)
    return PX, w_src


# ------------------------------------------------------------------ XML
SM = "[SECOND_MILLISECOND]"
TT = f"({SM} * 2.0 - 1.0)"
EASE = f"(1.0 + 2.4 * {TT} * {TT} * {TT} + 1.4 * {TT} * {TT})"  # overshoot (molla)
COND = {
    "min": f"{SM} &lt; 0.5",
    "ten": f"[MINUTE] % 10 == 0 &amp;&amp; {SM} &lt; 0.5",
    "hour": f"[MINUTE] == 0 &amp;&amp; {SM} &lt; 0.5",
}


def roll(kind):
    return f"(({COND[kind]}) ? (1.0 - {EASE}) : 0.0)"


H = "[HOUR_0_23]"
TN = "floor([MINUTE] / 10)"
UN = "([MINUTE] % 10)"
TXT = "#FFEDEDED"


def cell(cx, cy, dx, dy, slot, kind, size, tmpl, params, fade=False, boxw=None):
    """Una cifra (o coppia) del nastro: posizione = c + (slot + roll) * d."""
    fs = size * B
    bw = boxw if boxw else fs * 1.3
    bh = fs * 1.3
    r = roll(kind)
    x_expr = f"{ox(cx) - bw / 2:.2f} + {dx * B:.3f} * ({slot} + {r})"
    y_expr = f"{ox(cy) - bh / 2:.2f} + {dy * B:.3f} * ({slot} + {r})"
    x0 = ox(cx + dx * slot) - bw / 2
    y0 = ox(cy + dy * slot) - bh / 2
    tr = ""
    if dx:
        tr += f'\n        <Transform target="x" value="{x_expr}"/>'
    if dy:
        tr += f'\n        <Transform target="y" value="{y_expr}"/>'
    alpha = ""
    if fade:  # cifra che esce: visibile solo durante lo scatto, poi sparisce
        alpha = (f'\n        <Transform target="alpha" value="(({COND[kind]}) ? '
                 f'255.0 * clamp(1.0 - {SM} * 3.2, 0.0, 1.0) : 0.0)"/>')
    ps = "".join(f'<Parameter expression="{p}"/>' for p in params)
    return (f'      <PartText x="{x0:.2f}" y="{y0:.2f}" width="{bw:.2f}" height="{bh:.2f}">{tr}{alpha}\n'
            f'        <Text align="CENTER"><Font family="roboto_cond_semibold" size="{fs:.1f}" color="{TXT}">'
            f'<Template>{tmpl}{ps}</Template></Font></Text>\n      </PartText>\n')


def mod(expr, n, add):
    return f"(({expr}) + {add + n * 4}) % {n}"


def build_xml(PX, w_src):
    p = []
    a = p.append
    a('<?xml version="1.0" encoding="utf-8"?>\n')
    a('<!-- Devon (Razor) - nastri meccanici - Watch Face Format v2 (Wear OS 5), 450x450.\n'
      '     File generato da tools/gen.py: modificare lo script, non questo file. -->\n')
    a(f'<WatchFace width="{OUT}" height="{OUT}">\n  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>\n'
      '  <Scene backgroundColor="#FF000000">\n\n')
    a(f'    <Group name="interactive" x="0" y="0" width="{OUT}" height="{OUT}">\n'
      '      <Variant mode="AMBIENT" target="alpha" value="0"/>\n')
    img = lambda r: f'      <PartImage x="0" y="0" width="{OUT}" height="{OUT}"><Image resource="{r}"/></PartImage>\n'
    a(img("base"))

    a('      <!-- nastri diagonali in alto: decina successiva (sx) e unità successive (dx) -->\n')
    for s in (0, 1, 2):
        a(cell(615, 501, 155, -256, s, "ten", 118, "%d", [mod(TN, 6, s)]))
    for s in (0, 1, 2, 3):
        a(cell(765, 510, 100, -165, s, "min", 118, "%d", [mod(UN, 10, s)]))
    a('      <!-- nastro diagonale vicino alla data: decina precedente e unità precedente, scorre verso il basso -->\n')
    for s in (-2, -1, 0):
        a(cell(571, 748, 119, -197, s, "ten", 112, "%d", [mod(TN, 6, s)]))
        a(cell(684, 748, 119, -197, s, "min", 112, "%d", [mod(UN, 10, s)]))

    a(img("patch1"))
    a('      <!-- nastro delle ore: ora precedente (sx), ora attuale (finestra ORE) -->\n')
    for s in (-2, -1, 0, 1):
        a(cell(347, 552, 205, 0, s, "hour", 178, "%02d", [mod(H, 24, s)]))
    a('      <!-- nastro grande a destra: ora successiva -->\n')
    for s in (-1, 0):
        v = mod(H, 24, s + 1)
        a(cell(1036 - 88, 552, 340, 0, s, "hour", 190, "%d", [f"floor({v} / 10)"], boxw=120 * B))
        a(cell(1036 + 88, 552, 340, 0, s, "hour", 190, "%d", [f"{v} % 10"], boxw=120 * B))

    a(img("patch2"))
    a('      <!-- finestra MINUTI: rulli verticali decine / unità -->\n')
    a(cell(596, 563, 0, 135, -1, "ten", 132, "%d", [mod(TN, 6, -1)], fade=True))
    a(cell(596, 563, 0, 135, 0, "ten", 132, "%d", [mod(TN, 6, 0)]))
    a(cell(742, 563, 0, 135, -1, "min", 132, "%d", [mod(UN, 10, -1)], fade=True))
    a(cell(742, 563, 0, 135, 0, "min", 132, "%d", [mod(UN, 10, 0)]))

    a('      <!-- nastro sottile dei secondi: scorre in continuo sotto la cornice fissa -->\n')
    x0 = ox(563 - 45 * PX)
    a(f'      <PartImage x="{x0:.2f}" y="{ox(724):.2f}" width="{w_src * B:.2f}" height="{72 * B:.2f}">\n'
      f'        <Transform target="x" value="{x0:.2f} - {PX * B:.4f} * {SM}"/>\n'
      '        <Image resource="strip"/>\n      </PartImage>\n')

    a(img("cover"))

    a('      <!-- data, batteria, passi -->\n')
    def txt(cx, cy, w, size, tmpl, params, upper=False, extra=""):
        fs = size * B
        h = fs * 1.35
        ps = "".join(f'<Parameter expression="{q}"/>' for q in params)
        t = f"<Template>{tmpl}{ps}</Template>"
        if upper:
            t = f"<Upper>{t}</Upper>"
        return (f'      <PartText x="{ox(cx) - w * B / 2:.2f}" y="{ox(cy) - h / 2:.2f}" width="{w * B:.2f}" height="{h:.2f}">{extra}\n'
                f'        <Text align="CENTER"><Font family="roboto_cond_semibold" size="{fs:.1f}" color="#FFF1F1F1">{t}</Font></Text>\n'
                '      </PartText>\n')
    a(txt(318, 886, 170, 44, "%s %d", ["[DAY_OF_WEEK_S]", "[DAY]"], upper=True))
    a(txt(318, 926, 170, 44, "%s", ["[MONTH_S]"], upper=True))
    a(txt(320, 1053, 120, 46, "%d%%", ["[BATTERY_PERCENT]"]))
    a(txt(1040, 954, 150, 62, "%d.%03d", ["floor([STEP_COUNT] / 1000)", "[STEP_COUNT] % 1000"],
          extra='\n        <Transform target="alpha" value="[STEP_COUNT] &gt;= 1000 ? 255 : 0"/>'))
    a(txt(1040, 954, 150, 62, "%d", ["[STEP_COUNT]"],
          extra='\n        <Transform target="alpha" value="[STEP_COUNT] &lt; 1000 ? 255 : 0"/>'))
    a('    </Group>\n\n')

    # always-on: solo ore e minuti, attenuati
    a(f'    <Group name="ambient" x="0" y="0" width="{OUT}" height="{OUT}" alpha="0">\n'
      '      <Variant mode="AMBIENT" target="alpha" value="255"/>\n')
    a(f'      <PartImage x="0" y="0" width="{OUT}" height="{OUT}"><Image resource="aod"/></PartImage>\n')
    def static(cx, cy, size, tmpl, params, alpha=170):
        fs = size * B
        bw, bh = fs * 1.3, fs * 1.3
        ps = "".join(f'<Parameter expression="{q}"/>' for q in params)
        return (f'      <PartText x="{ox(cx) - bw / 2:.2f}" y="{ox(cy) - bh / 2:.2f}" width="{bw:.2f}" height="{bh:.2f}" alpha="{alpha}">\n'
                f'        <Text align="CENTER"><Font family="roboto_cond_semibold" size="{fs:.1f}" color="{TXT}"><Template>{tmpl}{ps}</Template></Font></Text>\n'
                '      </PartText>\n')
    a(static(347, 552, 178, "%02d", [H]))
    a(static(596, 563, 132, "%d", [TN]))
    a(static(742, 563, 132, "%d", [UN]))
    a('    </Group>\n  </Scene>\n</WatchFace>\n')
    xml = "".join(p)
    # Watch Face Format: posizioni, dimensioni e corpo del carattere come numeri interi
    xml = re.sub(r'\b(x|y|width|height|size)="(-?\d+(?:\.\d+)?)"',
                 lambda m: f'{m.group(1)}="{int(round(float(m.group(2))))}"', xml)
    with open(os.path.join(RES, "raw", "watchface.xml"), "w") as fh:
        fh.write(xml)


if __name__ == "__main__":
    PX, w = build_images()
    build_xml(PX, w)
    print("ok")
