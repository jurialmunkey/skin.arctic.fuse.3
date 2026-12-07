# Hebrew glyph fallback

Kodi renders each skin font from a single face. It only falls back to its
built-in emoji/symbol fonts when a codepoint is missing, so a font without
Hebrew glyphs shows boxes even if another font in the skin has them.

To make Hebrew render automatically, the `Inter-*-Hebrew.ttf` files are Inter
with the Hebrew block taken from Rubik. Latin stays Inter; Greek/Cyrillic stay
Inter; Hebrew is Rubik. Kodi sees one face, so no font switching is needed.

`1080i/Includes_Font.xml` (`Font_Default`) points at these files, which means
the default fontset used by the skin picks them up.

The `Default (Unicode)` fontset still points at
`resource://resource.font.inter.unicode/...` and is not covered; those fonts
would need the same merge, or select the `Default` fontset.

## Rebuilding

Requires FontForge with Python bindings and fontTools. Run with the system
interpreter that has FontForge:

```sh
/usr/bin/python3 fonts/build-font-fallback.py
```

Sources:

- `Inter-*.ttf` — Inter (OFL, see `Inter-OFL.txt`)
- `Rubik-*.ttf` — Rubik (OFL, see `Rubik-OFL.txt`), Hebrew glyph donor
