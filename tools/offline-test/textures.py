"""The colour art compressed (tools/map-textures/compress.py): no TGA left in its folders, for any client; every BLP
there a whole BLP2 as blp.py writes it (DXT1 or DXT5, sides powers of two, every mip level down to 1 x 1, each the
size its blocks need, the last ending the file); and no texture anywhere in Media/Textures both a .blp and a .tga,
which the client, given the name without its extension, would pick between on its own:
python -P tools/offline-test/textures.py. (The standard library only, as CI installs.)"""
from pathlib import Path
import os
import re
import struct
import unittest


REPO = Path(__file__).resolve().parents[2]
TEXTURES = REPO / "OpenMap" / "Media" / "Textures"
COMPRESS = REPO / "tools" / "map-textures" / "compress.py"
FOLDERS = re.findall(r'^\s+"(\w+)",', re.search(r"^FOLDERS = \[\n(.*?)^\]", COMPRESS.read_text(encoding="utf-8"), re.M | re.S).group(1), re.M)


def in_folders():
    """every file in FOLDERS, for every client (Media/Textures/<client>/<folder>/...)"""
    for client in sorted(p for p in TEXTURES.iterdir() if p.is_dir()):
        for folder in FOLDERS:
            for root, _, files in os.walk(client / folder):
                for f in sorted(files):
                    yield Path(root) / f


def check_blp(path):
    """what's wrong with a BLP2 as blp.py writes it, or None"""
    data = path.read_bytes()
    if len(data) < 1172 or data[:4] != b"BLP2":
        return "not a BLP2"
    kind, encoding, alpha_bits, alpha_type, has_mips, w, h = struct.unpack("<I4B2I", data[4:20])
    offsets, sizes = struct.unpack("<16I", data[20:84]), struct.unpack("<16I", data[84:148])
    if kind != 1 or encoding != 2:
        return "not DXT (type %d, encoding %d)" % (kind, encoding)
    if (alpha_bits, alpha_type) not in ((0, 0), (8, 7)):
        return "neither DXT1 nor DXT5 (alpha %d bits, type %d)" % (alpha_bits, alpha_type)
    if not has_mips:
        return "no mip levels"
    if w & (w - 1) or h & (h - 1) or not w or not h:
        return "%d x %d: sides not powers of two" % (w, h)
    block = 8 if alpha_bits == 0 else 16
    at, level = 1172, 0
    while True:
        lw, lh = max(1, w >> level), max(1, h >> level)
        if level >= 16:
            break
        need = ((lw + 3) // 4) * ((lh + 3) // 4) * block
        if offsets[level] != at or sizes[level] != need:
            return "mip %d (%d x %d): at %d, %d bytes; %d, %d expected" % (level, lw, lh, offsets[level], sizes[level], at, need)
        at += need
        if lw == 1 and lh == 1:
            break
        level += 1
    if any(offsets[level + 1:]) or any(sizes[level + 1:]):
        return "levels past 1 x 1"
    if at != len(data):
        return "%d bytes, %d expected" % (len(data), at)
    return None


class TextureTests(unittest.TestCase):
    def test_folders_listed(self):
        self.assertIn("MapMiniLOD", FOLDERS)
        self.assertGreaterEqual(len(FOLDERS), 8, FOLDERS)

    def test_no_tga_left(self):
        left = [str(p.relative_to(TEXTURES)) for p in in_folders() if p.suffix.lower() == ".tga"]
        self.assertEqual(left, [], "TGAs compress.py leaves as BLP: run python -P tools/map-textures/compress.py")

    def test_every_blp_whole(self):
        seen, bad = 0, []
        for p in in_folders():
            if p.suffix.lower() == ".blp":
                seen += 1
                why = check_blp(p)
                if why:
                    bad.append("%s: %s" % (p.relative_to(TEXTURES), why))
        self.assertGreater(seen, 500, "the compressed art in %s" % ", ".join(FOLDERS))
        self.assertEqual(bad, [])

    def test_no_name_twice(self):
        both = []
        for root, _, files in os.walk(TEXTURES):
            names = {f.lower() for f in files}
            both += [os.path.join(root, f) for f in sorted(files) if f.lower().endswith(".blp") and f[:-4].lower() + ".tga" in names]
        self.assertEqual(both, [], "a texture both .blp and .tga: the client picks one")


if __name__ == "__main__":
    unittest.main()
