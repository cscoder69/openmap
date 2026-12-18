# The colour art the tools write as TGA, turned into BLP2 (DXT1, or DXT5 where any pixel is less than opaque, with
# every mip level: blp.py), as the zones' own tiles (MapZones, MapTile) already are. A 32-bit TGA is 4 bytes a pixel
# in video memory and has no mips; DXT5 is 1 byte, DXT1 half a byte, and the client reads them straight in, so the
# files load faster, take a quarter to an eighth of the memory, and shimmer less drawn small (they're loaded
# "TRILINEAR"). The Lua names these files without an extension (TEX .. "MapGapFill\\" ..), so nothing there
# changes.
#
# Colour art only, sides powers of two (DXT works in 4 x 4 blocks): the masks (MapTerritory, MapZoneLand, MapEdge,
# MapBand, MapCore...) stay TGA for now, their edges are what the cuts are made of and some tests read them.
#
# usage: python -P tools/map-textures/compress.py [--check]
#   after any tool that writes one of FOLDERS (minimaplod.py, gapfills.py, drawn.py, ...): converts every TGA left
#   in them and removes it. --check converts nothing: lists the TGAs left (CI: tools/offline-test/textures.py).
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clients   # the client the tools build for (OPENMAP_CLIENT)
import blp

FOLDERS = [
    "MapMiniLOD",          # the minimap shrunk for the mid zooms (tools/map-preview/minimaplod.py)
    "MapGapFill",          # the gaps painted by hand (tools/map-preview/gapfills.py)
    "MapDungeonDrawn",     # dungeon maps drawn for OpenMap (tools/map-dungeons/drawn.py)
    "MapDungeonMinimap",   # dungeon maps from the game's minimap (tools/map-dungeons/minimap.py)
    "MapArt",              # zone art tiles mended (Data/<client>/ArtEdits.lua)
    "MapBanner",           # the zones' banners for their cities (tools/map-preview/banners.py)
    "MapSeaField",         # the sea's colour (tools/map-preview/sea.py)
    "MapCaveMend",         # cave minimap pictures mended (tools/map-caves/minimap.py)
]


def pow2(n):
    return n > 0 and n & (n - 1) == 0


def left(tex=None):
    """the TGAs still in FOLDERS (and their subfolders: a language's own banners), as paths"""
    tex = tex or clients.TEX
    out = []
    for folder in FOLDERS:
        for root, _, files in os.walk(os.path.join(tex, folder)):
            out += [os.path.join(root, f) for f in sorted(files) if f.lower().endswith(".tga")]
    return out


def convert(path):
    """path.tga -> path.blp (then the TGA removed): (bytes before, bytes after, colour PSNR, alpha PSNR)"""
    src = np.asarray(Image.open(path).convert("RGBA"))
    h, w = src.shape[:2]
    if not (pow2(w) and pow2(h)):
        raise SystemExit("%s: %d x %d, not powers of two (DXT needs them): leave it out of FOLDERS or pad it" % (path, w, h))
    out = path[:-4] + ".blp"
    blp.write(out, np.ascontiguousarray(src))
    back = np.asarray(Image.open(out).convert("RGBA")).astype(np.float32)
    a = src[..., 3:4].astype(np.float32) / 255
    err = ((back[..., :3] - src[..., :3]) ** 2 * a).sum() / max(1, a.sum() * 3)
    aerr = ((back[..., 3] - src[..., 3]) ** 2).mean()
    before = os.path.getsize(path)
    os.remove(path)
    return before, os.path.getsize(out), 10 * np.log10(255 ** 2 / max(err, 1e-9)), 10 * np.log10(255 ** 2 / max(aerr, 1e-9))


if __name__ == "__main__":
    todo = left()
    if "--check" in sys.argv:
        for p in todo:
            print("TGA left:", os.path.relpath(p, clients.TEX))
        sys.exit(1 if todo else 0)
    total_in = total_out = 0
    worst = (99.0, "")
    for i, p in enumerate(todo, 1):
        before, after, psnr, apsnr = convert(p)
        total_in, total_out = total_in + before, total_out + after
        worst = min(worst, (min(psnr, apsnr), os.path.relpath(p, clients.TEX)))
        print("%4d/%d %-48s %7d -> %7d bytes  colour %.1f dB  alpha %.1f dB" % (
            i, len(todo), os.path.relpath(p, clients.TEX), before, after, psnr, apsnr), flush=True)
    if todo:
        print("%d files: %.1f MB -> %.1f MB; lowest PSNR %.1f dB (%s)" % (
            len(todo), total_in / 2 ** 20, total_out / 2 ** 20, worst[0], worst[1]))
    else:
        print("no TGA left in", ", ".join(FOLDERS))
