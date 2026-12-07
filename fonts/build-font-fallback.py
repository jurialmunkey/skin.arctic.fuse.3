#!/usr/bin/env python3
"""Build Inter fonts with Hebrew glyph fallback taken from Rubik.

Kodi renders each skin font from a single face; it only falls back to its
built-in emoji/symbol fonts for missing codepoints.  To make Hebrew text render
whenever a skin font has no Hebrew glyphs, this script merges Rubik's Hebrew
glyphs (and their component glyphs) into the corresponding Inter font and
writes *-Hebrew.ttf next to the source files.

Requires FontForge (Python bindings) and fontTools.  Run with the system
interpreter that has FontForge, e.g.:

    /usr/bin/python3 fonts/build-font-fallback.py

The generated fonts are committed, so this only needs to run when Inter or
Rubik is updated.
"""

from pathlib import Path
from tempfile import NamedTemporaryFile

import fontforge
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"

# base Inter font -> Rubik donor font
PAIRS = [
    ("Inter-Regular.ttf", "Rubik-Regular.ttf"),
    ("Inter-Light.ttf", "Rubik-Light.ttf"),
    ("Inter-Bold.ttf", "Rubik-Bold.ttf"),
    ("Inter-Bold-Lines.ttf", "Rubik-Bold.ttf"),
    ("Inter-Bold-Lines-Tiny.ttf", "Rubik-Bold.ttf"),
    ("Inter-Bold-Spaced.ttf", "Rubik-Bold.ttf"),
]

# Hebrew block, Hebrew presentation forms and the bidi control characters.
HEBREW_RANGES = (
    (0x0590, 0x05FF),
    (0xFB1D, 0xFB4F),
)
HEBREW_EXTRA = {0x200C, 0x200D, 0x200E, 0x200F}


def wanted(codepoint):
    if codepoint in HEBREW_EXTRA:
        return True
    return any(start <= codepoint <= end for start, end in HEBREW_RANGES)


def scaled_donor(path, units_per_em):
    """Return a donor font path scaled to the base font's em size."""
    font = TTFont(path)
    if font["head"].unitsPerEm == units_per_em:
        return path
    scale_upem(font, units_per_em)
    handle = NamedTemporaryFile(suffix=".ttf", delete=False)
    handle.close()
    font.save(handle.name)
    return handle.name


def merge(base_name, donor_name):
    base_path = FONTS / base_name
    donor_path = FONTS / donor_name
    out_name = base_name.replace(".ttf", "-Hebrew.ttf")
    out_path = FONTS / out_name
    tmp_paths = []

    base_font = TTFont(base_path)
    upem = base_font["head"].unitsPerEm
    base_codepoints = set(base_font.getBestCmap())

    scaled = scaled_donor(donor_path, upem)
    if scaled != str(donor_path):
        tmp_paths.append(scaled)

    donor_cmap = TTFont(scaled).getBestCmap()
    keep = {
        cp: name
        for cp, name in donor_cmap.items()
        if wanted(cp) and cp not in base_codepoints
    }

    base = fontforge.open(str(base_path))
    donor = fontforge.open(scaled)

    # Keep the Hebrew glyphs plus any glyphs they use as components.
    names = set(keep.values())
    changed = True
    while changed:
        changed = False
        for name in list(names):
            for reference in donor[name].references or ():
                if reference[0] not in names:
                    names.add(reference[0])
                    changed = True

    for glyph in list(donor.glyphs()):
        if glyph.glyphname not in names:
            donor.removeGlyph(glyph)

    # Inter has a few IPA glyphs with misleading uni05xx glyph names, which
    # would collide when FontForge merges by name.  Prefix all donor glyphs.
    for codepoint, name in keep.items():
        glyph = donor[name]
        glyph.glyphname = f"rubik_{codepoint:04X}"
        glyph.unicode = codepoint
    for name in names - set(keep.values()):
        glyph = donor[name]
        glyph.glyphname = "rubik_c_" + name.replace(".", "_")
        glyph.unicode = -1

    base.mergeFonts(donor)
    base.generate(str(out_path))

    # Advertise Hebrew in OS/2 (bit 11 of ulUnicodeRange1).
    merged = TTFont(out_path)
    merged["OS/2"].ulUnicodeRange1 |= 1 << 11
    merged.save(out_path)

    for path in tmp_paths:
        Path(path).unlink(missing_ok=True)

    print(f"{base_name} + {donor_name} -> {out_name}")


def main():
    for base_name, donor_name in PAIRS:
        merge(base_name, donor_name)


if __name__ == "__main__":
    main()
