"""The continents' and seas' names as images, one a name: Media/Textures/<client>/MapNames/<locale>/<n>.blp and
Data/<client>/NameArt.lua, for Stitch.lua's Letter, which draws a name's image in place of its lettering.

Lettered live, a name is a font string a letter and eight more round it (its halo), and the client draws every
one again at its new size on each frame of a zoom: 495 of them for the five names, the far zooms' costliest part
after the art. As an image it's one texture a name, scaled. Laid out as Letter lays it out (Data/<client>/Labels.lua:
the art's lines, a capital starting each word, small capitals after, set wide, the halo's two rings of eight taps),
in the client's own font (Fonts/FRIZQT__.TTF, read from the install) and its own names for them (a locale's
UiMap.csv and AreaTable.csv, from wago.tools). Stitch.lua draws the image only where the client's name is the one
baked; any other, lettered live as before.

    OPENMAP_LOCALE=ptBR OPENMAP_WOW=<install> python -P tools/map-preview/nameart.py <db2 csv folder> <the locale's>

(the first: the tables render.py reads, for where the maps lie; the second: that locale's UiMap.csv and AreaTable.csv)
"""
import csv
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lupa.lua51 import LuaRuntime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "map-textures"))
sys.path.insert(0, os.path.join(HERE, "..", "casc"))
import clients  # noqa: E402
import blp  # noqa: E402

LOCALE = os.environ.get("OPENMAP_LOCALE", "enUS")
FONT_FID = 615960               # Fonts/FRIZQT__.TTF (the client's STANDARD_TEXT_FONT in the Latin alphabets)

# Stitch.lua's Letter, as it sets a name (keep these the same)
NAME_UNITS = 4
NAME_CAP = 0.69
NAME_SMALL = 0.78
NAME_TRACK = 0.1
NAME_SPACE = 0.4
HALO = ((0.07, 1), (0.15, 0.45))
HALO_TAPS = 8
INK_ALPHA = 0.9

PX = 1.5                        # image px per font unit: a continent's name is about 0.4 screen px a unit at the
                                #  world's zoom, and shows till about three times that; more is wasted
PAD = 4                         # px round the halo's ring (filtering)
W_, H_ = 1002.0, 668.0          # the world, in world units


def labels():
    """Labels.lua's ns.MapLabels, as Lua tables"""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("ns = {}")
    src = open(os.path.join(clients.data(), "Labels.lua"), encoding="utf-8").read()
    lua.execute("local f = assert(loadstring(...)) f('OpenMap', ns)", src)
    return lua.eval("ns.MapLabels")


def place(label, world):
    """Stitch.lua's Place(label.map): { left, top, sx, sy } in world units"""
    l, r, t, b, aw, ah = world[label["map"]]
    return {"left": l * W_, "top": t * H_, "sx": (r - l) * W_ / aw, "sy": (b - t) * H_ / ah}


def names(folder):
    """the locale's own names: UiMap ID -> name, AreaTable ID -> name"""
    def read(name, col):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            return {int(r["ID"]): r[col] for r in csv.DictReader(f)}
    return read("UiMap.csv", "Name_lang"), read("AreaTable.csv", "AreaName_lang")


def set_lines(lines, text):
    """Stitch.lua's SetLines: the words one a line, or all on the widest"""
    words = text.split()
    if len(words) == len(lines):
        return [(lines[i], words[i]) for i in range(len(lines))]
    widest = max(lines, key=lambda ln: ln[2] - ln[1])
    return [(widest, text)]


def lua_list(t):
    return [t[i] for i in range(1, len(t) + 1)]


def bake(label, text, p, font_path):
    """the name's image (RGBA, sides powers of two) and its box in font units on namesFrame: x, y (down), w, h"""
    ink = [v / 255 for v in lua_list(label["ink"])]
    glow = [v / 255 for v in lua_list(label["glow"])]
    glowA = label["glowA"]
    u = NAME_UNITS
    # each glyph: (char, size in font units, x, baseline) in font units
    glyphs = []
    cap_most = 0
    for line, word in set_lines([lua_list(ln) for ln in lua_list(label["lines"])], text):
        left, right = (p["left"] + line[0] * p["sx"]) * u, (p["left"] + line[1] * p["sx"]) * u
        base, cap = (p["top"] + line[2] * p["sy"]) * u, line[3] * p["sy"] * u
        cap_most = max(cap_most, cap)
        small_line = len(line) > 4 and line[4]
        row, width, start = [], 0.0, True
        for ch in word:
            if ch == " ":
                row.append((None, 0, NAME_SPACE * cap))
                width += NAME_SPACE * cap
                start = True
                continue
            size = cap / NAME_CAP * (1 if (start or small_line) else NAME_SMALL)
            c = ch.upper() if ord(ch) < 128 else ch     # (Letter's ch:upper() changes ASCII only)
            w = ImageFont.truetype(font_path, max(1, round(size * PX))).getlength(c) / PX
            row.append((c, size, w))
            width += w
            start = False
        gaps = len(row) - 1
        track = max(NAME_TRACK * cap, (right - left - width) / gaps) if gaps > 0 else 0
        x = (left + right) / 2 - (width + track * gaps) / 2
        for c, size, w in row:
            if c:
                glyphs.append((c, size, x, base, cap))
            x += w + track
    # the box: every glyph's, the halo's outer ring and PAD round it
    ring = HALO[-1][0] * cap_most
    x0 = min(g[2] for g in glyphs) - ring
    x1 = max(g[2] + ImageFont.truetype(font_path, max(1, round(g[1] * PX))).getlength(g[0]) / PX for g in glyphs) + ring
    y0 = min(g[3] - g[1] for g in glyphs) - ring
    y1 = max(g[3] + g[1] * 0.3 for g in glyphs) + ring
    w_px, h_px = int(math.ceil((x1 - x0) * PX)) + 2 * PAD, int(math.ceil((y1 - y0) * PX)) + 2 * PAD
    W2, H2 = 1 << (w_px - 1).bit_length(), 1 << (h_px - 1).bit_length()

    def layer(dx, dy):
        """the glyphs' coverage drawn offset by (dx, dy) font units (y down), 0-1"""
        img = Image.new("L", (W2, H2), 0)
        d = ImageDraw.Draw(img)
        for c, size, gx, gy, _ in glyphs:
            f = ImageFont.truetype(font_path, max(1, round(size * PX)))
            d.text(((gx - x0 + dx) * PX + PAD, (gy - y0 + dy) * PX + PAD), c, font=f, fill=255, anchor="ls")
        return np.asarray(img, np.float32) / 255

    # halo: each ring's taps (a font string and its shadow, opposite: eight round), each at its alpha, drawn over
    # one another as the client draws them; then the ink over it
    rgb = np.zeros((H2, W2, 3), np.float32)
    a = np.zeros((H2, W2), np.float32)
    for r_k, strength in HALO:
        ta = min(1, strength * glowA / HALO_TAPS * 2)
        for i in range(HALO_TAPS):
            ang = i / HALO_TAPS * 2 * math.pi
            # (each glyph's own cap height sets its ring: the line's)
            cov = np.zeros((H2, W2), np.float32)
            for cap in sorted({g[4] for g in glyphs}):
                sub = [g for g in glyphs if g[4] == cap]
                keep = glyphs[:]
                glyphs[:] = sub
                cov = np.maximum(cov, layer(r_k * cap * math.cos(ang), -r_k * cap * math.sin(ang)))
                glyphs[:] = keep
            al = cov * ta
            rgb = rgb * (1 - al[..., None]) + np.array(glow, np.float32) * al[..., None]
            a = a * (1 - al) + al
    cov = layer(0, 0) * INK_ALPHA
    rgb = rgb * (1 - cov[..., None]) + np.array(ink, np.float32) * cov[..., None]
    a = a * (1 - cov) + cov
    # (premultiplied above over nothing: back to straight colour; clear pixels the nearest colour, for filtering)
    out = np.zeros((H2, W2, 4), np.float32)
    seen = a > 1 / 255
    out[..., :3] = np.where(seen[..., None], rgb / np.maximum(a[..., None], 1e-6), np.array(glow, np.float32))
    out[..., 3] = a
    img = np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)
    box = (x0 - PAD / PX, y0 - PAD / PX, W2 / PX, H2 / PX)
    return img, box, (w_px / W2, h_px / H2)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    maps, areas = names(sys.argv[2])
    import casc
    install = os.environ.get("OPENMAP_WOW")
    if not install:
        raise SystemExit("OPENMAP_WOW: the install to read the client's font from")
    font_path = os.path.join(os.environ.get("TEMP", "."), "openmap-frizqt.ttf")
    with open(font_path, "wb") as f:
        f.write(casc.Casc(install).read(FONT_FID))
    every = lua_list(labels())
    world = world_rects(sys.argv[1], {lab["map"] for lab in every})
    out_dir = os.path.join(clients.tex(), "MapNames", LOCALE)
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for i, label in enumerate(every, 1):
        n = label["name"]
        text = (maps.get(n["map"]) if n["map"] else areas.get(n["area"])) or n["text"]
        img, (x, y, w, h), (cu, cv) = bake(label, text, place(label, world), font_path)
        blp.write(os.path.join(out_dir, "%d.blp" % i), img)
        rows.append((i, text, x, y, w, h, cu, cv))
        print("name", i, text, img.shape[1], "x", img.shape[0], flush=True)
    write_lua(rows)


ART_W, ART_H = 1002, 668         # the world's and the continents' art, the labels' lines measured on it (Labels.lua)


def world_rects(db2, ids):
    """UiMap ID -> (left, right, top, bottom, art width, art height): Stitch.lua's S.Rect and ArtSize for the maps the
    labels are measured on (the world's own and the continents')"""
    import uimap
    w = uimap.World(db2)
    return {i: tuple(w.rect(i)) + (ART_W, ART_H) for i in ids}


def write_lua(rows):
    """Data/<client>/NameArt.lua: per language, each label's image (Labels.lua's order): the name baked, its box on
    namesFrame in font units (x, y down, w, h) and the share of the image the name's px take"""
    path = os.path.join(clients.data(), "NameArt.lua")
    have = {}
    if os.path.exists(path):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("ns = {}")
        lua.execute("local f = assert(loadstring(...)) f('OpenMap', ns)", open(path, encoding="utf-8").read())
        t = lua.eval("ns.MapNameArt")
        for loc in t.keys():
            if loc != LOCALE:
                have[loc] = [(j, *[t[loc][j][k] for k in ("text", "x", "y", "w", "h", "u", "v")]) for j in t[loc].keys()]
    have[LOCALE] = rows
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("-- The continents' and seas' names as images (Media/Textures/MapNames/<locale>/<n>.blp), for Stitch.lua's Letter:\n"
                "-- per language, Labels.lua's labels in order, each the name baked, its box on namesFrame in font units\n"
                "-- (x, y downward, w, h) and the share of the image (u, v) the name takes.\n"
                "-- Generated by tools/map-preview/nameart.py; regenerate rather than edit.\n\n")
        f.write("local _, ns = ...\n\nns.MapNameArt = {\n")
        for loc in sorted(have):
            f.write("\t%s = {\n" % loc)
            for i, text, x, y, w, h, u, v in sorted(have[loc]):
                f.write('\t\t[%d] = { text = "%s", x = %.2f, y = %.2f, w = %.2f, h = %.2f, u = %.5f, v = %.5f },\n'
                        % (i, text.replace('"', '\\"'), x, y, w, h, u, v))
            f.write("\t},\n")
        f.write("}\n")


if __name__ == "__main__":
    main()
